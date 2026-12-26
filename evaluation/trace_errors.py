"""Find the step at which a right answer turns wrong: the AI's, or one of ours.

    python evaluation/trace_errors.py record BENCH_DIR TRACE.json --split dev --reader agy    # replays kept answers
    python evaluation/trace_errors.py score  BENCH_DIR TRACE.json               # needs olmocr/bench, like olmocr_bench.py

Every benchmark test about a table is asked again after each step of the program: the AI's first answer, the table chosen
and corrected with the PDF's characters, the table kept or demoted to plain text, and the finished file.
"""
import argparse
import collections
import json
from pathlib import Path

from olmocr_bench import CATEGORIES, content, sample

STEPS = ("first", "chosen", "kept", "file")
MEANING = {"yyyy": "right all the way", "nnnn": "wrong from the first answer on: the AI, a missed table, or the test"}


def record(bench, out, split, reader_name):
    """For every table page: what each step made of each table, taken from the program's own log."""
    from paper2ai import convert, layout, log, readers

    pages, reader, regions = {}, readers.choose(reader_name), layout.Layout()

    def refuse(*_):
        raise readers.ReaderError("this answer was not kept, and tracing asks nothing new", again=False)

    reader._send = refuse
    for name in sample(bench, split)["tables"]:
        history = log.Log()
        result = convert.convert(bench / "pdfs" / name, reader, regions, history=history, figures=False)
        items = {}
        for event in history.events:
            if event.get("item", "").startswith("table"):
                items.setdefault(event["item"], []).append(event)
        pages[name] = {"tables": [steps_of(events) for events in items.values()], "file": result.markdown}
    out.write_text(json.dumps(pages, ensure_ascii=False, indent=1), "utf-8")
    print(len(pages), "pages,", sum(len(p["tables"]) for p in pages.values()), "tables,", reader.calls, "requests refused")


def steps_of(events):
    """The history of one table in the terms of this script."""
    answers = [e["answer"]["html"] for e in events if "answer" in e]
    checked = min((e for e in events if "faults" in e), key=lambda e: e["faults"], default={})
    end = next(e for e in events if e["step"].startswith("table: "))
    return {"answers": answers, "chosen": checked.get("table", ""), "faults": checked.get("faults"), "kept": end["ours"],
            "state": end["step"].removeprefix("table: "), "why": end["why"]}


def text_after(page, step):
    """All tables of a page as they stood after one step."""
    if step == "file":
        return page["file"]
    if step == "first":
        return "\n\n".join(t["answers"][0] for t in page["tables"] if t["answers"])
    return "\n\n".join(t[step] for t in page["tables"])


def meaning(path):
    if path in MEANING:
        return MEANING[path]
    if path == "nnny":
        return "read with the whole page: a scan, or a table without a region of its own"
    if path[-1] == "y":
        return "repaired by us"
    return "ruined by us" if path[0] == "y" else "lost again"


def score(bench, trace, verbose):
    from olmocr.bench import tests
    original = tests.normalize_text
    tests.normalize_text = lambda text: content(original(text))
    pages, totals = json.loads(trace.read_text("utf-8")), collections.Counter()
    for test in tests.load_tests(str(bench / f"{CATEGORIES['tables']}.jsonl")):
        if test.pdf not in pages or isinstance(test, tests.BaselineTest):
            continue
        page = pages[test.pdf]
        verdicts = [test.run(text_after(page, step) or "none") for step in STEPS]
        path = "".join("y" if passed else "n" for passed, _ in verdicts)
        totals[path] += 1
        if verbose and path != "yyyy":
            states = ",".join(t["state"] for t in page["tables"]) or "no table found"
            print(f"{path} {test.pdf} [{states}] {next(why for ok, why in verdicts if not ok)[:200]}")
    print(f"{'after: ' + ' > '.join(STEPS):44} tests")
    for path, n in totals.most_common():
        print(f"{' '.join(path):8} {n:4}  {meaning(path)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["record", "score"])
    parser.add_argument("bench", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--split", choices=["dev", "held-out"], default="dev")
    parser.add_argument("--reader", default="agy")
    parser.add_argument("-v", "--verbose", action="store_true")
    options = parser.parse_args()
    if options.action == "record":
        record(options.bench, options.trace, options.split, options.reader)
    else:
        score(options.bench, options.trace, options.verbose)
