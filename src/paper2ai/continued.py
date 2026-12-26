"""Tables that go on over the page. Journals often print the heading once, so the next page names no columns. The pieces stay
apart, because a page is what one cites, and nothing in them is changed: a line above the second piece names the columns."""
import re
from dataclasses import replace

SAME_SIDES = 0.03        # of the page width
LONG_NAME = 80           # characters: a longer cell is data, not the name of a column
BETWEEN = {"page", "footnote"}
NO_CAPTION = "Table without a caption"
CONTINUED = re.compile(r"\bcont(?:inued|inuation|['’]?d\b|\.)", re.I)
RULE = re.compile(r"\|(?: --- \|)+$")
CELLS = re.compile(r"(?<!\\)\|")


def name_columns(blocks):
    """The blocks, with the columns of the table named above each piece of it that does not name them itself."""
    out, first, heading = [], None, ""                   # the last table with nothing below it, and the heading it goes by
    for block in blocks:
        if block.kind == "table":
            own = _heading(block.text) if block.has_names else ""
            if first and _are_names(heading) and _goes_on(first, block) and not own:
                block, own = replace(block, text=_with_note(block.text, first.page, heading)), heading
            first, heading = block, own
        elif block.kind not in BETWEEN:
            first = None
        out.append(block)
    return out


def _goes_on(first, block):
    if block.page != first.page + 1 or _width(first.text) != _width(block.text):
        return False
    if CONTINUED.search(block.title):
        return True
    return block.title == NO_CAPTION and bool(first.sides and block.sides) \
        and all(abs(a - b) < SAME_SIDES for a, b in zip(first.sides, block.sides, strict=True))


def _grid(value):
    """The rows of a block's first table in Markdown."""
    rows = []
    for line in value.split("\n"):
        if line.startswith("|"):
            rows.append(line)
        elif rows:
            break
    return rows


def _width(value):
    return len(CELLS.findall(_grid(value)[0])) if _grid(value) else 0


def _heading(value):
    """What stands above each column; headings in several rows are put together."""
    rows = _grid(value)
    if len(rows) < 2 or not RULE.match(rows[1]):
        return ""
    lines = [_cells(rows[0])]
    for row in rows[2:]:
        cells = _cells(row)
        if len([c for c in cells if c]) < 2 or not all(c.startswith("**") and c.endswith("**") for c in cells if c):
            break
        lines.append([c.strip("*") for c in cells])
    return " | ".join(" / ".join(dict.fromkeys(filter(None, column))) or "(empty)" for column in zip(*lines, strict=True))


def _are_names(heading):
    """Whether a first row names the columns. A table can begin with data, or with the end of a row from the page before."""
    names = heading.split(" | ")
    return sum(name == "(empty)" for name in names) <= len(names) / 2 and max(map(len, names)) <= LONG_NAME and heading != ""


def _cells(row):
    return [cell.strip() for cell in CELLS.split(row)[1:-1]]


def _with_note(value, page, heading):
    lines = value.split("\n")
    at = next(i for i, line in enumerate(lines) if line.startswith("|"))
    note = f"> This table goes on from page {page}, where its columns are: {heading}. The first row below may already be data."
    return "\n".join([*lines[:at], note, "", *lines[at:]])
