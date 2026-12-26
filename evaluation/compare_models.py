"""Which model at which effort reads tables best for its price? The protocol is in PLAN.md, question 2.

    python evaluation/compare_models.py run    BENCH_DIR RUNS --reader claude --model haiku:low --pages 20 --part 0/4
    python evaluation/compare_models.py score  BENCH_DIR RUNS --pages 20 [-v]       # needs olmocr/bench, like olmocr_bench.py

`run` converts fresh table pages and keeps one record per page and model: the code used, every answer, tokens, seconds and the
finished file, with the program's own detailed log beside it. It goes on where it stopped; a usage limit ends it without a record.
A second real run needs another --name and its own PAPER2AI_CACHE. `--bare` hides the PDF's own words from the AI.
"""
import argparse
import collections
import hashlib
import json
import random
import statistics
import time
from pathlib import Path

from olmocr_bench import CATEGORIES, FOR_MODELS, content, fresh
from trace_errors import steps_of

MEASURES = ("official", "content")
DENSE = 200              # words in a page's tables
ROUNDS = 4000            # of resampling
PRICES = {               # dollars per million tokens in and out, thinking is billed as output; read on 23 Dec 2026 from
    # https://aistudio.google.com/docs/pricing and https://platform.claude.com/docs/en/models/overview
    "gemini-helium": (1.5, 7.5), "gemini-4-hydrogen": (1.5, 7.5), "gemini-4-carbon": (4, 20),
    "gemini-4-neon": (3, 15),
    "claude-haiku-5-5": (0.1, 0.5), "claude-sonnet-5-6": (2, 10), "claude-opus-5-6": (4, 20),
    "claude-sonnet-5-5": (2, 10), "claude-opus-5-5": (4, 20)}


def fingerprint():
    """Of the program's code, so that no two versions are compared by mistake."""
    files = sorted((Path(__file__).parents[1] / "src" / "paper2ai").glob("*.py"))
    return hashlib.sha256(b"\0".join(f.read_bytes() for f in files)).hexdigest()[:12]


def run(bench, runs, options):
    from paper2ai import convert, layout, log, readers, visuals
    if options.bare:
        visuals._printed = lambda *_: ""
    code, reader, regions = fingerprint(), readers.choose(options.reader, options.model), layout.Layout()
    folder = runs / (options.name or f"{options.reader} {options.model}".replace(":", "-") + " bare" * options.bare)
    part, parts = map(int, options.part.split("/"))
    for name in fresh(bench, "tables")[:FOR_MODELS][:options.pages][part::parts]:
        target = folder / f"{Path(name).stem}.json"
        if target.exists():
            continue
        history, start = log.Log(), time.monotonic()
        result = convert.convert(bench / "pdfs" / name, reader, regions, history=history, figures=False)
        folder.mkdir(parents=True, exist_ok=True)
        target.with_suffix(".log.md").write_text(history.readable(), "utf-8")
        target.write_text(json.dumps({
            "page": name, "reader": options.reader, "model": reader.model, "code": code, "bare": options.bare,
            "seconds": round(time.monotonic() - start, 1), "file": result.markdown, **facts(history.events)},
            ensure_ascii=False, indent=1), "utf-8")


FIRST_LOOK = ("table compared with the PDF's words", "no table from this answer")


def facts(events):
    """What the log says about one page: its tables step by step, and what each request took."""
    items = collections.defaultdict(list)
    for event in events:
        if event.get("item", "").startswith("table"):
            items[event["item"]].append(event)
    return {"tables": [steps_of(group) for group in items.values()],
            "words": sum(len(e["words"].split()) for group in items.values() for e in group if e["step"] == "cut out"),
            "first": [next(({"faults": e["faults"], "words": e["words"]} if "faults" in e else None for e in group
                            if e["step"] in FIRST_LOOK), None)
                      for group in items.values()],
            "requests": [e["answer"].get("_used", {}) for e in events if "answer" in e],
            "failures": [e["error"] for e in events if e["step"] == "AI gave no usable answer"]}


def dollars(requests):
    """What the requests cost. A few answers kept from earlier say nothing about it: they count as much as the average."""
    total, known = 0, [used for used in requests if "model" in used]
    for used in known:
        if used.get("dollars") is not None:             # the app's own sum: words it had kept are cheaper
            total += used["dollars"]
            continue
        price = next(p for name, p in PRICES.items() if used["model"].startswith(name))
        total += (used["input"] * price[0] + used["output"] * price[1]) / 1e6
    return total * len(requests) / max(1, len(known))


def interval(pairs, rounds=ROUNDS):
    """(low, high) of the difference in the share of tests passed, 90% of the times pages are drawn again.
    `pairs`: for each page (passed by this one, passed by the other, tests)."""
    draw, found = random.Random(1), []
    for _ in range(rounds):
        drawn = draw.choices(pairs, k=len(pairs))
        found.append(sum(a - b for a, b, _ in drawn) / sum(n for _, _, n in drawn))
    found.sort()
    return found[rounds // 20], found[-rounds // 20 - 1]


def judge(bench, records):
    """{model: {page: {"first official": tests passed, ..., "tests": n}}} and the failed tests of the finished files."""
    from olmocr.bench import tests
    original, results, failed = tests.normalize_text, collections.defaultdict(dict), []
    for measure in MEASURES:
        tests.normalize_text = original if measure == "official" else lambda text: content(original(text))
        every = tests.load_tests(str(bench / f"{CATEGORIES['tables']}.jsonl"))       # only now: loading tidies what they expect
        for model, pages in records.items():
            for test in (t for t in every if t.pdf in pages and not isinstance(t, tests.BaselineTest)):
                page = pages[test.pdf]
                counts = results[model].setdefault(test.pdf, collections.Counter())
                first = "\n\n".join(t["answers"][0] for t in page["tables"] if t["answers"])
                passed, why = test.run(page["file"])
                counts[f"file {measure}"] += passed
                counts[f"first {measure}"] += test.run(first or "none")[0]
                counts["tests"] += measure == "official"
                if measure == "content" and not passed:
                    states = ",".join(t["state"] for t in page["tables"]) or "no table found"
                    failed.append(f"{model} | {test.pdf} {test.id} [{states}] {why[:200]}")
    tests.normalize_text = original
    return results, failed


def load(bench, runs, count):
    """{model: {page: record}} of the runs that hold every page asked for."""
    wanted = fresh(bench, "tables")[:count]
    found = {}
    for folder in sorted(p for p in runs.iterdir() if p.is_dir()):
        files = {name: folder / f"{Path(name).stem}.json" for name in wanted}
        missing = sum(not f.exists() for f in files.values())
        if missing:
            print(f"left out, {missing} of {count} pages missing: {folder.name}")
        else:
            found[folder.name] = {name: json.loads(f.read_text("utf-8")) for name, f in files.items()}
    codes = {r["code"] for pages in found.values() for r in pages.values()}
    if len(codes) > 1:
        print("WARNING: these runs used different versions of the program:", *sorted(codes))
    return found


def kinds(records):
    """{page: kind of table}, decided by the page's words and by what most models drew."""
    out = {}
    for page in next(iter(records.values())):
        views = [pages[page] for pages in records.values()]
        merged = sum(any("span=" in t["answers"][0] for t in v["tables"] if t["answers"]) for v in views)
        out[page] = "no table found" if not any(v["tables"] for v in views) else "dense" if views[0]["words"] > DENSE \
            else "merged headers" if merged * 2 > len(views) else "simple"
    return out


def score(bench, runs, count, verbose):
    records = load(bench, runs, count)
    results, failed = judge(bench, records)

    def share(model, measure, pages=None):
        chosen = [c for page, c in results[model].items() if pages is None or page in pages]
        return 100 * sum(c[measure] for c in chosen) / max(1, sum(c["tests"] for c in chosen))

    best = max(results, key=lambda m: share(m, "file content"))
    groups = collections.defaultdict(set)
    for page, kind in kinds(records).items():
        groups[kind].add(page)
    tested = sum(c["tests"] for c in results[best].values())
    print(f"{count} pages, {tested} tests; best by content: {best}\n")
    heads = ["Model", "Content, file", "against the best, 90% interval", "Official, file", "Content, raw answer", "Verified",
             "Wrong words per 1000, first answer", "First answer no table",
             "Failed requests", "Seconds per request", "Cents per page", *groups]
    print("| " + " | ".join(heads) + " |")
    print("|" + "---|" * len(heads))
    for model in sorted(results, key=lambda m: -share(m, "file content")):
        pages = records[model]
        low, high = interval([(c["file content"], results[best][page]["file content"], c["tests"])
                              for page, c in results[model].items()])
        states = [t["state"] for r in pages.values() for t in r["tables"]]
        used = [u for r in pages.values() for u in r["requests"]]
        firsts = [f for r in pages.values() for f in r["first"] if f and f["words"]]      # a picture has no words to compare
        cells = [model, f"{share(model, 'file content'):.1f}%",
                 "" if model == best else f"{100 * low:+.1f} to {100 * high:+.1f}",
                 f"{share(model, 'file official'):.1f}%", f"{share(model, 'first content'):.1f}%",
                 f"{states.count('verified')}/{len(states)}",
                 f"{1000 * sum(f['faults'] for f in firsts) / sum(f['words'] for f in firsts):.1f}",
                 sum(f is None for r in pages.values() for f in r["first"]),
                 sum(len(r["failures"]) for r in pages.values()),
                 f"{statistics.median(u['seconds'] for u in used if 'seconds' in u):.0f}", f"{100 * dollars(used) / count:.2f}",
                 *(f"{share(model, 'file content', group):.0f}%" for group in groups.values())]
        print("| " + " | ".join(map(str, cells)) + " |")
    print("\nPages per kind:", {kind: len(pages) for kind, pages in groups.items()})
    if verbose:
        print("\n".join(sorted(failed, key=lambda line: line.split("|")[1])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["run", "score"])
    parser.add_argument("bench", type=Path)
    parser.add_argument("runs", type=Path)
    parser.add_argument("--reader", default="agy")
    parser.add_argument("--model", default="")
    parser.add_argument("--name", default="", help="of this run, when the model alone does not tell it apart")
    parser.add_argument("--pages", type=int, default=FOR_MODELS)
    parser.add_argument("--part", default="0/1", help="this share of the pages, such as 0/4, to run several at once")
    parser.add_argument("--bare", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    options = parser.parse_args()
    if options.action == "run":
        run(options.bench, options.runs, options)
    else:
        score(options.bench, options.runs, options.pages, options.verbose)
