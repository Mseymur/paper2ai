"""Two printed rows that an AI wrote as one, or two columns: every value is there, so only the distances between the words and the
lines drawn between them give it away."""
import re
from collections import Counter
from statistics import median

from . import pdf, tables, text

ROW_GAP = 0.5            # of the text height: wrapped lines of one cell stand closer than this
STRIP = 0.6              # of the type size: a narrower blank strip that parts two columns when many lines leave it free
STRIP_LINES = 5
SPACE = 0.3              # width of a space, in letter sizes
REMARK = "([{±"
LIST_MARK = re.compile(r"[•·◦▪■□●○►✓*–—-]|\(?\w{1,3}[.)]")
MANY_CELLS = 4
MOSTLY = 0.7             # of a column's cells hold the usual number of values
VALUE = re.compile(r"(?<![\w.])[-−–+]?\.?\d[\d.,]*|[✔✓✗✘■●]|(?<!\S)[-−–](?!\S)|\*{1,3}")
ROW_LIKE = 0.9           # of the distance between rows
SAME_LINE = 0.4          # words whose feet differ by less stand on one line
COLUMN_GAP = 1.0         # of the type size: a wider blank strip that runs down several rows parts two columns
RULED = 0.8              # of the borders between rows have a line: then a row without one inside is a single row
NUMBER = re.compile(rf"[-+−–<>=~±*{pdf.UNKNOWN}]{{0,3}}[.\d]")  # not "(0.02)": errors in brackets are printed under their value


def faults(table, words, drawn=None):
    """[(row, col, text, why)]. `words` are the printed words of each cell, {place in table.cells: words}; `drawn` knows the lines
    in the picture of the table."""
    rows = _rows(table, words, drawn)
    known = {row for row, *_ in rows}
    return rows + [f for f in _several_values(table, words) if f[0] not in known] + _columns(table, words, drawn)


def _rows(table, words, drawn):
    found, ends, broken = [], _right_ends(table, words), {}
    rows = [_single(table, words, "row", "rowspan", row) for row in range(table.height)]
    pitch = _pitch([[text.lines(words[i]) for i in cells] for cells in rows])
    for row, cells in enumerate(rows):
        stacks = [text.lines(words[i]) for i in cells]
        if len(stacks) < 2:
            continue
        fault = _fault(table, cells[0], "row")
        if drawn and _line_inside(drawn, stacks) or _has_stacked_numbers(stacks) or _has_blank_band(stacks):
            found.append(fault)
        elif _stand_like_rows(stacks, pitch) or not table.cells[cells[0]].header and (
                _all_break_alike(stacks) or _ends_early_together(stacks, [ends.get(table.cells[i].col, 0) for i in cells])):
            broken[row] = fault
    others = [[w for i in cells for w in words[i]] for row, cells in enumerate(rows) if cells and row not in broken]
    return found + ([] if broken and drawn and _is_ruled(drawn, others) else list(broken.values()))


def _several_values(table, words):
    """Rows where two or more cells hold k times as many values as is usual in their column, on k lines or more, and more cells
    say so than speak against it. (The thought is MinerU's, which counts only cells of one bare number; the rule is our own.)"""
    found = []
    for row in range(table.height):
        cells = _single(table, words, "row", "rowspan", row)
        cells = [i for i in cells if table.cells[i].colspan == 1 and not table.cells[i].header]
        votes = Counter(times for i in cells if (times := _times_the_usual(table, words, i)))
        times, count = max(((k, n) for k, n in votes.items() if k > 1), key=lambda vote: vote[1], default=(0, 0))
        if count > 1 and count > votes[1]:
            found.append(_fault(table, cells[0], "row"))
    return found


def _times_the_usual(table, words, i):
    """How many times the usual number of values this cell holds: 1 speaks against several rows, 0 where nothing is usual."""
    column = [k for k in _single(table, words, "col", "colspan", table.cells[i].col) if k != i and not table.cells[k].header]
    counts = [_values(table.cells[k]) for k in column]
    usual = median(counts) if len(counts) > 1 else 0
    if usual and counts.count(usual) >= MOSTLY * len(counts):
        times = _values(table.cells[i]) / usual
    else:
        seen = Counter(tables.plain(table.cells[k].text) for k in column)
        times = _copies(tables.plain(table.cells[i].text).split(), {value for value, n in seen.items() if n > 1 and value})
    is_several = times >= 2 and times == int(times) and len(text.lines(words[i])) >= times
    return int(times) if is_several else 1 if times else 0


def _values(cell):
    return len(VALUE.findall(tables.plain(cell.text)))


def _copies(words, known):
    """How many values that this column uses more than once stand in a cell one after the other, or 0: "Indoor Indoor"."""
    count = 0
    while words:
        size = next((n for n in range(len(words), 0, -1) if " ".join(words[:n]) in known), 0)
        if not size:
            return 0
        words, count = words[size:], count + 1
    return count


def _single(table, words, side, span, number):
    """The filled cells of one row or column that lie in it alone, in order."""
    cells = [i for i in words if words[i] and getattr(table.cells[i], side) == number and getattr(table.cells[i], span) == 1]
    return sorted(cells, key=lambda i: (table.cells[i].row, table.cells[i].col))


def _fault(table, i, kind):
    cell = table.cells[i]
    return cell.row, cell.col, tables.plain(cell.text), f"is in a {kind} that seems to hold two printed {kind}s"


def _line_inside(drawn, stacks):
    """A line runs through two neighbouring cells, between two lines of text of one of them. A line under words ends with them."""
    for left, right in zip(stacks, stacks[1:]):
        x0, _, x1, _ = _extent([w for line in left + right for w in line])
        if any(drawn.parts_rows(x0, x1, max(w.cy for w in above), min(w.cy for w in below))
               for stack in (left, right) for above, below in zip(stack, stack[1:])):
            return True
    return False


def _is_ruled(drawn, rows):
    """`rows` are the words of each row."""
    borders = [drawn.parts_rows(*_extent(above + below)[::2], max(w.cy for w in above), min(w.cy for w in below))
               for above, below in zip(rows, rows[1:])]
    return sum(borders) >= max(2, RULED * len(borders))


def _extent(words):
    return min(w.box[0] for w in words), min(w.box[1] for w in words), max(w.box[2] for w in words), max(w.box[3] for w in words)


def _right_ends(table, words):
    """How far to the right the words of each column reach."""
    return {col: _extent([w for i in cells for w in words[i]])[2] for col in range(table.width)
            if (cells := _single(table, words, "col", "colspan", col))}


def _pitch(rows):
    """How far the table's rows stand apart, from neighbours of one line each; 0 where too few show it."""
    feet = [stacks[0][0][0].box[3] if stacks and all(len(stack) == 1 for stack in stacks) else None for stacks in rows]
    steps = [below - above for above, below in zip(feet, feet[1:]) if above is not None and below is not None and below > above]
    return median(steps) if len(steps) > 1 else 0


def _stand_like_rows(stacks, pitch):
    """The first cell and another have two lines at the same heights, as far apart as the rows of this table are."""
    first, *others = [[(above[0].box[3], below[0].box[3]) for above, below in zip(stack, stack[1:])] for stack in stacks]
    near, pairs = SAME_LINE * stacks[0][0][0].size, [pair for cell in others for pair in cell]
    return pitch > 0 and any(low - high > ROW_LIKE * pitch and any(abs(high - a) < near and abs(low - b) < near for a, b in pairs)
                             for high, low in first)


def _all_break_alike(stacks):
    """Many cells, and all have as many lines, at the same heights. Text that wraps does so in some cells only."""
    lines = [[line[0].box[3] for line in stack] for stack in stacks]
    near = SAME_LINE * stacks[0][0][0].size
    return len(stacks) >= MANY_CELLS and len(lines[0]) > 1 and all(
        len(cell) == len(lines[0]) and all(abs(a - b) < near for a, b in zip(cell, lines[0])) for cell in lines)


def _ends_early_together(stacks, ends):
    """Cells start a new line at the same height although its first word had room on the line above. Wrapped text never does that,
    so a new row begins there, when the row's label, its first cell, has a new line too. A remark in brackets below a value, such
    as a deviation, is no row."""
    label, *others = [[(below[0].box[3], above[-1].box[2] + SPACE * above[-1].size + below[0].box[2] - below[0].box[0] < end)
                       for above, below in zip(stack, stack[1:]) if below[0].text[0] not in REMARK]
                      for stack, end in zip(stacks, ends)]
    others = [y for cell in others for y, is_early in cell if is_early]
    return any(abs(y - other) < SAME_LINE * stacks[0][0][0].size for y, _ in label for other in others)


def _columns(table, words, drawn):
    """A blank strip or a drawn line runs down between the words of a column."""
    found = []
    for col in range(table.width):
        cells = _single(table, words, "col", "colspan", col)
        stacks = [text.lines(words[i]) for i in cells]
        lines = [line for stack in stacks for line in stack]
        if lines and (_has_wide_gaps(lines, len(cells)) or _has_blank_strip(lines) or drawn and _line_down(drawn, stacks)):
            found.append(_fault(table, cells[0], "column"))
    return found


def _line_down(drawn, stacks):
    """A line runs down through two cells, one above the other, between two words of one of them."""
    for upper, lower in zip(stacks, stacks[1:]):
        _, y0, _, y1 = _extent([w for line in upper + lower for w in line])
        if any(drawn.parts_columns(a.box[2], b.box[0], y0, y1)
               for line in upper + lower for a, b in zip(line, line[1:]) if b.box[0] > a.box[2]):
            return True
    return False


def _has_wide_gaps(lines, cells):
    """Most cells have a wide gap in their lines, all at one place."""
    gaps = [max(((b.box[0] - a.box[2], a.box[2], b.box[0]) for a, b in zip(line, line[1:])), default=(0, 0, 0)) for line in lines]
    wide = [(low, high) for (gap, low, high), line in zip(gaps, lines) if gap > COLUMN_GAP * line[0].size]
    if len(wide) < 3 or len(wide) <= cells / 2:
        return False
    return min(w[1] for w in wide) - max(w[0] for w in wide) > COLUMN_GAP * lines[0][0].size


def _has_blank_strip(lines):
    """No word of any line crosses the strip, and enough lines have words on both sides of it. Spaces between the words of
    wrapped text do not stand below each other for so long."""
    lines = [line[1:] if LIST_MARK.fullmatch(line[0].text) else line for line in lines]
    lines = [line for line in lines if line]
    size, reach = lines[0][0].size if lines else 0, None
    for word in sorted((w for line in lines for w in line), key=lambda w: w.box[0]):
        if reach is not None and word.box[0] - reach > STRIP * size \
                and sum(line[0].box[0] < reach and line[-1].box[2] > word.box[0] for line in lines) >= STRIP_LINES:
            return True
        reach = max(reach or word.box[2], word.box[2])
    return False


def _has_stacked_numbers(stacks):
    """Every cell has several lines, and one or more hold a number of their own on two of them."""
    numbers = [sum(bool(NUMBER.match(line[0].text)) for line in stack) for stack in stacks]
    return all(len(stack) > 1 for stack in stacks) and any(n > 1 for n in numbers) \
        and all(n > 1 for n in numbers if n)


def _has_blank_band(stacks):
    """A blank strip runs through the whole row, wider than between wrapped lines, and the row's first cell and another have text
    on both sides."""
    lines = sorted((min(w.box[1] for w in line), max(w.box[3] for w in line), i, line[0].size)
                   for i, stack in enumerate(stacks) for line in stack)
    bottom = lines[0][1]
    for k in range(1, len(lines)):
        both = {x[2] for x in lines[:k]} & {x[2] for x in lines[k:]}
        if lines[k][0] - bottom > ROW_GAP * lines[k][3] and 0 in both and len(both) > 1:
            return True
        bottom = max(bottom, lines[k][1])
    return False
