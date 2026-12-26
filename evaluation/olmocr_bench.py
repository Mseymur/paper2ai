"""Score Markdown against Ai2's olmOCR-bench with Ai2's own test code.

    python evaluation/olmocr_bench.py list    BENCH_DIR --split dev                        # the sampled PDFs, one per line
    python evaluation/olmocr_bench.py convert BENCH_DIR OUT_DIR --split dev --reader agy   # goes on where it stopped
    python evaluation/olmocr_bench.py score   BENCH_DIR OUT_DIR --split dev                # OUT_DIR/<category>/<pdf stem>.md

Splits: "dev" and "held-out" have both been looked at. "final" holds pages that were in neither, nor in compare_models.py.

`--content` runs the same tests on what is said instead of how it is written: spaces, punctuation, markup and capitals do not
count, but every letter, digit, minus sign, decimal mark, % and < or > still does. A score that is low only because
"1: 6" is not "1:6" shows up as a gap between the two.

The split and the sample come from a hash of the file name, so nobody chooses which papers count.
Needs `olmocr/bench` (score only) on PYTHONPATH, and rapidfuzz, fuzzysearch, beautifulsoup4, tqdm.
"""
import argparse
import collections
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path

CATEGORIES = {"tables": "table_tests", "multi_column": "multi_column", "headers_footers": "headers_footers"}
SAMPLE = {"tables": 50, "multi_column": 40, "headers_footers": 30}   # PDFs per split


FOR_MODELS = 40          # fresh table pages that compare_models.py uses


def digest(name):
    return int(hashlib.sha256(name.encode()).hexdigest(), 16)


def sample(bench, split):
    """{category: [pdf relative path]} for one split: even hashes are dev, odd ones held out, the unused ones final."""
    if split == "final":
        tables = fresh(bench, "tables")[FOR_MODELS:]
        return {"tables": tables, **{c: fresh(bench, c)[:SAMPLE[c]] for c in ("multi_column", "headers_footers")}}
    chosen = {}
    for category, count in SAMPLE.items():
        pdfs = sorted((bench / "pdfs" / category).glob("*.pdf"), key=lambda p: digest(p.name))
        half = [p for p in pdfs if digest(p.name) // 7 % 2 == (split == "held-out")]
        chosen[category] = [f"{category}/{p.name}" for p in half[:count]]
    return chosen


def fresh(bench, category):
    """Pages of a category that neither known half holds, in the order of their hash."""
    known = {name for split in ("dev", "held-out") for name in sample(bench, split)[category]}
    pages = sorted((bench / "pdfs" / category).glob("*.pdf"), key=lambda p: digest(p.name))
    return [name for p in pages if (name := f"{category}/{p.name}") not in known]


def convert_all(bench, out, split, reader_name, model="", part="0/1"):
    """Convert the sample, with the log of every step beside each file. Figures are left out: these tests ask nothing about
    them."""
    from paper2ai import convert, layout, log, readers
    reader, regions, counts = readers.choose(reader_name, model), layout.Layout(), collections.Counter()
    first, step = map(int, part.split("/"))
    for name in [p for pdfs in sample(bench, split).values() for p in pdfs][first::step]:
        target = out / Path(name).with_suffix(".md")
        if target.exists():
            continue
        history = log.Log()
        result = convert.convert(bench / "pdfs" / name, reader, regions, history=history, figures=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.with_suffix(".jsonl").write_text(history.lines(), "utf-8")
        target.write_text(result.markdown, "utf-8")
        counts.update(result.report["counts"])
    print(dict(counts))


def content(text):
    """Only the letters, digits and the signs that change a number."""
    if not text:
        return text
    plain = unicodedata.normalize("NFKC", html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", "", text))).casefold()
    plain = re.sub(r"[\u2010-\u2015\u2212]", "-", plain)
    kept = re.sub(r"(?<=\d)[.,](?=\d)|(?<![\w)])-\s*(?=[.\d])|[%<>]|[^\W_]|(.)",
                  lambda m: "" if m[1] and not unicodedata.category(m[1]).startswith("M") else m[0].strip(), plain, flags=re.S)
    return kept or text.strip()


def with_heading_rows(markdown):
    """Markdown has one row of headings; we write further ones in bold below it. The benchmark takes those for data, so tables
    that have them are handed over as HTML with the same cells."""
    def one(match):
        rows = [[cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]] for line in match.group().strip().split("\n")]
        del rows[1]
        heads = 1
        while heads < len(rows) and sum(map(bool, rows[heads])) > 1 and all(c[:2] == c[-2:] == "**" for c in rows[heads] if c):
            heads += 1
        if heads == 1:
            return match.group()
        lines = ("".join(f"<{'th' if r < heads or c == 0 else 'td'}>{re.sub(r'^[*][*]|[*][*]$', '', cell)}</"
                         f"{'th' if r < heads or c == 0 else 'td'}>" for c, cell in enumerate(row)) for r, row in enumerate(rows))
        return "<table>" + "".join(f"<tr>{line}</tr>" for line in lines) + "</table>\n"

    return re.sub(r"^\|.*\|\n\|(?: --- \|)+\n(?:\|.*\|(?:\n|$))+", one, markdown, flags=re.M)


def results(bench, out, split, by_content=False):
    """Yields (category, "digital" or "scan", test, passed, why) for each test of the sample."""
    from olmocr.bench import tests
    from olmocr.bench.tests import BaselineTest, load_tests
    original = getattr(tests.normalize_text, "original", tests.normalize_text)       # set anew at each call, never twice
    tests.normalize_text = original
    if by_content:
        tests.normalize_text = lambda text: content(original(text))
        tests.normalize_text.original = original
    layers = json.loads((bench / "text_layer.json").read_text())
    for category, pdfs in sample(bench, split).items():
        if by_content and category == "headers_footers":
            continue                                     # these ask what is absent, so a looser reading would be a stricter test
        wanted = set(pdfs)
        for test in load_tests(str(bench / f"{CATEGORIES[category]}.jsonl")):
            if test.pdf not in wanted or isinstance(test, BaselineTest):
                continue
            path = out / Path(test.pdf).with_suffix(".md")
            read = with_heading_rows if by_content else str
            passed, why = test.run(read(path.read_text("utf-8"))) if path.exists() else (False, "no output")
            yield category, "digital" if layers[test.pdf] else "scan", test, passed, why


def score(bench, out, split, verbose, by_content=False):
    totals = collections.Counter()
    for category, kind, test, passed, why in results(bench, out, split, by_content):
        totals[category, kind, "all"] += 1
        totals[category, kind, "ok"] += passed
        if verbose and not passed:
            print(f"FAIL {kind} {test.pdf} {test.id}: {why[:220]}")
    for (category, kind, what), n in sorted(totals.items()):
        if what == "all":
            ok = totals[category, kind, "ok"]
            print(f"{category:16} {kind:8} {ok:4}/{n:<4} {100 * ok / n:5.1f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["list", "convert", "score"])
    parser.add_argument("bench", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--split", choices=["dev", "held-out", "final"], required=True)
    parser.add_argument("--reader", default="auto")
    parser.add_argument("--model", default="")
    parser.add_argument("--part", default="0/1", help="this share of the pages, such as 0/3, to run several at once")
    parser.add_argument("--content", action="store_true", help="compare what is said, not how it is written (score only)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    if args.action == "list":
        print("\n".join(p for pdfs in sample(args.bench, args.split).values() for p in pdfs))
    elif args.action == "convert":
        convert_all(args.bench, args.out, args.split, args.reader, args.model, args.part)
    else:
        score(args.bench, args.out, args.split, args.verbose, args.content)
