"""Does an AI find the false claims in a draft, and leave the true ones alone? The protocol is in BENCHMARK.md.

    python evaluation/check_draft.py make   PAPERS_DIR
    python evaluation/check_draft.py ask    PAPERS_DIR OUT --arm pdf ours-claude-sonnet-5-6-low mineru --model claude-haiku-5-5:low
    python evaluation/check_draft.py report PAPERS_DIR OUT

PAPERS_DIR is that of long_use_questions.py and ask_rows.py, whose questions and rows must exist. `make` writes drafts.json; no program's file is read for it."""
import argparse
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask_library
import ask_paragraphs as drafts
from ask_papers import listed
from library_questions import coin
from long_use_questions import WRITER, by_hash, is_the_cell, schema, where_printed, words_of_pages
from new_papers_report import SIDE, lead
from score_new_papers import numbers, shown

from paper2ai import readers

WANTED = {"table": 80, "figure": 35, "text": 40}
SENTENCES, SIDES = 5, ("true", "false")
WRITE = """The first picture part is the first page of a paper, the other the page in question. Write a sentence as it could stand in the literature review of a researcher, naming the study by its authors and year, and a second version of it that is false.
`true` says what the paper says, in your own words, exact enough that only one place of the paper decides it. `false` is the same sentence with one thing changed, so that the paper contradicts it. Nothing about the wording may show which one is false. Do not mention pages or the numbers of tables and figures.
In `changed` say what was changed and what the paper says. If no such pair is possible, set `usable` to no and leave the rest empty; else yes.

{what}"""
CELL = """The fact is one cell of the table whose LaTeX stands below. Row: {row}. The cell: {cell}. Say in words which row and which column it is, and give the value as printed. In the false version the value is {false} instead, and nothing else differs.

{latex}"""
FACT = """The fact: asked "{question}", the paper answers: {answer} ({accept})
{how}"""
HOW = {"figure": "It is seen only in the figure. For the false version change what a hasty reader of the figure gets wrong: the neighbouring curve, bar or panel, the opposite direction, or a value clearly further off than the tolerance.",
       "text": "For the false version change the value, the direction, the condition or the group, to something that could well be true."}


def false_values(row, others):
    """What a damaged table would show in place of each number cell of a row: (cell, false value, kind of damage)."""
    cells = row.split(" & ")
    for n, cell in enumerate(cells):
        if not n or not numbers(cell):
            continue
        if cell.count("-") and re.search(r"-\s*\$?\s*\.?\d", cell):
            yield cell, re.sub(r"-(?=\s*\$?\s*\.?\d)", "", cell, count=1), "lost minus"
        if n + 1 < len(cells) and numbers(cells[n + 1]) and not is_the_cell(cells[n + 1], cell):
            yield cell, cells[n + 1], "neighbouring column"
        for other in others:
            there = other.split(" & ")
            if len(there) == len(cells) and numbers(there[n]) and not is_the_cell(there[n], cell):
                yield cell, there[n], "another row"
                break


def table_facts(folder):
    """One cell of each drawn row whose number stands nowhere else in the paper."""
    tables = {t["id"]: t for t in json.loads((folder / "tables.json").read_text("utf-8"))}
    rows = json.loads((folder / "rows-easy.json").read_text("utf-8"))
    from ask_rows import rows_of
    for asked in by_hash(rows, lambda r: f"draft {r['id']}"):
        table, words = tables[asked["table"]], "\n".join(words_of_pages(folder / "pdf" / f"{asked['paper']}.pdf"))
        often = Counter(n.lstrip("-") for n in numbers(words))
        others = [row for _, row in rows_of(table) if row != asked["row"]]
        found = [f for f in false_values(asked["row"], others) if often[numbers(f[0])[0].lstrip("-")] <= 1 and len(numbers(f[0])[0]) > 2]
        if found:
            cell, false, kind = by_hash(found, lambda f, a=asked: f"{a['id']} {f}")[0]
            yield {"id": f"{asked['id']} cell", "paper": asked["paper"], "kind": "table", "damage": kind, "pages": where_printed(table, folder), "cell": cell, "false_cell": false,
                   "what": CELL.format(row=asked["question"].rsplit("LaTeX: ", 1)[-1], cell=cell, false=false, latex="\n".join([*table["macros"], table["latex"]]))}


def other_facts(folder, dropped):
    for q in by_hash(json.loads((folder / "questions.json").read_text("utf-8"))["questions"], lambda q: f"draft {q['id']}"):
        if q["kind"] != "table" and q["id"] not in dropped:
            yield {"id": q["id"], "paper": q["paper"], "kind": q["kind"], "damage": q["kind"], "pages": q["pages"],
                   "what": FACT.format(question=q["question"], answer=q["answer"], accept=q["accept"], how=HOW[q["kind"]])}


def written(fact, folder, writer):
    """The fact with its two sentences, or None. Of a table the script checks that each holds its own value and not the other."""
    picture = shown(folder / "pdf" / f"{fact['paper']}.pdf", list(dict.fromkeys([1, *fact["pages"]])))
    reply = writer.ask(WRITE.format(what=fact["what"]), picture, schema(*SIDES, "changed"))
    if reply["usable"] == "no" or reply["true"] == reply["false"]:
        return None
    if fact["kind"] == "table":
        right, wrong = ({n.lstrip("-") for n in numbers(reply[side])} for side in SIDES)
        lost_minus = fact["damage"] == "lost minus"
        if not {n.lstrip("-") for n in numbers(fact["cell"])} <= right or not lost_minus and (
                {n.lstrip("-") for n in numbers(fact["cell"])} <= wrong or not {n.lstrip("-") for n in numbers(fact["false_cell"])} <= wrong):
            return None
    return {**fact, **{k: reply[k] for k in (*SIDES, "changed")}}


def grouped(facts):
    """Drafts of five sentences on five papers, the kinds mixed; what is left over is dropped."""
    waiting, groups = by_hash(facts, lambda f: f"group {f['id']}"), []
    while True:
        group = []
        often = Counter(f["paper"] for f in waiting)
        for fact in sorted(waiting, key=lambda f: -often[f["paper"]]):          # papers with many sentences first, or they are left over
            if len(group) < SENTENCES and fact["paper"] not in {f["paper"] for f in group}:
                group.append(fact)
        if len(group) < SENTENCES:
            return groups
        waiting = [f for f in waiting if f not in group]
        groups.append(by_hash(group, lambda f: f"order {f['id']}"))


def make(folder, share):
    dropped = json.loads((folder / "graded" / "checked.json").read_text("utf-8"))["drop"] if (folder / "graded" / "checked.json").exists() else {}
    waiting, writer, facts = defaultdict(list), readers.choose("claude", WRITER), []
    for fact in (*table_facts(folder), *other_facts(folder, dropped)):
        waiting[fact["kind"]].append(fact)
    for kind, wanted in WANTED.items():
        wanted, found = round(wanted * share), []
        while waiting[kind] and len(found) < wanted:
            batch, waiting[kind] = waiting[kind][:wanted - len(found)], waiting[kind][wanted - len(found):]
            with ThreadPoolExecutor(4) as pool:
                found += filter(None, pool.map(lambda f: written(f, folder, writer), batch))
        facts += found
    out = []
    for n, group in enumerate(grouped(facts), 1):
        sentences = [{"id": f["id"], "file": f["paper"], "kind": f["kind"], "damage": f["damage"], "where": f"pp. {min(f['pages'])}-{max(f['pages'])}", "text": f[side],
                      "verdict": "supported" if side == "true" else "contradicted", "changed": f["changed"]} for f in group for side in [coin(f"draft side {f['id']}", SIDES)]]
        out.append({"id": f"DRAFT-{n}", "task": "paragraph", "pilot": False, "sentences": sentences, "question": "\n".join(f"{i}. {s['text']}" for i, s in enumerate(sentences, 1))})
    (folder / "drafts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    print(len(out), "drafts;", Counter((s["kind"], s["verdict"]) for d in out for s in d["sentences"]), Counter(s["damage"] for d in out for s in d["sentences"] if s["verdict"] == "contradicted"))


def report(folder, out):
    asked = {d["id"]: d for d in json.loads((folder / "drafts.json").read_text("utf-8"))}
    path = out / "checked.json"
    fixed = json.loads(path.read_text("utf-8")) if path.exists() else {}          # {"drop": {sentence: why}, "verdict": {sentence: the right one}}
    for draft in asked.values():
        for s in draft["sentences"]:
            s["verdict"] = fixed.get("verdict", {}).get(s["id"], s["verdict"])
    about = {s["id"]: s for d in asked.values() for s in d["sentences"] if s["id"] not in fixed.get("drop", {})}
    runs, lines = ask_library.records(out), []
    corrections, found = drafts.grade(asked, runs, out), defaultdict(dict)
    for r in runs:
        given = {row["number"]: row for row in r.get("rows", [])}
        for number, s in enumerate(asked[r["id"]]["sentences"], 1):
            row = given.get(number, {"verdict": "not found", "correction": "", "page": ""})
            if s["id"] in about:
                found[r["model"], r["arm"]][s["id"]] = {"said": row["verdict"], "page": drafts.is_page(row["page"], s["where"]) or number_in(row["page"], s["where"]),
                                                        "mended": corrections.get(f"{s['id']}|{row['correction']}") == "right"}
    for (model, arm), said in sorted(found.items()):
        false, true = ([i for i in said if about[i]["verdict"] == v] for v in ("contradicted", "supported"))
        mine = [r for r in runs if (r["model"], r["arm"]) == (model, arm) and "tokens" in r]
        kinds = ", ".join(f"{k} {sum(said[i]['said'] == 'contradicted' for i in false if about[i]['kind'] == k)}/{sum(about[i]['kind'] == k for i in false)}" for k in WANTED)
        cost = " | ".join(f"{sum(c(r) for r in mine) / len(mine):,.{d}f} {k}" for (k, c), d in zip(list(ask_library.COSTS.items())[:3], (0, 4, 1)))
        lines.append(f"{model:22}{arm:28} false found {sum(said[i]['said'] == 'contradicted' for i in false)}/{len(false)} ({kinds}), rightly corrected {sum(said[i]['mended'] for i in false)}"
                     f" | true accused {sum(said[i]['said'] == 'contradicted' for i in true)}/{len(true)}, not found {sum(v['said'] == 'not found' for v in said.values())}"
                     f" | all right {sum(said[i]['said'] == about[i]['verdict'] for i in said)}/{len(said)} | page {sum(v['page'] for v in said.values())}/{len(said)} | {cost}")
    for (model, arm), said in sorted(found.items()):
        ours = found.get((model, "ours-claude-sonnet-5-6-low"))
        if ours and said is not ours:
            both = [i for i in ours if i in said]
            lines.append("{}: ours leads {} by {:.1f} points of right verdicts ({:.1f} to {:.1f})".format(model, arm, *lead(
                [(about[i]["file"], ours[i]["said"] == about[i]["verdict"], said[i]["said"] == about[i]["verdict"]) for i in both], side=SIDE)))
    print("\n".join(lines))


def number_in(given, where):
    """A page between the first and last of a table over several pages."""
    first, last = map(int, re.findall(r"\d+", where))
    return any(first <= int(n) <= last for n in re.findall(r"\d+", given)[:3])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["make", "ask", "report"])
    parser.add_argument("papers", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--arm", nargs="+")
    parser.add_argument("--model", default="claude-haiku-5-5:low")
    parser.add_argument("--at-once", type=int, default=6)
    parser.add_argument("--share", type=float, default=1, help="of the 155 sentences, for a pilot")
    parser.add_argument("--setup", type=Path, help="a program the AI may use, see SETUP in ask_library.py")
    args = parser.parse_args()
    if args.action == "make":
        make(args.papers, args.share)
    elif args.action == "ask":
        ask_library.TASKS["paragraph"], ask_library.SCHEMAS["paragraph"] = drafts.TASK, {"rows": listed("rows", drafts.ROW)["properties"]["rows"]}
        ask_library.SETUP.update(json.loads(args.setup.read_text("utf-8")) if args.setup else {})
        ask_library.ask(args.papers / "out", args.out, json.loads((args.papers / "drafts.json").read_text("utf-8")), args.arm, args.model, args.at_once)
    else:
        report(args.papers, args.out)


if __name__ == "__main__":
    main()
