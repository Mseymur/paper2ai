"""Is every line that another program finds in the PDF also in our file? No AI, and nothing of our own PDF reading.

    python evaluation/poppler_lines.py FOLDER_OF_PDFS FOLDER_OF_RESULTS          # needs `pdftotext` of Poppler
    python evaluation/poppler_lines.py FOLDER_OF_PDFS FOLDER_OF_RESULTS --test   # deletes sentences: are they missed?

`completeness.py` reads the PDF with our own reader and so cannot miss what that reader misses. Here a line counts as not
found when three pairs of neighbouring words in a row stand neither in the file, on that page or the one before or
after, nor in the list of what was left out. Look at the lines: formulas (LaTeX in our file), tables that Poppler reads across
their columns, and text that nobody can see on the page come up too."""
import html
import json
import random
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import pairwise
from pathlib import Path

IN_A_ROW = 3             # pairs of words
ENOUGH = 5               # words of a line of text; shorter ones are labels and numbers
WORDY = 0.6              # of them are plain words: the rest are formulas and rows of numbers
DELETED = 5              # sentences of each paper, for the test
COLUMN_GAP = re.compile(r"\s{3,}")
MARKUP = re.compile(r"</?(?:sup|sub|b|br|i)>|<!--.*?-->|\*\*")
MARK = re.compile(r"<!-- page (\d+)[^>]*-->")
PLAIN = re.compile(r"[(“\"'‘]?[^\W\d_]{2,}[.,;:)”\"'’?!-]*")


def squeezed(value):
    plain = unicodedata.normalize("NFKD", html.unescape(MARKUP.sub("", value))).casefold()
    return "".join(c for c in plain if c.isalnum())


def pages_of(markdown):
    parts, pages = MARK.split(markdown), {}
    for number, value in zip(parts[1::2], parts[2::2], strict=True):
        pages[int(number)] = pages.get(int(number), "") + squeezed(value)
    return pages


def printed_lines(path):
    """(page, line) of each line of text, as Poppler reads the file."""
    done = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, errors="replace", check=True)
    parts = ((number, part.strip()) for number, page in enumerate(done.stdout.split("\f"), 1)
             for row in page.split("\n") for part in COLUMN_GAP.split(row))
    return [(number, line) for number, line in parts if len(words := line.split()) >= ENOUGH
            and sum(bool(PLAIN.fullmatch(w)) for w in words) >= WORDY * len(words)]


def not_found(lines, markdown, left_out):
    pages = pages_of(markdown)
    around = {n: "".join(pages.get(n + step, "") for step in (-1, 0, 1)) + left_out.get(n, "") for n, _ in lines}
    pairs = {line: ["".join(pair) for pair in pairwise(filter(None, map(squeezed, line.split())))] for _, line in lines}
    def is_lost(page, line):
        gone = [pair not in around[page] for pair in pairs[line]]
        return any(all(gone[i:i + IN_A_ROW]) for i in range(len(gone) - IN_A_ROW + 1))

    return [(n, line) for n, line in lines if is_lost(n, line)]


def look(results, is_test, path):
    """(name, lines looked at, lines not found, sentences deleted, deletions noticed)"""
    markdown = (results / f"{path.stem}.md").read_text("utf-8")
    report = json.loads((results / "files" / path.stem / "report.json").read_text("utf-8"))
    left_out = {}
    for item in report.get("left out", []):
        left_out[item["page"]] = left_out.get(item["page"], "") + squeezed(item["text"])
    lines = printed_lines(path)
    lost, noticed = not_found(lines, markdown, left_out), 0
    body = markdown.split("\n---\n", 1)[-1]
    sentences = [s for s in body.split("\n") if len(s.split()) >= 2 * ENOUGH and s[0].isalpha() and "<!--" not in s]
    chosen = random.Random(path.stem).sample(sentences, min(DELETED, len(sentences))) if is_test else []
    for sentence in chosen:
        noticed += len(not_found(lines, markdown.replace(sentence, "", 1), left_out)) > len(lost)
    return path.stem, len(lines), lost, len(chosen), noticed


def main():
    pdfs, results = map(Path, sys.argv[1:3])
    papers = [p for p in sorted(pdfs.glob("*.pdf")) if (results / f"{p.stem}.md").exists()]
    with ProcessPoolExecutor(3) as pool:
        found = list(pool.map(partial(look, results, "--test" in sys.argv), papers))
    for name, _, lost, *_ in found:
        for page, line in lost:
            print(f"{name[:40]} p{page}: {line[:150]}")
    looked, deleted, noticed = (sum(f[i] for f in found) for i in (1, 3, 4))
    print(f"{len(papers)} papers, {looked:,} lines, {sum(len(f[2]) for f in found)} not found")
    if deleted:
        print(f"{deleted} sentences deleted one at a time, {noticed} noticed ({noticed / deleted:.1%})")


if __name__ == "__main__":
    main()
