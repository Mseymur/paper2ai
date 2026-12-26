"""The `paper2ai` command."""
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

from . import __version__, overview, readers
from .convert import convert, files_of, fingerprint, save
from .layout import Layout, is_model_here
from .log import Log
from .pdf import PdfError

SENT = ("Pictures of tables, figures, formulas, scanned pages and paragraphs with unknown symbols go to {}, with their text. "
        "With a figure go the title, the abstract and the sentences about it.")


LOCAL_STEPS = ("For a model of your own, install Ollama (https://ollama.com/download), run `ollama pull qwen3-vl:8b` (6 GB), "
               "then this command again")


def _parser():
    parser = argparse.ArgumentParser(
        prog="paper2ai", description="Turn academic papers (PDF) into files an AI can read instead of the PDF.",
        epilog="`paper2ai app` opens a page in your browser instead. `paper2ai models` lists the AIs you can use and what "
               "each still needs.")
    parser.add_argument("papers", nargs="+", metavar="PDF",
                        help="PDF files, or folders with PDF files; or the word `app` or `models`")
    parser.add_argument("-o", "--output", default="converted", help="folder for the results (default: %(default)s)")
    parser.add_argument("--reader", default="auto", choices=["auto", *readers.APPS, "none"],
                        help="the AI that reads tables, figures and formulas; auto takes the first one installed, none sends "
                             "nothing anywhere (default: %(default)s)")
    parser.add_argument("--server", default="", metavar="URL",
                        help="use an OpenAI-style server instead, such as http://localhost:11434/v1 for Ollama")
    parser.add_argument("--model", default="", help="another model, by its name in `paper2ai models`; needed with --server")
    parser.add_argument("--no-figures", action="store_true", help="keep figures as images only, without an AI reading them")
    parser.add_argument("--log", action="store_true",
                        help="also write a detailed history of every step (log.md), to find out where something went wrong")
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
        way = f"--server {offer['id']}" if offer["id"].startswith("http") else f"--reader {offer['id']}"
        for model in offer["models"]:
            mark = "  (recommended)" if model["id"] == offer["recommended"] else ""
            print(f"  {way}{' --model ' + model['id'] if model['id'] else ''}{mark}")
        if offer.get("blind"):
            print(f"  {offer['blind']} more cannot see pictures")
    if not any(offer["id"].startswith("http") for offer in found):
        print(f"On this computer: nothing is running\n  {LOCAL_STEPS}")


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
        while name.casefold() in taken or not _is_free(name, output, paper):
            name, n = f"{stem} ({n})", n + 1
        taken.add(name.casefold())
        names.append(name)
    return names


def _is_free(name, output, paper):
    """True for a new name, one with nothing but the log of a failed run, and the one of this same paper."""
    files = files_of(name, output)
    if not (Path(output) / f"{name}.md").exists() and (
            not files.exists() or files.is_dir() and {p.name for p in files.iterdir()} <= {"log.md", "log.jsonl", ".DS_Store"}):
        return True
    try:
        return json.loads((files / "report.json").read_text("utf-8"))["sha256"] == fingerprint(paper)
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


def _convert_all(papers, names, reader, layout, options):
    failed = 0
    for paper, name in zip(papers, names):
        start, history = time.monotonic(), Log() if options.log else None
        try:
            result = convert(paper, reader, layout, _show_progress, history=history, figures=not options.no_figures)
            target = save(result, options.output, name)
        except Exception as error:                        # one bad paper must not stop the others
            if getattr(error, "stop", False):
                raise
            why = error if isinstance(error, (PdfError, OSError, readers.ReaderError)) else f"{type(error).__name__}: {error}"
            print(f"\r\033[K{paper.name}: {why}" if sys.stderr.isatty() else f"{paper.name}: {why}", file=sys.stderr)
            failed += 1
            continue
        finally:
            if history:
                history.save(files_of(name, options.output))
        if sys.stderr.isatty():
            print("\r\033[K", end="", file=sys.stderr)
        print(f"{target}  ({result.report['pages']} pages, {time.monotonic() - start:.0f} s)")
        lines = summary(result.report)
        for line in lines:
            print(f"  {line}")
        if len(lines) > 1 and not history:
            print("  To see how these came about, run it again with --log. The AI's answers are kept, so it asks nothing new.")
    return failed


def main(arguments=None):
    options = _parser().parse_args(arguments)
    try:
        if options.papers[0] == "app" and not Path("app").exists():
            if len(options.papers) > 1:
                raise PdfError("`paper2ai app` takes no files; drop them on the page it opens")
            from .app import serve
            serve(options.port)
            return 0
        if options.papers == ["models"] and not Path("models").exists():
            _list_models()
            return 0
        papers = find_papers(options.papers)
        if not papers:
            raise PdfError("No PDF files found there")
        if Path(options.output).is_file():
            raise PdfError(f"{options.output} is a file; -o needs a folder")
        reader = readers.choose(options.reader, options.model, options.server)
        if isinstance(reader, readers.Server):
            reader.check()
        if reader is None:
            print("No AI: text is exact, tables are lined up as printed, figures stay images.", file=sys.stderr)
        else:
            print(f"Read by {reader.name} {reader.model}".rstrip() + ".", file=sys.stderr)
            print(SENT.format(getattr(reader, "company", options.server)), file=sys.stderr)
        if not is_model_here():
            print("First run: downloading the page-layout model (137 MB).", file=sys.stderr)
        failed = _convert_all(papers, names_for(papers, options.output), reader, Layout(), options)
        if failed < len(papers) and (listed := overview.write(options.output)):
            print(f"{listed}  (all papers in this folder, for the AI to choose from)")
    except (PdfError, readers.ReaderError, OSError, RuntimeError) as error:
        print(f"paper2ai: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
    return 1 if failed else 0
