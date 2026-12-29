"""Does an AI find ALL studies of a folder that fit a question, and name none that does not? The protocol is in BENCHMARK.md.

    python evaluation/find_all.py read   PAPERS_DIR
    python evaluation/find_all.py ask    PAPERS_DIR OUT --arm pdf ours-claude-sonnet-5-6-low --run 1
    python evaluation/find_all.py report PAPERS_DIR OUT

`read` asks two AIs of different companies the three questions about every PDF, page by page as pictures, and writes sheet.json; where they differ, somebody
looks at the page and writes truth.json: {question: {paper: value}, "either": the same for papers that can be seen both ways}. No program's file is read for it."""
import argparse
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

import ask_library
from ask_papers import listed
from long_use_questions import words_of_pages

from paper2ai import readers

READERS = {"claude": "claude-opus-5-6:low", "agy": "gemini-helium-low"}
TEXT = {"type": "string"}
QUESTIONS = {
    "people": "Which of these papers report a study of their own with human participants, patients or raters (people who took part, were scanned, surveyed or asked to judge; not data that others had published)? Give for each how many people took part.",
    "code": "Which of these papers say where their own code or data can be had, with an address or repository name? Give for each the address or name as printed. Papers that only promise to share, or share on request, do not count.",
    "models": "Which of these papers run experiments with large language models (text generating models such as GPT, Llama, Qwen, Claude, Gemini, DeepSeek)? Give for each the names of the models tested."}
ASK = """This folder is a researcher's library of scientific papers. Go through all of it, so that no paper is missed, and use only these papers, not your memory.

{question}

Give one entry in `papers` for each paper that fits, with the name of its file in `file`, and the value asked for in `value`; none for the others."""
FOUND = {"papers": listed("papers", {"file": TEXT, "value": TEXT})["properties"]["papers"]}
READ = """This is the full text of a scientific paper, taken from its PDF. Answer three questions about it. For each give `yes` or `no`, the value asked for (empty if no), and the sentence that proves it, letter by letter.

{questions}

# The paper

{text}"""
LONGEST = 240_000        # letters of a paper that a reader gets: references and appendices of the longest are cut


def answer_shape():
    fields = {f"{q}_{part}": ({"type": "string", "enum": ["yes", "no"]} if part == "fits" else TEXT) for q in QUESTIONS for part in ("fits", "value", "proof")}
    return {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}


def read(folder):
    """What each reader says of each paper. A blank picture goes along, because the reader interface wants one."""
    from PIL import Image
    blank, using = Image.new("RGB", (8, 8), "white"), {name: readers.choose(name, model) for name, model in READERS.items()}
    told = "\n".join(f"{name}: {re.sub('Which of these papers', 'Does this paper', q)}" for name, q in QUESTIONS.items())

    def one(job):
        pdf, name = job
        text = "\n".join(f"[page {n}]\n{page}" for n, page in enumerate(words_of_pages(pdf), 1))[:LONGEST]
        return pdf.stem, name, using[name].ask(READ.format(questions=told, text=text), blank, answer_shape())

    said = defaultdict(dict)
    with ThreadPoolExecutor(6) as pool:
        for paper, name, reply in pool.map(one, [(pdf, name) for pdf in sorted((folder / "pdf").glob("*.pdf")) for name in READERS]):
            said[paper][name] = reply
    (folder / "sheet.json").write_text(json.dumps(said, ensure_ascii=False, indent=1), "utf-8")
    for q in QUESTIONS:
        votes = [[s[name][f"{q}_fits"] for name in READERS] for s in said.values()]
        print(q, "both yes", votes.count(["yes", "yes"]), "both no", votes.count(["no", "no"]), "differ", sum(len({*v}) == 2 for v in votes))


def score(named, truth, either=()):
    """(found, missed, wrongly named) by file, whatever the ending. What can be seen both ways counts for nothing."""
    files = {re.sub(r"\.(pdf|md)$", "", n.strip().split("/")[-1]) if not n.strip().endswith("markdown.md") else n.strip().removesuffix("markdown.md").rstrip("/").split("/")[-1] or "markdown.md" for n in named}
    return files & truth.keys(), truth.keys() - files, files - truth.keys() - {*either}


def report(folder, out):
    truth = json.loads((folder / "truth.json").read_text("utf-8"))
    runs = defaultdict(list)
    for r in ask_library.records(out):
        runs[r["arm"]].append(r)
    for arm, mine in sorted(runs.items()):
        cells, marks = [], []
        for q in QUESTIONS:
            of = [score([p["file"] for p in r.get("papers", [])], truth[q], truth["either"][q]) for r in mine if r["id"].startswith(q)]
            cells.append(f"{q} found {'/'.join(str(len(f)) for f, _, _ in of)} of {len(truth[q])}, wrong {'/'.join(str(len(w)) for _, _, w in of)}")
            marks += [2 * len(f) / (2 * len(f) + len(m) + len(w)) for f, m, w in of]
        cost = ", ".join(f"{mean(c(r) for r in mine if 'tokens' in r):,.{d}f} {k}" for (k, c), d in zip(list(ask_library.COSTS.items())[:3], (0, 4, 0)))
        print(f"{arm:28} F1 {mean(marks):.1%} | " + " | ".join(cells) + f" | {cost}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["read", "ask", "report"])
    parser.add_argument("papers", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--arm", nargs="+")
    parser.add_argument("--model", default="claude-haiku-5-5:low")
    parser.add_argument("--at-once", type=int, default=6)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--setup", type=Path, help="a program the AI may use, see SETUP in ask_library.py")
    args = parser.parse_args()
    if args.action == "read":
        read(args.papers)
    elif args.action == "ask":
        ask_library.SETUP.update(json.loads(args.setup.read_text("utf-8")) if args.setup else {})
        ask_library.TASKS["all"], ask_library.SCHEMAS["all"] = "\n\n".join(filter(None, [ask_library.SETUP.get("begin"), ASK])), FOUND
        asked = [{"id": f"{q}-{n}", "task": "all", "question": text} for n in range(1, args.runs + 1) for q, text in QUESTIONS.items()]
        ask_library.ask(args.papers / "out", args.out, asked, args.arm, args.model, args.at_once)
    else:
        report(args.papers, args.out)


if __name__ == "__main__":
    main()
