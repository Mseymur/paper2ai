"""The page numbers printed on the pages, which a citation needs: page 5 of a PDF can be page 2121 of a journal."""
import re
from collections import defaultdict
from itertools import pairwise
from statistics import median

from . import text
from .assemble import PAGE_MARK

MARGIN = 0.12            # of the page height, at the top and the bottom: where page numbers stand
WIDE = 0.25              # of the page height: the widest white border
STRIP = 1.3              # of the usual distance between lines: a wider one parts a running head from the text
ENOUGH = 3               # pages that count on from each other; fewer can be chance
APART = 0.9              # of the type size: a page number keeps this distance from other words; the "1" of a footnote does not
BESIDE_TEXT = 4          # of the type size: nearer than this, a number may belong to the words, as that of a footnote does
SAME_PLACE = 1.0         # of the type size: a page number stands at the same height on each page
LARGE = 100              # a number from here on, met anywhere in the margin of the next page, is no chance
LABEL = re.compile(r"((?:[A-Z]{1,3}[-.]?|\d{1,3}[-–]|\d{1,4}:)?)(\d{1,6}|\d{1,3},\d{3})")    # 2121, D412, S1, 3-12, 15:8, 25,181
ROMAN = {tens + ones: 10 * i + k for i, tens in enumerate(("", "x", "xx", "xxx", "xl", "l", "lx", "lxx", "lxxx"))
         for k, ones in enumerate(("", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix")) if tens + ones}
WRITTEN = {value: letters for letters, value in ROMAN.items()}


def printed(pages):
    """{page of the PDF: its number as printed}. A word that stands alone in the margin is a page number when such words count on
    with the pages, at the same height, on more than half of the pages from the first to the last of them. Those with words close
    by must do so on more than half of all pages."""
    pages = {page.number: page for page in pages}
    labels = _changing({number: list(_labels(page)) for number, page in pages.items()})
    runs = _runs(labels)
    runs.sort(key=lambda run: (run[0] == ("", 0) or 2 * len(run[1]) < len(pages), -len(run[1])))   # the PDF's own count last
    found = {}
    for _, on, _ in runs:
        found = {**on, **found}
    for (prefix, ahead), on, height in runs:            # a page between two of them has its number too, unless it shows another
        for number in range(min(on), max(on) + 1):
            label = _label(prefix, number + ahead, on)
            if label and number not in found and not _shows_another(labels, number, height, (prefix, ahead)):
                found[number] = label
        for number in (min(on) - 1, max(on) + 1):        # the first page often shows its number only within "27:2117–2128"
            label = _label(prefix, number + ahead, on)
            if number in pages and number not in found and number + ahead >= LARGE and _shows(pages[number], label):
                found[number] = label
    return dict(sorted(found.items()))


def _changing(labels):
    """Without the labels that stand in the same place on the next page or the one before: the number of a volume, of a line."""
    def stays(label, number):
        return any(label[:3] == other[:3] and abs(label[3] - other[3]) <= SAME_PLACE * label[4]
                   for n in (number - 1, number + 1) for other in labels.get(n, ()))

    return {number: [label for label in found if not stays(label, number)] for number, found in labels.items()}


def _runs(labels):
    """[((prefix, how far the number is ahead of the PDF's page), {page: label}, height)] of all labels that count on."""
    counting = defaultdict(list)
    for number, found in labels.items():
        for prefix, value, label, height, size, is_alone in found:
            counting[prefix, value - number].append((height, number, label, size, is_alone))
    runs = []
    for key, seen in counting.items():
        place = []
        for one in [*sorted(seen), None]:
            if place and (one is None or one[0] - place[-1][0] > SAME_PLACE * one[3]):
                on = {number: label for _, number, label, *_ in place}
                alone = {number for _, number, _, _, is_alone in place if is_alone}
                among = max(on) - min(on) + 1 if 2 * len(alone) > len(on) else len(labels)
                if len(on) >= ENOUGH and 2 * len(on) > among:
                    runs.append((key, on, place[0][0]))
                place = []
            place.append(one)
    return runs


def _shows_another(labels, number, height, run):
    """Another label in the same place, or one that counts on to the next page or from the one before. The expected one may stand
    elsewhere, as on a page printed sideways."""
    if any((prefix, value - number) == run for prefix, value, *_ in labels.get(number, ())):
        return False
    beside = {(prefix, value - n) for n in (number - 1, number + 1) for prefix, value, *_ in labels.get(n, ())}
    return any(abs(at - height) <= SAME_PLACE * size or (prefix, value - number) in beside
               for prefix, value, _, at, size, _ in labels.get(number, ()))


def _in_margin(page):
    """The words near the edges. On a page with wide white borders also its first and last line, if a blank strip parts them from
    the text: else they could be a heading, a row of a table or a footnote."""
    near = [w for w in page.words if not MARGIN * page.height < w.cy < (1 - MARGIN) * page.height]
    rows = text.lines(page.words)
    heights = [median(w.cy for w in row) for row in rows]
    steps = [b - a for a, b in pairwise(heights) if b > a]
    if len(steps) < 2:
        return near
    for row, height, step in ((rows[0], heights[0], steps[0]), (rows[-1], page.height - heights[-1], steps[-1])):
        if MARGIN * page.height <= height < WIDE * page.height and step > STRIP * median(steps):
            near = [*near, *(w for w in row if w not in near)]
    return near


def _labels(page):
    """(prefix, value, as printed, height, size, no words close by) of each word in the margins that could be a page number."""
    for line in text.lines(_in_margin(page)):
        row = sorted((w for w in line if re.search(r"\w", w.text)), key=lambda w: w.box[0])
        for i, word in enumerate(row):
            before, after = row[i - 1] if i else None, row[i + 1] if i + 1 < len(row) else None
            is_page = before and before.text.casefold() in ("page", "p.") or after and after.text.casefold() == "of"
            gap = min((b.box[0] - a.box[2] for a, b in ((before, word), (word, after)) if a and b), default=page.width)
            is_alone = is_page or gap > BESIDE_TEXT * word.size
            shown = word.text.strip("()-–—.|")             # "[12]" is a source
            if gap < APART * word.size and not is_page or not shown:
                continue
            if match := LABEL.fullmatch(shown):
                yield match[1], int(match[2].replace(",", "")), shown, word.cy, word.size, is_alone
            elif shown in ROMAN:
                yield "roman", ROMAN[shown], shown, word.cy, word.size, is_alone


def _label(prefix, value, on):
    if value < 1:
        return ""
    if prefix == "roman":
        return WRITTEN.get(value, "")
    return prefix + (f"{value:,}" if any("," in label for label in on.values()) else str(value))


def _shows(page, label):
    return any(re.search(rf"(?<![\w.,]){re.escape(label)}(?![\w,]|\.\d)", word.text) for word in _in_margin(page))


def shown(markdown, numbers):
    """The document with the printed number in each page mark, where it is not that of the PDF."""
    def mark(match):
        number = numbers.get(int(match[1]), match[1])
        return match[0] if number == match[1] else PAGE_MARK.format(f"{match[1]}, printed {number}")

    return re.sub(PAGE_MARK.format(r"(\d{1,6})"), mark, markdown)


def summary(numbers):
    """What the head of the file says about them; "" when the PDF counts as the paper does."""
    if not numbers:
        return "none found; the page marks count the pages of the PDF"
    runs = []
    for (before, last), (page, number) in pairwise([(0, ""), *numbers.items()]):
        if runs and before == page - 1 and _follows(last, number):
            runs[-1].append((page, number))
        else:
            runs.append([(page, number)])
    if all(number == str(page) for page, number in numbers.items()):
        return ""
    said = ", ".join(f"{run[0][1]} to {run[-1][1]} are pages {run[0][0]} to {run[-1][0]}" for run in runs)
    return f"{said} of the PDF; cite the printed number"


def _follows(last, number):
    if last in ROMAN and number in ROMAN:
        return ROMAN[number] == ROMAN[last] + 1
    one, two = LABEL.fullmatch(last), LABEL.fullmatch(number)
    return bool(one and two and one[1] == two[1] and int(two[2].replace(",", "")) == int(one[2].replace(",", "")) + 1)
