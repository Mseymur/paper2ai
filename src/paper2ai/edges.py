"""Figures that the layout model cut too tight: a legend, colour bar or title at the edge is taken in, up to the white around."""
import numpy as np

INK = 40                 # of 255: this much darker or lighter than the paper is drawn
GAP = 0.02               # of the page height: white between a plot and its legend; more white ends the figure
FURTHEST = 0.12          # of the page height: a side moves no further than this
LEAST = 3                # points: less is not worth another picture
DRAWN_THROUGH = 0.95     # of a line: a frame has no gaps
SPECKS = 3               # pixels: fewer in a strip are dust


def ink(picture):
    """Where the page picture differs from the paper."""
    pixels = np.asarray(picture.convert("L"), dtype=np.int16)
    return np.abs(pixels - np.median(pixels)) > INK


def grown(box, drawn, others, height):
    """`box` with everything drawn right beside it that stands in none of the `others`: a side stops there. `drawn` is `ink`
    of the whole page."""
    scale = drawn.shape[0] / height
    free = drawn.copy()
    for x0, y0, x1, y1 in others:
        free[_down(y0, scale):_up(y1, scale), _down(x0, scale):_up(x1, scale)] = False
    start = [_down(box[0], scale), _down(box[1], scale), _up(box[2], scale), _up(box[3], scale)]
    walls = [[_down(b[0], scale), _down(b[1], scale), _up(b[2], scale), _up(b[3], scale)] for b in others]
    gap, furthest = max(2, round(GAP * drawn.shape[0])), round(FURTHEST * drawn.shape[0])
    now, before = start, None
    while now != before:
        before = now
        for side in range(4):
            moved = _moved(now, side, free, gap)
            if abs(moved[side] - start[side]) <= furthest and not any(_meet(moved, w) and not _meet(now, w) for w in walls):
                now = moved
    out = tuple(side / scale for side in now)
    return tuple(new if abs(new - old) >= LEAST else old for new, old in zip(out, box))


def _moved(box, side, free, gap):
    """The box with one side at the last ink in the strip beside it."""
    x0, y0, x1, y1 = box
    strip = [(y0, y1, max(0, x0 - gap), x0), (max(0, y0 - gap), y0, x0, x1), (y0, y1, x1, x1 + gap), (y1, y1 + gap, x0, x1)][side]
    part = free[strip[0]:strip[1], strip[2]:strip[3]]
    if part.sum() < SPECKS:
        return box
    found = np.flatnonzero(part.any(axis=1 if side % 2 else 0))
    frame = _frame(box, side, free, gap, strip)
    if frame is not None:
        found = found[found > frame] if side < 2 else found[found < frame]
    if not len(found):
        return box
    edge = (strip[0] if side % 2 else strip[2]) + int(found[0] if side < 2 else found[-1] + 1)
    return [*box[:side], edge, *box[side + 1:]]


def _frame(box, side, free, gap, strip):
    """Which line of the strip is a frame around the figure, or a rule beside it: drawn through, and past both ends."""
    first, last = (box[0], box[2]) if side % 2 else (box[1], box[3])
    wide = slice(max(0, first - gap), last + gap)
    part = free[strip[0]:strip[1], wide] if side % 2 else free[wide, strip[2]:strip[3]].T
    lines = np.flatnonzero(part.mean(axis=1) > DRAWN_THROUGH) if part.size else []
    return None if not len(lines) else int(lines[-1] if side < 2 else lines[0])


def _meet(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _down(value, scale):
    return max(0, int(value * scale))


def _up(value, scale):
    return int(np.ceil(value * scale))
