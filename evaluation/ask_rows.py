"""Does an AI get a whole table right, each value under its column and in its group? One new chat for each table. The protocol is in BENCHMARK.md.

    python evaluation/ask_rows.py make   PAPERS_DIR
    python evaluation/ask_rows.py ask    PAPERS_DIR OUT --arm pdf ours-claude-sonnet-5-6-low mineru marker --model claude-haiku-5-5:low
    python evaluation/ask_rows.py grade  PAPERS_DIR OUT
    python evaluation/ask_rows.py report PAPERS_DIR OUT

PAPERS_DIR comes from new_papers.py. `make` takes every table with headings over
several columns or groups of rows, as the authors' LaTeX says, and writes nested.json. No program's file is read for it."""
import argparse
import json
import random
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask_library
from ask_papers import claude, listed
from score_new_papers import body_of, numbers, plain_words

FEWEST = 3               # numbers in a row, or it says little about the columns
TEXT = {"type": "string"}
TASK = """This folder is a researcher's library of scientific papers. The researcher needs one table of one paper in full, to compare it with others. Take it from these papers only, not from memory.

{question}

Give it in `table` as a Markdown table: every row and every column, every value exactly as printed, with sign, star, unit and power of ten. Where a heading stands over several columns, put it into the name of each of them; where a label stands for several rows, repeat it in each. In `page` give the page."""
CELLS = {"table": TEXT, "page": TEXT}
GRADE = """The LaTeX of a table of a paper, and several answers that copy it. An answer is `right` when somebody who has only it would not be misled anywhere: every value is there, under the right column with its group, in the right row with its group, and none is wrong. A lost minus sign, star or
power of ten, a value in a neighbouring column, a missing row, or a group heading over the wrong columns makes it `wrong`. Do not count: bold, colour, spacing, notation (10^{{-3}} or 10⁻³), a shortened but clear name, notes and caption, merged labels written once or repeated, arrows and ranks in headings. `none`: it says that it did not find the table.
In `why` name the first fault in a few words.

{latex}

{answers}"""
VERDICTS = listed("verdicts", {"answer": {"type": "integer"}, "verdict": {"enum": ["right", "wrong", "none"]}, "why": TEXT})
JUDGE = "claude-opus-5-6:low"


def cells_of(row):
    row = re.sub(r"\\(?:hline|toprule|midrule|bottomrule|addlinespace)(?:\[[^\]]*\])?|\\(?:cmidrule|cline)(?:\([^)]*\))?\{[^}]*\}", " ", row)
    return [c.strip() for c in re.split(r"(?<!\\)&", row)]


def rows_of(table):
    """(label with its group, row) of the rows that one can ask for: a label of their own, and enough numbers. A group is a cell over
    several rows, or a line of its own that stands over the rows below it."""
    found, group, over = [], "", ""
    for row in re.split(r"\\\\|\\tabularnewline", body_of(table)):
        cells = cells_of(row)
        if spans := re.match(r"\\multirow\s*(?:\[[^\]]*\])?\{[^}]*\}\s*(?:\[[^\]]*\])?\{[^}]*\}\s*\{(.*)\}\s*$", cells[0], re.S):
            group, cells = spans[1], ["", *cells[1:]]
        elif len(cells) == 1 and (alone := re.match(r"\\multicolumn\{\d+\}\{[^}]*\}\{(.*)\}\s*$", cells[0], re.S)):
            over, group = alone[1], ""
            continue
        elif cells[0]:
            group = ""
        first = next((i for i, c in enumerate(cells) if i and numbers(c)), len(cells))          # a name such as GPT-4 is a label too
        label = " ".join(c for c in cells[:first] if c)
        if not any(re.search(r"\\multi|\\colhead", c) for c in cells) and re.search(r"[A-Za-z]{2}", f"{group}{label}") and sum(bool(numbers(c)) for c in cells[1:]) >= FEWEST:
            found.append((", ".join(filter(None, (over, group, label))), " & ".join(cells)))
    often = Counter(plain_words(label) for label, _ in found)
    return [(label, row) for label, row in found if often[plain_words(label)] == 1]


def is_nested(table):
    """Headings over several columns, or groups of rows: what a converter has to understand, and not only to copy."""
    return bool(re.search(r"\\multirow|\\multicolumn\s*\{(?:[2-9]|1\d)\}", body_of(table)))


def make(folder):
    printed = {v["id"] for v in json.loads((folder / "versions.json").read_text("utf-8"))}
    asked = []
    for table in json.loads((folder / "tables.json").read_text("utf-8")):
        if table["id"] in printed and is_nested(table):
            asked.append({"id": table["id"].replace("#", "-table-"), "table": table["id"], "paper": table["paper"], "task": "row", "pilot": False,
                          "question": f"Paper: {table['title']}\nCaption of the table, as LaTeX: {table['caption'] or '(none)'}"})
    (folder / "nested.json").write_text(json.dumps(asked, ensure_ascii=False, indent=1), "utf-8")
    print(len(asked), "tables with groups, of", len({q["paper"] for q in asked}), "papers")


def grade(folder, out):
    """All answers to a row together, in a drawn order and without names."""
    tables = {t["id"]: t for t in json.loads((folder / "tables.json").read_text("utf-8"))}
    asked, given = json.loads((folder / "nested.json").read_text("utf-8")), defaultdict(list)
    for r in ask_library.records(out):
        given[r["id"]].append(r)

    def one(q):
        mine = random.Random(q["id"]).sample(given[q["id"]], len(given[q["id"]]))
        told = "\n\n".join(f"Answer {n}:\n{r.get('table') or 'not found'}" for n, r in enumerate(mine, 1))
        table = tables[q["table"]]
        said = claude(GRADE.format(latex="\n".join([*table["macros"], table["latex"]]), answers=told), VERDICTS, JUDGE)["structured_output"]["verdicts"]
        verdict = {v["answer"]: v for v in said}
        return [{"id": q["id"], "arm": r["arm"], "model": r["model"], **{k: verdict[n][k] for k in ("verdict", "why")}} for n, r in enumerate(mine, 1)]

    with ThreadPoolExecutor(4) as pool:
        grades = [g for some in pool.map(one, [q for q in asked if given[q["id"]]]) for g in some]
    (out / "grades.json").write_text(json.dumps(grades, ensure_ascii=False, indent=1), "utf-8")


def report(folder, out):
    from new_papers_report import SIDE, judged, lead
    grades = json.loads((out / "grades.json").read_text("utf-8"))
    papers = {q["id"]: q for q in json.loads((folder / "nested.json").read_text("utf-8"))}
    right = {(g["arm"], g["id"]): g["verdict"] == "right" for g in grades}
    arms, marks = sorted({g["arm"] for g in grades}), judged(folder)[0]
    ids = [i for i in papers if all((arm, i) in right for arm in arms)]
    runs = {(r["arm"], r["id"]): r for r in ask_library.records(out)}
    print(len(ids), "tables asked in every arm")
    for arm in arms:
        kinds = Counter(g["verdict"] for g in grades if g["arm"] == arm and g["id"] in ids)
        mean = {k: sum(cost(runs[arm, i]) for i in ids if "tokens" in runs[arm, i]) / len(ids) for k, cost in ask_library.COSTS.items()}
        line = f"{arm:30} right {kinds['right']} ({kinds['right'] / len(ids):.1%}), wrong {kinds['wrong']}, not found {kinds['none']} | {mean['tokens']:,.0f} tokens, {mean['seconds']:.1f} s, ${mean['dollars']:.4f}"
        damaged = [i for i in ids if marks.get((papers[i]["table"], arm)) is False]
        print(line + (f" | of {len(damaged)} of them this program had wrong in its file: {sum(right[arm, i] for i in damaged)} right" if damaged else ""))
    for arm in arms[:]:
        if arm != "ours-claude-sonnet-5-6-low":
            print("ours leads {} by {:.1f} points ({:.1f} to {:.1f})".format(arm, *lead([(papers[i]["paper"], right["ours-claude-sonnet-5-6-low", i], right[arm, i]) for i in ids], side=SIDE)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["make", "ask", "grade", "report"])
    parser.add_argument("papers", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--arm", nargs="+")
    parser.add_argument("--model", default="claude-haiku-5-5:low")
    parser.add_argument("--at-once", type=int, default=6)
    parser.add_argument("--setup", type=Path, help="a program the AI may use, see SETUP in ask_library.py")
    args = parser.parse_args()
    if args.action == "make":
        make(args.papers)
    elif args.action == "ask":
        ask_library.TASKS["row"], ask_library.SCHEMAS["row"] = TASK, CELLS
        ask_library.SETUP.update(json.loads(args.setup.read_text("utf-8")) if args.setup else {})
        ask_library.ask(args.papers / "out", args.out, json.loads((args.papers / "nested.json").read_text("utf-8")), args.arm, args.model, args.at_once)
    else:
        {"grade": grade, "report": report}[args.action](args.papers, args.out)


if __name__ == "__main__":
    main()
