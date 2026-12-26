"""Is every line that a person sees on the page in our file? No AI.

    python evaluation/completeness.py FOLDER_OF_PDFS FOLDER_OF_RESULTS [--show N]

A line counts as lost when more than half of its longer words are neither in the file, on that page or the next to it, nor in the
list of what was left out. Words that only the picture of a figure shows are counted apart: the picture is in the file."""
import argparse
import html
import json
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from paper2ai import pdf, text

LONG = 4                 # letters of a word that is looked for
MARK = re.compile(r"<!-- page (\d+)[^>]*-->")


def squeezed(value):
    return "".join(c for c in html.unescape(re.sub(r"</?(?:sup|sub|b|br)>|<!--.*?-->", "", value)).casefold() if c.isalnum())


def pages_of(markdown):
    """The text of each page, squeezed."""
    parts, found = MARK.split(markdown), Counter()
    pages = {}
    for number, value in zip(parts[1::2], parts[2::2], strict=True):
        pages[int(number)] = pages.get(int(number), "") + squeezed(value)
        found[int(number)] += 1
    return pages


def lost_lines(pdf_path, folder):
    """(page, line) of each line that is not in the file, the number of lines looked at, and the pages with figures."""
    markdown = (folder / f"{pdf_path.stem}.md").read_text("utf-8")
    report = json.loads((folder / "files" / pdf_path.stem / "report.json").read_text("utf-8"))
    pages = pages_of(markdown)
    listed = Counter()
    for item in report.get("left out", []):
        listed[item["page"]] = f"{listed[item['page']] or ''}{squeezed(item['text'])}"
    lost, looked = [], 0
    with pdf.Document(pdf_path) as document:
        for number in range(1, len(document) + 1):
            page = document.page(number)
            there = "".join(pages.get(n, "") for n in (number - 1, number, number + 1)) + (listed[number] or "")
            for row in text.lines([w for w in page.words if not w.angle]):
                words = [w for w in (squeezed(w.text) for w in row) if len(w) >= LONG]
                looked += bool(words)
                if words and sum(w not in there for w in words) > len(words) / 2:
                    lost.append((number, " ".join(w.text for w in row), f"page-{number:03}-figure" in markdown))
    return pdf_path.stem, looked, lost


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pdfs", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--show", type=int, default=0, help="lost lines to print of each paper")
    args = parser.parse_args()
    papers = [p for p in sorted(args.pdfs.glob("*.pdf")) if (args.results / f"{p.stem}.md").exists()]
    total, plain, beside = 0, 0, 0
    with ProcessPoolExecutor(3) as pool:
        for name, looked, lost in pool.map(lost_lines, papers, [args.results] * len(papers)):
            total, plain, beside = total + looked, plain + sum(not f for *_, f in lost), beside + sum(f for *_, f in lost)
            for page, line, has_figure in lost[:args.show]:
                print(f"{name[:40]} p{page}{' (page with a figure)' if has_figure else ''}: {line[:120]}")
    print(f"{len(papers)} papers, {total:,} lines: {plain} lost, {beside} not found on pages with a figure")


if __name__ == "__main__":
    main()
