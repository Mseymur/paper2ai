"""Tables that the layout model cut off too early: rows right below or above that belong to no other region are taken in."""
from dataclasses import replace

CELLS = 3                # a row of a table has at least so many parts, set apart by
GAP = 1.0                # more than this share of the text height
NEAR = 1.6               # of the text height: from one row to the next, with a line drawn between them
TEXT = 0.5               # of the table's width: one part wider than this is a line of running text
SAME = 0.3               # of the text height: two parts that begin this close stand in one column


def whole_tables(regions, loose):
    """The regions, with tables grown over the `loose` rows that go on in them."""
    out = list(regions)
    for i, region in enumerate(regions):
        if region.label == "table":
            out = [*out[:i], _grown(region, loose, [*out[:i], *out[i + 1:]]), *out[i + 1:]]
    return out


def _grown(region, loose, others):
    for down in (True, False):
        x0, y0, x1, y1 = region.box
        end = _end(region.box, sorted(loose, key=lambda row: row[0].cy, reverse=not down), down)
        added = (x0, y1, x1, end) if down else (x0, end, x1, y0)
        if end is not None and not any(_meet(added, other.box) for other in others):
            region = replace(region, box=(x0, y0, x1, end) if down else (x0, end, x1, y1))
    return region


def _end(box, rows, down):
    """How far down (or up) the table goes on, or None."""
    x0, y0, x1, y1 = box
    edge, end, starts = y1 if down else y0, None, []
    for row in rows:
        here, size, parts = _box(row), row[0].size, _parts(row)
        if not (row[0].cy > y1 if down else row[0].cy < y0) or here[0] < x0 - size or here[2] > x1 + size:
            continue
        gap = here[1] - edge if down else edge - here[3]
        if gap > NEAR * size or len(parts) == 1 and here[2] - here[0] > TEXT * (x1 - x0):
            break
        edge = here[3] if down else here[1]
        if len(parts) >= CELLS or down and _goes_on(parts, starts, size):
            end = edge                                  # a heading between two groups of rows only counts with rows behind it
        starts = starts + parts if len(parts) >= CELLS else starts
    return end


def _goes_on(parts, starts, size):
    """The second line of cells: every part begins where a part of a full row does, and none in the first column."""
    return bool(starts) and all(x > min(starts) + size and any(abs(x - start) < SAME * size for start in starts) for x in parts)


def _parts(row):
    """Where the parts of a row begin."""
    return [row[0].box[0], *(b.box[0] for a, b in zip(row, row[1:]) if b.box[0] - a.box[2] > GAP * max(a.size, b.size))]


def _box(row):
    boxes = [w.box for w in row]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _meet(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])
