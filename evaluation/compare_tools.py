"""Our output against other converters' on the same olmOCR-bench pages, test by test, with the benchmark's own scorer.

    python evaluation/compare_tools.py BENCH_DIR OURS OTHER... [--split final] [--content]

Each folder holds <category>/<pdf stem>.md. The interval comes from drawing whole pages again, because the tests of one page
stand or fall together. Needs what olmocr_bench.py needs for scoring.
"""
import argparse
import random
from collections import defaultdict
from pathlib import Path

from olmocr_bench import results

RESAMPLED = 10_000


def lead(ours, other, seed=0):
    """By how many points the first is better: (difference, low, high) of a 95% interval. Both are {(page, test): passed}."""
    pages = defaultdict(list)
    for (page, test), passed in ours.items():
        pages[page].append(passed - other[page, test])
    pages, mix = [(sum(d), len(d)) for d in pages.values()], random.Random(seed)
    drawn = sorted(100 * sum(d for d, _ in some) / sum(n for _, n in some)
                   for some in (mix.choices(pages, k=len(pages)) for _ in range(RESAMPLED)))
    return 100 * sum(d for d, _ in pages) / sum(n for _, n in pages), drawn[RESAMPLED // 40], drawn[-RESAMPLED // 40]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bench", type=Path)
    parser.add_argument("outs", type=Path, nargs="+")
    parser.add_argument("--split", choices=["dev", "held-out", "final"], default="final")
    parser.add_argument("--content", action="store_true", help="compare what is said, not how it is written")
    args = parser.parse_args()
    marks = defaultdict(lambda: defaultdict(dict))       # {category: {folder: {(page, test): passed}}}
    for out in args.outs:
        for category, _, test, passed, _ in results(args.bench, out, args.split, args.content):
            marks[category][out.name][test.pdf, test.id] = bool(passed)
    for category, by_tool in marks.items():
        first, *others = by_tool.items()
        print(f"\n{category}: {len({page for page, _ in first[1]})} pages, {len(first[1])} tests")
        for name, passed in by_tool.items():
            print(f"  {name:20} {sum(passed.values()):4} {100 * sum(passed.values()) / len(passed):5.1f}%")
        for name, passed in others:
            alone = [sum(a[k] and not b[k] for k in a) for a, b in ((first[1], passed), (passed, first[1]))]
            print("  {} against {}: {:+.1f} points ({:+.1f} to {:+.1f}); right only here {}, only there {}".format(
                first[0], name, *lead(first[1], passed), *alone))


if __name__ == "__main__":
    main()
