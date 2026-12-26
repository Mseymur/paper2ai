"""Watermarks: "DRAFT" or "Peer Review Version" in huge letters across the page. A PDF stores them among the words of the text
they lie on, so that they would end up inside sentences and tables."""
from collections import defaultdict
from dataclasses import replace
from itertools import accumulate
from statistics import median

HUGE = 2.5               # times the usual letter of the page; a normal letter lying at a slant fills a box 1.4 times as high
COVERED = 3              # so many letters under one word show that it lies on the text
WORD = 3                 # letters of a level watermark at least: a single huge sign is the sum of a formula
THROUGH = 0.4            # of its height: a watermark has text under it from top to bottom, a drop capital only at an edge


def without_watermark(found, slanted):
    """`found` with the letters of watermarks hidden: far larger than the text, and at a slant or on top of it. `slanted` holds
    the positions of the letters that run neither along nor up the page."""
    seen = {i: c for i, c in enumerate(found) if c and not c.hidden}
    if not seen:
        return found
    usual = median(_height(c) for c in seen.values())
    huge = defaultdict(list)                              # by what the letters of one word share
    word = list(accumulate(c is None for c in found))
    for i, c in seen.items():
        if _height(c) > HUGE * usual:
            huge[c.font, c.angle, i in slanted, i in slanted or word[i]].append(i)
    small = [c for c in seen.values() if _height(c) <= HUGE * usual] if huge else []
    marks = {i for (*_, is_slanted, _), word in huge.items()
             if is_slanted or len(word) >= WORD and _lies_on(small, [found[i] for i in word]) for i in word}
    return [replace(c, hidden="watermark") if i in marks else c for i, c in enumerate(found)]


def _height(char):
    x0, y0, x1, y1 = char.box
    return x1 - x0 if char.angle in (90, 270) else y1 - y0


def _lies_on(small, huge):
    under = [at for c in small if any(x0 < (c.box[0] + c.box[2]) / 2 < x1 and y0 < (at := (c.box[1] + c.box[3]) / 2) < y1
                                      for x0, y0, x1, y1 in (h.box for h in huge))]
    return len(under) >= COVERED and max(under) - min(under) > THROUGH * max(h.box[3] - h.box[1] for h in huge)
