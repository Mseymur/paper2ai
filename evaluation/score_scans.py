"""How many words and numbers of scanned pages are wrong, and does the AI mark them itself?

    python evaluation/score_scans.py SCANS READ [-v]      SCANS from make_scans.py; READ holds the app's files of them

A page counts as warned when the AI marked anything on it. -v prints every wrong number."""
import sys
from collections import Counter
from pathlib import Path

from scan_errors import LOST, NUMBER, differences, pages, unsure, words


def wrong_places(read, true):
    """Places in `read` of the words that the true text does not have there."""
    out = set()
    for place, got, _ in differences(read, true):
        left = Counter(got)
        for i in range(place, len(read)):
            if not left.total():
                break
            if left[read[i]] > 0:
                left[read[i]] -= 1
                out.add(i)
    return {i for i in out if read[i] != LOST}


def page_score(read, true):
    (read, marked), true = unsure(read), words(true)
    wrong = wrong_places(read, true)
    found = Counter(words=len(true), missing=len(wrong_places(true, read)))
    numbers = {i for i, word in enumerate(read) if NUMBER.search(word)}
    others = {i for i, word in enumerate(read) if word != LOST} - numbers
    for name, places in (("numbers", numbers), ("names and words", others)):
        bad = wrong & places
        found += Counter({name: len(places), f"{name}: wrong": len(bad), f"{name}: wrong and marked": len(bad & marked),
                          f"{name}: right but marked": len(marked & places - wrong),
                          f"{name}: wrong, page without any mark": 0 if marked or LOST in read else len(bad)})
    return found + Counter({"pages warned": bool(marked or LOST in read)}), [(read[i], i in marked) for i in sorted(wrong)]


def main(scans, read, *options):
    for file in sorted(Path(scans).glob("*.true.md")):
        level, total = file.name.split(".")[0], Counter()
        true, got = pages(file.read_text("utf-8")), pages((Path(read) / f"{level}.md").read_text("utf-8"))
        for number in true:
            found, wrong = page_score(got[number], true[number])
            total += found
            if "-v" in options and wrong:
                print(level, number, " ".join(w + "[?]" * is_marked for w, is_marked in wrong if NUMBER.search(w)))
        print(f"{level}, {len(true)} pages:", ", ".join(f"{name} {value}" for name, value in total.items()))


if __name__ == "__main__":
    main(*sys.argv[1:])
