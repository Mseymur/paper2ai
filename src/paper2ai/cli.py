"""The `paper2ai` command."""
import argparse
import json
import os
import re
import sys
import time
import unicodedata
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from . import __version__, commands, index, launcher, library, overview, readers, together
from .convert import convert, files_of, fingerprint, save
from .desktop import show
from .layout import Layout, is_model_here
from .log import Log
from .pdf import PdfError, page_count

SENT = ("Pictures of tables, figures, formulas, scanned pages and paragraphs with unknown symbols go to {}, with their text. "
        "With a figure go the title, the abstract and the sentences about it.")


PAPERS_AT_ONCE = max(1, min(3, (os.cpu_count() or 1) // 4))      # each takes about 3 GB with the AI apps it starts
LOCAL_STEPS = ("For a model of your own, install Ollama (https://ollama.com/download), run `ollama pull qwen3-vl:8b` (6 GB), "
               "then this command again")


def _parser():
    parser = argparse.ArgumentParser(
        prog="paper2ai", description="Turn academic papers (PDF) into files an AI can read instead of the PDF.",
        epilog="`paper2ai app` opens a page in your browser instead. `paper2ai models` lists the AIs you can use and what "
               "each still needs. `paper2ai papers` lists the papers converted so far, with their files. `paper2ai icon` puts "
               "an icon on this computer that opens the page without a terminal; `paper2ai icon desktop` puts one on the "
               "desktop too.")
    parser.add_argument("papers", nargs="+", metavar="PDF",
                        help="PDF files, or folders with PDF files; or the word `app`, `models`, `papers` or `icon`")
    parser.add_argument("-o", "--output", default="converted", help="folder for the results (default: %(default)s)")
    parser.add_argument("--reader", default="auto", choices=["auto", *readers.APPS, *readers.COMPANIES, "none"],
                        help="the AI that reads tables, figures and formulas; auto takes the first app installed, those with "
                             "-key are paid with your API key, none sends nothing anywhere (default: %(default)s)")
    parser.add_argument("--server", default="", metavar="URL",
                        help="use an OpenAI-style server instead, such as http://localhost:11434/v1 for Ollama")
    parser.add_argument("--model", default="", help="another model, by its name in `paper2ai models`; needed with --server")
    parser.add_argument("--first", default="", metavar="MODEL",
                        help="a cheaper model of the same AI that reads first, such as claude-haiku-5-5:low; the one of "
                             "--model is then asked only where the check finds a problem")
    parser.add_argument("--together", type=int, default=0, metavar="N",
                        help=f"papers converted at the same time (default: {PAPERS_AT_ONCE}, or 1 with a key or a server); 1 is "
                             "quieter")
    parser.add_argument("--search", action="store_true",
                        help="let an AI search these papers instead of reading whole files, which saves tokens; it must be one "
                             "that can run commands on this computer. `paper2ai index FOLDER --off` turns it off")
    parser.add_argument("--no-figures", action="store_true", help="keep figures as images only, without an AI reading them")
    parser.add_argument("--log", action="store_true",
                        help="also write a detailed history of every step (log.md), to find out where something went wrong")
    parser.add_argument("--unlisted", action="store_true",
                        help="do not list the results on the page of `paper2ai app` and in `paper2ai papers`")
    parser.add_argument("--port", type=int, default=8765, help="port for `paper2ai app` (default: %(default)s)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _list_models():
    """What can read papers on this computer, and the next step where something is missing."""
    found = readers.offers()
    for offer in found:
        print(f"{offer['name']}: {offer['state']}")
        if offer["state"] == readers.MISSING:
            print(f"  Get it at {offer['page']}")
        elif offer["state"] == readers.SIGNED_OUT:
            print(f"  Sign in with: {offer['command']}")
        elif offer["state"] == readers.NO_KEY:
            print(f"  Add a key on the page of `paper2ai app`, or set {offer['variable']}; get one at {offer['page']}")
        elif offer.get("why"):
            print(f"  {offer['why']}")
        way = f"--server {offer['id']}" if offer["id"].startswith("http") else f"--reader {offer['id']}"
        for model in offer["models"]:
            mark = "  (recommended)" if model["id"] == offer["recommended"] else ""
            print(f"  {way}{' --model ' + model['id'] if model['id'] else ''}{mark}")
        if offer.get("blind"):
            print(f"  {offer['blind']} more cannot see pictures")
    if not any(offer["id"].startswith("http") for offer in found):
        print(f"On this computer: nothing is running\n  {LOCAL_STEPS}")


def _list_papers():
    """The papers converted so far, by folder, so that nobody and no AI converts one twice."""
    groups = [group for group in library.groups() if group["papers"]]
    if not groups:
        print("No papers yet. Convert some with: paper2ai PDF-OR-FOLDER -o RESULTS")
    for group in groups:
        folder = library.folder_of(group["id"]) or library.unsaved()
        print(folder if group["is_saved"] else f"{folder}  (no folder chosen yet on the page)")
        for paper in group["papers"]:
            print(f"  {paper['name']}.md  {paper['title']}")


def find_papers(names):
    """All PDFs named, or inside the folders named, each once."""
    found = []
    for path in map(Path, names):
        if path.is_dir():
            inside = ((p, p.relative_to(path).parts) for p in path.rglob("*"))           # Zotero gives each paper a folder
            found += sorted(p for p, parts in inside if p.suffix.lower() == ".pdf" and p.is_file()
                            and not any(part.startswith(".") for part in parts))
        elif path.is_file():
            found.append(path)
        else:
            raise PdfError(f"There is no file or folder {path}")
    return list(dict.fromkeys(found))


def plain_name(name):
    """Without signs that act in Markdown or HTML, so that a list or link can name the file as it is called."""
    name = " ".join(unicodedata.normalize("NFC", name).split())
    return re.sub(r"[|<>`]|!(?=\[)", "_", name).strip(" .")


def names_for(papers, output):
    """The name of each paper's files in `output`. A paper keeps its name when it is converted again; another one that is called
    the same gets a number."""
    taken, names = {Path(overview.NAME).stem.casefold()}, []
    for paper in papers:
        # a file called "...pdf" must not lead to the folder above; "ü" can be written as one sign or as two
        stem = plain_name(re.sub(r"\.pdf$", "", paper.name, flags=re.I)) or "paper"
        name, n = stem, 2
        while name.casefold() in taken or not is_free(name, output, paper):
            name, n = f"{stem} ({n})", n + 1
        taken.add(name.casefold())
        names.append(name)
    return names


def is_free(name, output, paper):
    """True for a new name, one with nothing but the log of a failed run, and the one of this same paper. `paper` is the PDF, or
    its fingerprint."""
    files = files_of(name, output)
    if not (Path(output) / f"{name}.md").exists() and (
            not files.exists() or files.is_dir() and {p.name for p in files.iterdir()} <= {"log.md", "log.jsonl", ".DS_Store"}):
        return True
    try:
        same = json.loads((files / "report.json").read_text("utf-8"))["sha256"]
        return same == paper or same == fingerprint(paper)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def summary(report):
    """What a person should know about one converted paper, in a few lines."""
    counts = report["counts"]
    if report["reader"] == "none":
        return ["Without an AI: tables are lined up as printed, figures and formulas stay as they are in the PDF"] * bool(counts)
    parts = []
    for kind in ("table", "figure", "formula", "scanned page", "picture of text"):
        states = {name.removeprefix(kind + " "): n for name, n in counts.items() if name.startswith(kind + " ")}
        if states:
            total = sum(states.values())
            parts.append(f"{total} {kind}{'s' if total > 1 else ''} ({', '.join(f'{n} {s}' for s, n in states.items())})")
    lines = ["; ".join(parts)] if parts else []
    seen = dict.fromkeys(f"page {item['page']}: {item['what']} {item['state']}, {item['why'].splitlines()[0]}"
                         for item in report["attention"] if item["state"] != "unchecked" and item["why"])
    return lines + [f"  check {line}" for line in seen]


def _show_progress(done, total, message):
    if sys.stderr.isatty():
        print(f"\r\033[K  {100 * done // max(total, 1):3}%  {message}", end="", file=sys.stderr, flush=True)


def _convert_all(papers, names, reader, options):
    """How many failed. Those that are finished are listed also when the run has to stop."""
    saved = []
    try:
        _convert_each(papers, names, reader, options, saved)
    finally:
        if saved:
            _list_saved(saved, options)
    return len(papers) - len(saved)


def _list_saved(names, options):
    try:
        if options.search:
            index.turn_on(options.output)
        elif index.is_on(options.output) or index.is_wanted(options.output):
            index.sync(options.output)
        if listed := overview.write(options.output):
            print(f"{listed}  (all papers in this folder, for the AI to choose from)")
    except OSError as error:
        print(f"{overview.NAME} could not be written: {error.strerror or error}", file=sys.stderr)
    try:
        if not options.unlisted:
            library.note(options.output, names)
    except OSError as error:
        print(f"The papers are saved, but not listed for `paper2ai papers`: {error.strerror or error}", file=sys.stderr)


def _convert_each(papers, names, reader, options, saved):
    """Convert all papers, and add the name of each finished one to `saved`."""
    several = min(options.together or _at_once(reader), len(papers))
    pairs = list(zip(papers, names))
    done = together.run(_one, partial(_tools, Layout, options, several), _long_first(pairs), several) if several > 1 \
        else _one_by_one(pairs, reader, options)
    for count, ((paper, name), outcome) in enumerate(done, 1):
        if sys.stderr.isatty():
            print("\r\033[K", end="", file=sys.stderr)
        if isinstance(outcome, Exception):                # one bad paper must not stop the others
            is_known = isinstance(outcome, (PdfError, OSError, readers.ReaderError))
            print(f"{paper.name}: {outcome if is_known else f'{type(outcome).__name__}: {outcome}'}", file=sys.stderr)
        else:
            saved.append(name)
            _tell(*outcome, options.log)
        if several > 1:
            _show_progress(count, len(papers), f"{count} of {len(papers)} papers")
    saved.sort(key=names.index)


def _long_first(pairs):
    """So that no long paper is left to run alone at the end."""
    return sorted(pairs, key=lambda pair: -page_count(pair[0]))


def _at_once(reader):
    """How many papers. A model on this computer, or an account paid by key, gets no more requests than one paper makes."""
    return PAPERS_AT_ONCE if reader is None or reader.name in readers.APPS else 1


@dataclass(frozen=True)
class _Tools:
    reader: object
    first: object
    layout: object
    options: object
    progress: object = None

    def cancel(self):
        if self.reader:
            self.reader.cancel.set()


def _tools(make_layout, options, several):
    """What one of several processes converts with."""
    reader, layout = readers.choose(options.reader, options.model, options.server), make_layout()
    layout.at_once = max(1, layout.at_once // several)
    return _Tools(reader, readers.beside(reader, options.first) if reader and options.first else None, layout, options)


def _one_by_one(pairs, reader, options):
    first = readers.beside(reader, options.first) if reader and options.first else None
    tools = _Tools(reader, first, Layout(), options, _show_progress)
    for pair in pairs:
        try:
            outcome = _one(tools, *pair)
        except Exception as error:
            if getattr(error, "stop", False):
                raise
            outcome = error
        yield pair, outcome


def _one(tools, paper, name):
    """Convert and save one paper: (its file, its report, seconds)."""
    start, options = time.monotonic(), tools.options
    history = Log() if options.log else None
    try:
        result = convert(paper, tools.reader, tools.layout, tools.progress, history=history, figures=not options.no_figures,
                         first=tools.first)
        return save(result, options.output, name), result.report, time.monotonic() - start
    finally:
        if history:
            history.save(files_of(name, options.output))


def _tell(target, report, seconds, has_log):
    print(f"{target}  ({report['pages']} pages, {seconds:.0f} s)")
    lines = summary(report)
    for line in lines:
        print(f"  {line}")
    if len(lines) > 1 and not has_log:
        print("  To see how these came about, run it again with --log. The AI's answers are kept, so it asks nothing new.")


def _tell_reader(reader, server):
    """Who reads, and what leaves this computer."""
    if reader is None:
        print("No AI: text is exact, tables are lined up as printed, figures stay images.", file=sys.stderr)
    else:
        print(f"Read by {reader.name} {reader.model}".rstrip() + ".", file=sys.stderr)
        print(SENT.format(getattr(reader, "company", server)), file=sys.stderr)


HOW_TO_OPEN = {"darwin": "Double-click any of them, or press Command and Space, type paper2ai and press Return.",
               "win32": "Double-click any of them, or press the Windows key, type paper2ai and press Enter.",
               "linux": "Look for paper2ai among your programs."}


def _make_icon(on_desktop=False):
    icons = launcher.make_icon(on_desktop)
    print("\n".join(["paper2ai is here:", *(f"  {library.label(icon.parent)}" for icon in icons)]))
    print(HOW_TO_OPEN.get(sys.platform, HOW_TO_OPEN["linux"]))
    print(f"Your papers are saved in {library.label(library.place() or library.suggested())}, unless you choose another folder.")
    show(library.folder() if library.folder().is_dir() else icons[0])


LISTS = {"models": _list_models, "papers": _list_papers, "icon": _make_icon,
         "icon desktop": partial(_make_icon, on_desktop=True)}


def main(arguments=None):
    given = sys.argv[1:] if arguments is None else list(arguments)
    if sys.stderr is None:                                          # started by the icon on Windows, which has no window
        os.environ[launcher.BY_ICON] = "1"
    options = None if given and given[0] in commands.HANDLERS and not Path(given[0]).exists() else _parser().parse_args(given)
    try:
        if options is None:
            return commands.dispatch(given[0], given[1:])
        if options.papers[0] == "app" and not Path("app").exists():
            if len(options.papers) > 1:
                raise PdfError("`paper2ai app` takes no files; drop them on the page it opens")
            from .app import serve
            serve(options.port)
            return 0
        word = " ".join(options.papers)
        if word in LISTS and not Path(options.papers[0]).exists():
            LISTS[word]()
            return 0
        papers = find_papers(options.papers)
        if not papers:
            raise PdfError("No PDF files found there")
        if Path(options.output).is_file():
            raise PdfError(f"{options.output} is a file; -o needs a folder")
        reader = readers.choose(options.reader, options.model, options.server)
        if isinstance(reader, readers.Server):
            reader.check()
        _tell_reader(reader, options.server)
        if options.first and reader:
            print(f"{options.first} reads first.", file=sys.stderr)
        if not is_model_here():
            print("First run: downloading the page-layout model (137 MB).", file=sys.stderr)
        names = names_for(papers, options.output)
        failed = _convert_all(papers, names, reader, options)
    except (PdfError, readers.ReaderError, OSError, RuntimeError) as error:
        print(f"paper2ai: {error}", file=sys.stderr)
        launcher.alert(str(error))
        return 2
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
    return 1 if failed else 0
