"""The commands for an AI or a person that search the converted papers of a folder. Nothing is sent to an AI."""
import argparse
import json
from pathlib import Path

from . import index, overview, passages
from .pdf import PdfError


def _existing(value):
    path = Path(value)
    if not path.is_dir():
        raise PdfError(f"There is no folder {value}")
    return path


def _folder(value):
    path = _existing(value)
    if not index.is_on(path):
        raise PdfError(f"Search is off for {value}. Turn it on with: paper2ai index {value}")
    return path


def _cmd_find(argv):
    p = argparse.ArgumentParser(prog="paper2ai find", description="Free local BM25 search across converted papers (0 AI tokens).")
    p.add_argument("folder", help="folder of converted papers")
    p.add_argument("query", nargs="+", help="words, exact \"phrases\", or numbers to find")
    p.add_argument("--kind", default="all", choices=["all", "text", "table", "figure", "formula", "reference"])
    p.add_argument("--paper", default="", help="limit search to one paper file or stem")
    p.add_argument("--refs", action="store_true", help="also search inside References sections")
    p.add_argument("--limit", type=int, default=12, help="maximum hits to print (default: 12)")
    p.add_argument("--json", action="store_true", dest="as_json", help="machine-readable JSON output")
    args = p.parse_args(argv)
    if args.kind == "all" and not args.refs and not args.as_json:
        folder, asked = _folder(args.folder), _questions(args.query)
        asked, later = asked[:AT_ONCE], asked[AT_ONCE:]
        budget = min(passages.BUDGET, ALL_TOGETHER // len(asked))
        for question in asked:
            if len(asked) > 1:
                print(f"\n===== {question}")
            shown = _passages_shown(passages.find(folder, question, paper=args.paper, budget=budget))
            print(shown if len(asked) == 1 else _shortened(shown, ALL_TOGETHER // len(asked)))
        if later:
            print(f"\n===== Not looked up yet, only {AT_ONCE} at a time. Ask these next: "
                  + " ".join(f'"{one}"' for one in later))
        return 0
    res = index.search(_folder(args.folder), " ".join(args.query), kind=args.kind, paper=args.paper,
                       include_refs=args.refs, limit=args.limit)
    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(f"{len(res['hits'])} hits across {res['total_papers']} papers ({res['ms']} ms, 0 AI tokens)")
    for i, hit in enumerate(res["hits"], 1):
        warn = f" | WARNING: {hit['warning']}" if hit["warning"] else ""
        print(f"\n[{i}] {hit['file']} | printed p. {hit['page_printed']} (PDF p. {hit['page_pdf']}, L{hit['line_start']}) "
              f"| {hit['kind']} | {hit['status']}{warn}")
        if hit["context"] and hit["kind"] in ("table_row", "figure"):
            ctx_lines = hit["context"].splitlines()
            print(f"    context: {ctx_lines[0]}")
            for extra in ctx_lines[1:]:
                label = "group" if extra.startswith("Group:") else "headers"
                val = extra.removeprefix("Group:").strip() if label == "group" else extra
                print(f"    {label}: {val}")
        elif hit["section"]:
            print(f"    section: {hit['section']}")
        print(f"    {hit['text']}")
        if hit["image"]:
            print(f"    picture, only if the above does not tell: files/{hit['paper']}/{hit['image']}")
    return 0


TITLE_SHOWN = 80
ALL_TOGETHER = 28000     # characters: AI apps cut off what a command prints beyond about 30,000
AT_ONCE = 3              # questions: with five in one command each got too little text, and a small AI judged wrongly


def _questions(given):
    """Several questions, each in quotes; or the words of one."""
    return given if len(given) > 1 and all(" " in one.strip() for one in given) else [" ".join(given)]


def _passages_shown(found):
    if not found["hits"]:
        return "Nothing found. Try other words for the same thing."
    first, *others = found["papers"]
    out = [f"Best paper: {first['file']} | {first['title']}"]
    if others:
        out.append("Then: " + "; ".join(f"{p['file']} ({p['title'][:TITLE_SHOWN]})" for p in others))
    for i, hit in enumerate(found["hits"], 1):
        where = f"page {hit['page_printed']}, lines {hit['line_start']}-{hit['line_end']}"
        out.append(f"\n[{i}] {hit['paper']}.md, {where}\n{hit['text']}")
    if found["others"]:
        out.append(f"\nOther figures and tables of {found['papers'][0]['file']} (line, page, caption):")
        out += [f"{line} p{page} {caption}" for line, page, caption in found["others"]]
    return "\n".join(out)


def _shortened(text, longest):
    """Whole lines, and a word on what is missing: silence would be taken for "the paper does not say so"."""
    if len(text) <= longest:
        return text
    return text[:longest].rsplit("\n", 1)[0] + "\n(shortened: ask this question alone to see more)"


def _cmd_read(argv):
    p = argparse.ArgumentParser(prog="paper2ai read", description="Read only a page, section, tables, figures, or line range.")
    p.add_argument("folder", help="folder of converted papers")
    p.add_argument("paper", help="paper filename or stem")
    p.add_argument("--page", default="", help="printed page or PDF page number")
    p.add_argument("--section", default="", help="section heading substring")
    p.add_argument("--tables", action="store_true", help="print all tables of this paper")
    p.add_argument("--figures", action="store_true", help="print all figures of this paper")
    p.add_argument("--lines", default="", help="line range START:END")
    p.add_argument("--json", action="store_true", dest="as_json")
    args = p.parse_args(argv)
    kind = "tables" if args.tables else "figures" if args.figures else ""
    res = index.read_slice(_folder(args.folder), args.paper, page=args.page, section=args.section, kind=kind, lines=args.lines)
    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["content"] or "(nothing matched)")
    return 0


def _cmd_survey(argv):
    p = argparse.ArgumentParser(prog="paper2ai survey",
                                description="Paper-grouped digest of all matching papers in one 0-token call.")
    p.add_argument("folder", help="folder of converted papers")
    p.add_argument("query", nargs="+", help="topic or metric to survey across the library")
    p.add_argument("--max-papers", type=int, default=25, help="maximum matching papers to show (default: 25)")
    p.add_argument("--json", action="store_true", dest="as_json")
    args = p.parse_args(argv)
    res = index.survey(_folder(args.folder), " ".join(args.query), max_papers=args.max_papers)
    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(f"{res['shown_papers']} of {res['matched_papers']} matching papers shown "
          f"(across {res['total_papers']} total, {res['ms']} ms, 0 AI tokens)")
    if res["all_files"]:
        print(f"All {res['matched_papers']} matched files:")
        for i, item in enumerate(res["all_files"], 1):
            print(f"  {i}. {item['file']} ({item['year'] or 'n.d.'})")
    for i, item in enumerate(res["papers"], 1):
        doubt = f" | {item['tables_doubtful']} DOUBTFUL table(s)" if item["tables_doubtful"] else ""
        print(f"\n[{i}] {item['file']} ({item['year'] or 'n.d.'}, {item['pages']}p, "
              f"{item['tables_verified']} tables, {item['figures_count']} figs{doubt})")
        if item["sample"]:
            print(f"    sample: {item['sample']}")
        if t := item["table_hit"]:
            hdr = t["context"].splitlines()[-1] if t["context"] else ""
            print(f"    table (p. {t['page_printed']}, {t['status']}): {hdr} || {t['text'][:180]}")
        if f := item["figure_hit"]:
            print(f"    figure (p. {f['page_printed']}, {f['status']}): {f['context'][:80]} — {f['text'][:180]}")
        if (txt := item["text_hit"]) and txt not in (item["table_hit"], item["figure_hit"]):
            print(f"    text (p. {txt['page_printed']}): {txt['text'][:200]}")
    return 0


def _cmd_index(argv):
    p = argparse.ArgumentParser(prog="paper2ai index", description="Turn search on for a folder of converted papers, or off.")
    p.add_argument("folder", help="folder of converted papers")
    p.add_argument("--off", action="store_true", help="turn it off again; the papers stay as they are")
    args = p.parse_args(argv)
    folder = _existing(args.folder)
    if args.off:
        index.turn_off(folder)
        print("Search is off.")
    else:
        print(f"Search is on: {index.turn_on(folder)['papers']} papers.")
    overview.write(folder)
    return 0


HANDLERS = {"find": _cmd_find, "survey": _cmd_survey, "read": _cmd_read, "index": _cmd_index}


def dispatch(name, argv):
    return HANDLERS[name](argv)
