"""Tables as a grid of cells: read from HTML, written as Markdown or HTML."""
import html
import re
from dataclasses import dataclass, replace
from html.parser import HTMLParser

from . import asdrawn

MAX_SPAN = 200
MAX_WIDTH = 400          # columns; a reply with more is a mistake that would fill the memory
KEPT_TAGS = {"sup", "sub"}
LINE = re.compile(r"(√\s*)?<over>(.*?)</over>")          # drawn over letters


class TableError(ValueError):
    """The reply is not a usable table."""


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    rowspan: int
    colspan: int
    text: str             # may hold <sup>, <sub> and <br>; everything else is plain text
    header: bool = False
    strong: bool = False


@dataclass(frozen=True)
class Table:
    cells: tuple
    height: int
    width: int

    def with_cells(self, cells):
        return replace(self, cells=tuple(cells))

    @property
    def header_rows(self):
        """Leading rows made of header cells only."""
        count = 0
        for row in range(self.height):
            own = [c for c in self.cells if c.row == row and c.text]
            if own and not all(c.header for c in own):
                break
            count = row + 1
        return count if count < self.height else min(1, self.height)


class _Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self._cell, self._depth, self._lines = [], None, 0, []

    def handle_starttag(self, tag, attributes):
        if tag == "table":
            self._depth += 1
            if self._depth > 1:
                raise TableError("a table inside a table")
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self._close()
            self.tables[-1].append([])
        elif tag in ("td", "th") and self.tables:
            self._close()
            if not self.tables[-1]:
                self.tables[-1].append([])
            spans = dict(attributes)
            self._cell = [tag == "th", _span(spans.get("rowspan")), _span(spans.get("colspan")), ""]
        elif self._cell and tag == "br":
            self._cell[3] += "\0br\1"
        elif self._cell and tag in KEPT_TAGS:
            self._cell[3] += f"\0{tag}\1"
        elif self._cell and tag == "span":
            self._lines.append("overline" in (dict(attributes).get("style") or ""))
            self._cell[3] += "\0over\1" * self._lines[-1]

    def handle_endtag(self, tag):
        if tag in ("td", "th", "tr", "table"):
            self._close()
            self._depth -= tag == "table"
        elif self._cell and tag in KEPT_TAGS:
            self._cell[3] += f"\0/{tag}\1"
        elif self._cell and tag == "span" and self._lines:
            self._cell[3] += "\0/over\1" * self._lines.pop()

    def handle_data(self, data):
        if self._cell:
            self._cell[3] += data

    def _close(self):
        if self._cell:
            self.tables[-1][-1].append(self._cell)
            self._cell, self._lines = None, []


def _span(value):
    try:
        number = int(value or 1)
    except ValueError as error:
        raise TableError(f"span {value!r} is not a number") from error
    if not 1 <= number <= MAX_SPAN:
        raise TableError(f"span {number} is out of range")
    return number


def _clean(text):
    text = re.sub(r"\s+", " ", text.replace("<", "&lt;").replace(">", "&gt;")).strip()
    text = LINE.sub(lambda m: (m[1] or "") + asdrawn.under_a_line(m[2], bool(m[1])), text.replace("\0", "<").replace("\1", ">"))
    return re.sub(r"^(?:\s*<br>)+|(?:<br>\s*)+$", "", re.sub(r"</?over>", "", text)).strip()


def parse(source):
    """Every table in an HTML reply."""
    reader = _Reader()
    reader.feed(re.sub(r"[\0\1]", "", source))
    reader.close()
    tables = [_place(rows) for rows in reader.tables if any(rows)]
    if not tables:
        raise TableError("no table in the reply")
    return tables


def _place(rows):
    """Give every cell its grid position, the way a browser does."""
    taken, cells = {}, []
    rows = [row for row in rows if row]
    for r, row in enumerate(rows):
        c = 0
        for header, rowspan, colspan, text in row:
            while (r, c) in taken:
                c += 1
            rowspan = min(rowspan, len(rows) - r)
            spots = [(y, x) for y in range(r, r + rowspan) for x in range(c, c + colspan)]
            if any(spot in taken for spot in spots):
                raise TableError(f"cells overlap in row {r + 1}")
            taken.update(dict.fromkeys(spots, True))
            cells.append(Cell(r, c, rowspan, colspan, _clean(text), header))
            c += colspan
            if c > MAX_WIDTH:
                raise TableError(f"row {r + 1} has more than {MAX_WIDTH} columns")
    return Table(tuple(cells), len(rows), 1 + max(x for _, x in taken))


def plain(text):
    """Cell text without marks, as a reader sees it."""
    return html.unescape(re.sub(r"</?(?:sup|sub|b)>", "", text.replace("<br>", " ")))


def render(table):
    """The table in Markdown, which has no merged cells: their text stands in every row and column they cover, so that each row
    can be understood alone. Only a group heading over the full width of the table stands once."""
    rows = [[""] * table.width for _ in range(table.height)]
    for cell in table.cells:
        is_group = cell.colspan == table.width > 1 and cell.row > 0
        for row in range(cell.row, cell.row + cell.rowspan):
            is_strong = is_group or 0 < row < table.header_rows or cell.strong and not cell.header
            text = _written(cell.text, is_strong)
            for col in range(cell.col, cell.col + (1 if is_group else cell.colspan)):
                rows[row][col] = f"**{text}**" if text and is_strong else text
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([body[0], "|" + " --- |" * table.width, *body[1:]])


def _written(text, is_strong):
    """A cell as people search for it: "0.039***", "p < .05". Marked are only a "<" that could begin a tag and stars that would
    vanish or, beside those of bold print, look like more: before a word with others behind, or in a bold cell."""
    text = re.sub(r"&lt;(?![a-z/!?])", "<", text.replace("&gt;", ">"), flags=re.I).replace("|", "\\|")
    return text.replace("*", "\\*") if is_strong or re.search(r"(^|[^\w*])\*+.*[^*]\*|\*\w(.*[^\s*])?\*", text) else text


def flattened(markdown):
    """A page that an AI copied, with its HTML tables written like all others. One that cannot be read stays as it is."""
    def one(match):
        try:
            captions = [" ".join(found.split()) for found in re.findall(r"<caption>(.*?)</caption>", match.group(), re.S | re.I)]
            return "\n\n" + "\n\n".join([*captions, *map(render, parse(match.group()))]) + "\n\n"
        except TableError:
            return match.group()

    flat = re.sub(r"\s*<table\b.*?</table>\s*", one, markdown, flags=re.S | re.I)
    return flat if flat == markdown else re.sub(r"\n{3,}", "\n\n", flat).strip()
