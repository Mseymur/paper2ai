"""The "true" measure of PLAN.md: does our file say what the page shows? Two AIs look at the picture of the page.

    python evaluation/judge_tables.py pick   BENCH_DIR OUT_DIR CASES.json            # needs olmocr/bench, like olmocr_bench.py
    python evaluation/judge_tables.py judge  BENCH_DIR OUT_DIR CASES.json --reader claude --model claude-opus-5-6:low
    python evaluation/judge_tables.py report BENCH_DIR OUT_DIR CASES.json

`pick` takes every failed table test of the final pages, 40 passed ones by chance, and 40 trial cases from the same passed
tests: half untouched, half with one wrong value planted beside the cell in question. A judge is told neither which is which nor
what the benchmark says. Where the two judges differ, `report` lists the case for a third look.
"""
import argparse
import collections
import json
import random
import re
from pathlib import Path

from olmocr_bench import CATEGORIES, content, sample

PASSES = TRIALS = 40
SIDES = {"up": "directly above it", "down": "directly below it", "left": "directly left of it", "right": "directly right of it",
         "top_heading": "the column heading above it", "left_heading": "the row heading left of it"}
QUESTION = """The picture shows one page of a document. Below is a text file that was made from this page by a program.
Judge one detail of it: the table cell that reads "{cell}", and {sides}.
Compare the page with the file for this detail only. The file may write things differently (HTML or Markdown tables, <sup>,
bold, [words in brackets] for a printed symbol, other spacing); that is fine.
It is wrong when a letter, digit, sign or unit differs, when the cell or its neighbour is missing, or when the file puts the
cell into another row or column than the page does.
First copy what the page shows, then what the file says, then decide.

The file:
{file}"""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["page_shows", "file_says", "same", "why"], "properties": {
    "page_shows": {"type": "string"}, "file_says": {"type": "string"}, "same": {"type": "string", "enum": ["yes", "no"]},
    "why": {"type": "string"}}}


def body(path):
    """Our file without its first lines, which speak of the program."""
    return re.sub(r"\A---\n.*?\n---\n", "", path.read_text("utf-8"), flags=re.S)


def planted(text, value):
    """`text` with one digit (or letter) of a cell changed, or None when the value stands there more than once."""
    spots = [m.start() for m in re.finditer(rf"(?<![\w.,]){re.escape(value)}(?![\w.,]\w)", text)]
    places = [i for i, c in enumerate(value) if c.isdigit()] or [i for i, c in enumerate(value) if c.isalpha()]
    if len(spots) != 1 or not places:
        return None
    at = spots[0] + places[len(places) // 2]
    new = str((int(text[at]) + 3) % 10) if text[at].isdigit() else ("e" if text[at] != "e" else "o")
    return text[:at] + new + text[at + 1:]


def pick(bench, out, cases):
    from olmocr.bench import tests
    original = tests.normalize_text
    tests.normalize_text = lambda text: content(original(text))
    source = bench / f"{CATEGORIES['tables']}.jsonl"
    raw = {test["id"]: test for test in map(json.loads, source.read_text("utf-8").splitlines())}
    wanted, failed, passed = set(sample(bench, "final")["tables"]), [], []
    for test in tests.load_tests(str(source)):
        if test.pdf in wanted and not isinstance(test, tests.BaselineTest):
            text = body(out / Path(test.pdf).with_suffix(".md"))
            asked = {side: words for side, words in SIDES.items() if raw[test.id].get(side)}
            case = {"id": test.id, "pdf": test.pdf, "cell": raw[test.id]["cell"], "sides": list(asked.values()),
                    "expected": {side: raw[test.id][side] for side in asked}, "text": text}
            (passed if test.run(text)[0] else failed).append(case)
    draw = random.Random(2026)
    chosen = draw.sample(passed, min(PASSES, len(passed)))
    trials, rest = [], [c for c in passed if c not in chosen]
    for case in draw.sample(rest, len(rest)):
        is_wrong = len(trials) % 2 == 1
        text = next((t for v in [case["cell"], *case["expected"].values()] if (t := planted(case["text"], v))), None) \
            if is_wrong else case["text"]
        if text and len(trials) < TRIALS:
            trials.append({**case, "text": text, "kind": "trial, planted" if is_wrong else "trial, untouched"})
    found = [*({**c, "kind": "failed"} for c in failed), *({**c, "kind": "passed"} for c in chosen), *trials]
    draw.shuffle(found)
    counts = {"passed": len(passed), "failed": len(failed)}
    cases.write_text(json.dumps({**counts, "cases": found}, ensure_ascii=False, indent=1), "utf-8")
    print(collections.Counter(c["kind"] for c in found), len(passed), "passed,", len(failed), "failed")


def judge(bench, cases, reader_name, model):
    from concurrent.futures import ThreadPoolExecutor

    from paper2ai import pdf, readers, visuals
    reader, found = readers.choose(reader_name, model), json.loads(cases.read_text("utf-8"))
    pictures = {}
    for name in {c["pdf"] for c in found["cases"]}:
        with pdf.Document(bench / "pdfs" / name) as document:
            pictures[name] = visuals.fit(document.picture(1, dpi=200))

    def one(case):
        sides = " and ".join(case["sides"]) or "its place in the table"
        try:
            return reader.ask(QUESTION.format(cell=case["cell"], sides=sides, file=case["text"]), pictures[case["pdf"]], SCHEMA)
        except readers.ReaderError as error:
            return {"same": "refused", "why": str(error), "page_shows": "", "file_says": ""}

    with ThreadPoolExecutor(3) as pool:
        verdicts = list(pool.map(one, found["cases"]))
    if reader.blocked:
        raise reader.blocked                             # a run that met a usage limit is void
    cases.with_suffix(f".{reader_name}-{model.replace(':', '-')}.json").write_text(
        json.dumps(verdicts, ensure_ascii=False, indent=1), "utf-8")


def true_share(passed, failed, false_passes, right_failures):
    """p(1 - f) + (1 - p)c, the formula fixed in PLAN.md. The last two are shares, not counts."""
    p = passed / (passed + failed)
    return p * (1 - false_passes) + (1 - p) * right_failures


def report(cases, decided):
    """`decided`: {case number: "yes" or "no"} of the third look."""
    found = json.loads(cases.read_text("utf-8"))
    judges = {p.name.removeprefix(cases.stem + ".").removesuffix(".json"): json.loads(p.read_text("utf-8"))
              for p in sorted(cases.parent.glob(cases.stem + ".*.json"))}
    for name, verdicts in judges.items():
        count = collections.Counter((c["kind"], v["same"]) for c, v in zip(found["cases"], verdicts, strict=True))
        print(name, dict(sorted(count.items())))
    final, open_cases = collections.defaultdict(list), 0
    for number, case in enumerate(found["cases"]):
        views = {name: verdicts[number] for name, verdicts in judges.items()}
        same = {v["same"] for v in views.values()}
        verdict = decided.get(str(number)) or (same.pop() if len(same) == 1 else "open")
        final[case["kind"]].append(verdict)
        open_cases += verdict in ("open", "refused")
        is_expected = verdict == ("no" if case["kind"] == "trial, planted" else "yes")
        if not is_expected or str(number) in decided:
            print(f"\n#{number} {case['kind']}: {verdict} | {case['pdf']} | cell {case['cell']!r}")
            print(f"   benchmark expects {case['expected']}")
            for name, view in views.items():
                print(f"   {name}: {view['same']} | page: {view['page_shows'][:160]} | file: {view['file_says'][:160]}")
                print(f"      {view['why'][:240]}")
    if open_cases:
        print(f"\n{open_cases} cases are open: look at the page, then give --decided '{{\"number\": \"yes\"}}'")
        return
    shares = {kind: verdicts.count("no") / len(verdicts) for kind, verdicts in final.items()}
    print("\nfalse among passed", f"{shares['passed']:.1%}", "| right among failed", f"{1 - shares.get('failed', 0):.1%}")
    print(f"true: {true_share(found['passed'], found['failed'], shares['passed'], 1 - shares.get('failed', 0)):.1%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["pick", "judge", "report"])
    parser.add_argument("bench", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--reader", default="claude")
    parser.add_argument("--model", default="")
    parser.add_argument("--decided", type=json.loads, default={})
    options = parser.parse_args()
    if options.action == "pick":
        pick(options.bench, options.out, options.cases)
    elif options.action == "judge":
        judge(options.bench, options.cases, options.reader, options.model)
    else:
        report(options.cases, options.decided)
