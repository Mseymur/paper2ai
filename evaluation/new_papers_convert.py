"""Runs two of the programs of PLAN-new-papers.md: ours, and an AI that simply gets the PDF and is asked for one table.

    PYTHONPATH=FROZEN_COPY python evaluation/new_papers_convert.py ours PAPERS_DIR claude-sonnet-5-6:low
    python evaluation/new_papers_convert.py pdf PAPERS_DIR claude-sonnet-5-6:low

The results go to PAPERS_DIR/out/ours-MODEL or pdf-MODEL. What is there already is kept, so a stopped run can go on."""
import argparse
import json
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from paper2ai import convert, layout, readers

AT_ONCE = {"ours": 1, "pdf": 5}          # PDFium does one thing at a time: for more papers at once start this several times, with --part
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["table"], "properties": {"table": {"type": "string"}}}
QUESTION = """Read paper.pdf. Copy one table of it completely and exactly as a Markdown table: every row, every column, every value with its signs and stars. Repeat a merged cell in each row or column it covers. It is the table with this caption, given as LaTeX: {caption}
Its heading row: {heading}"""
FROZEN = "frozen/"



def ours(papers, out, model, paper):
    began = time.time()
    reader = readers.choose("claude", model)
    result = convert.convert(papers / "pdf" / f"{paper}.pdf", reader, layout.Layout())
    if reader.blocked:                                   # a usage limit is no fault of the program: once more later
        raise RuntimeError(f"to be converted again: {reader.blocked}")
    convert.save(result, out)
    return {"requests": result.report["requests"], "used": result.report.get("used"), "seconds": round(time.time() - began, 1)}


def asked(papers, out, model, table):
    kind, _, effort = model.partition(":")
    body = re.split(r"\\begin\{(?:tabular[*x]?|tabulary|longtable\*?|deluxetable\*?|tblr|array)\}", table["latex"])[-1]
    heading = " ".join(re.sub(r"\\(?:toprule|hline|midrule|centering)", " ", body.split(r"\\")[0]).split())
    with tempfile.TemporaryDirectory(prefix="new-papers-") as place:
        shutil.copy(papers / "pdf" / f"{table['paper']}.pdf", Path(place) / "paper.pdf")
        done = subprocess.run(
            ["claude", "--print", "--restricted", "--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--no-chrome",
             "--disable-slash-commands", "--permission-mode", "dontAsk", "--tools", "Read", "--allowedTools", "Read(./paper.pdf)",
             "--output-format", "json", "--json-schema", json.dumps(SCHEMA), "--model", kind, "--effort", effort],
            input=QUESTION.format(caption=table["caption"] or "(none)", heading=heading[:300]), cwd=place, capture_output=True, text=True,
            timeout=900, check=False)
    reply = json.loads(done.stdout)
    if not reply.get("structured_output"):
        raise RuntimeError(f"no answer: {str(reply.get('result'))[:300]}")
    (out / f"{table['id'].replace('#', '-table-')}.md").write_text(reply["structured_output"]["table"] + "\n", "utf-8")
    return {"dollars": reply["total_cost_usd"], "seconds": reply["duration_ms"] / 1000}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("program", choices=AT_ONCE)
    parser.add_argument("papers", type=Path)
    parser.add_argument("model")
    parser.add_argument("--part", default="1/1", help="such as 2/3: the second of three equal parts")
    args = parser.parse_args()
    chosen = json.loads((args.papers / "tables.json").read_text("utf-8"))
    part, parts = map(int, args.part.split("/"))
    out = args.papers / "out" / f"{args.program}-{args.model.replace(':', '-')}"
    out.mkdir(parents=True, exist_ok=True)
    if args.program == "ours" and FROZEN not in convert.__file__:
        parser.error(f"this is not the frozen program: {convert.__file__}")
    jobs = dict.fromkeys(t["paper"] for t in chosen) if args.program == "ours" else {t["id"].replace("#", "-table-"): t for t in chosen}

    def one(name):
        if (out / f"{name}.md").exists():
            return
        try:
            told = ours(args.papers, out, args.model, name) if args.program == "ours" else asked(args.papers, out, args.model, jobs[name])
        except Exception as error:                       # noqa: BLE001  one paper that fails must not end the run; it is listed
            told = {"error": f"{type(error).__name__}: {error}"[:400]}
        with (args.papers / f"{out.name}.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"name": name, **told}, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(AT_ONCE[args.program]) as pool:
        list(pool.map(one, [*jobs][part - 1::parts]))


if __name__ == "__main__":
    main()
