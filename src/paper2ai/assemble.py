"""From read regions to one Markdown document: headings, paragraphs that run over columns and pages, lists."""
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import pairwise

from . import text

FLOWING = {"text", "abstract"}
NUMBERED = re.compile(r"^(?:(\d{1,2}(?:\.\d{1,2})*)\.?|((?:[A-Z]|[IVX]{1,5})(?:\.\d{1,2})+)\.?|([A-Z]|[IVX]{1,5})\.)\s+\S")
PAGE_MARK = "<!-- page {} -->"
TITLE = 90                # letters of a title in the list of contents
ITEM = re.compile(r"^(\(?)(\d{1,2}|[a-z])([.)])$")
BULLET = re.compile(r"^[•●▪■◦○‣⁃∙·\uf0b7\uf0a7\uf0d8]\s*")


@dataclass(frozen=True)
class Block:
    kind: str             # a layout label, or "table", "figure", "formula", "page"
    page: int
    text: str
    size: float = 0.0     # of the letters; tells heading levels apart
    title: str = ""       # the caption of a table or figure, for the list of contents
    place: float = 0.5    # how far down the page its middle stands, 0 to 1
    sides: tuple = ()     # of a table: where it begins and ends, as parts of the page width
    has_names: bool = False   # of a table: its first row names the columns


def heading_levels(blocks):
    """Heading level of each block index: by its number when it has one ("3.2" is one below "3"), else by its size
    compared with the numbered headings, else by size alone."""
    titles = [(i, b) for i, b in enumerate(blocks) if b.kind == "paragraph_title"]
    depth, sizes = {}, {}
    for i, block in titles:
        if match := NUMBERED.match(block.text):
            depth[i] = min(4, 2 + next(filter(None, match.groups())).count("."))
            sizes.setdefault(depth[i], []).append(round(block.size, 1))
    typical = {level: Counter(s).most_common(1)[0][0] for level, s in sizes.items()}
    ranked = sorted({round(b.size) for i, b in titles if i not in depth}, reverse=True)
    for i, block in titles:
        if i in depth:
            continue
        near = min(typical, key=lambda k: (abs(typical[k] - block.size), k), default=None)
        depth[i] = near if near else min(4, 2 + ranked.index(round(block.size)))
    return depth


def join_paragraphs(blocks, vocabulary):
    """Put together paragraphs that a column, a page or a figure cut in two."""
    out, last = [], None
    turned = 0                                          # last page break since the open paragraph began
    for block in blocks:
        if block.kind == "page":
            turned = block.page
        elif block.kind in FLOWING:
            is_rest = last is not None and text.is_unfinished(out[last].text) and out[last].kind == block.kind \
                and (text.continues(block.text) or out[last].text[-1] in text.HYPHENS or text.closes(out[last].text, block.text))
            if is_rest:
                whole = replace(out[last], text=_joined(out[last].text, block.text, turned, vocabulary))
                # Notes and figures of the page it began on go before it, so that the page marks turn back less.
                early = [b for b in out[last + 1:] if turned and b.page == whole.page and b.kind != "page"]
                out[last:] = [*early, whole, *(b for b in out[last + 1:] if b not in early)]
                last, turned = last + len(early), 0
                continue
            last, turned = len(out), 0
        elif block.kind in ("paragraph_title", "doc_title", "reference_content", "formula"):
            last = None
        out.append(block)
    return out


def _joined(first, second, page, vocabulary):
    if not page:
        return text.join(first, second, vocabulary)
    mark = PAGE_MARK.format(page)
    if first[-1] not in text.HYPHENS:
        return f"{first} {mark} {second}"
    head, _, rest = second.partition(" ")               # a word split over two pages stays whole
    return f"{text.join(first, head, vocabulary)} {mark} {rest}".rstrip()


def markdown(blocks, vocabulary):
    return "\n\n".join(value for value, _ in _parts(blocks, vocabulary)) + "\n"


def contents(blocks, vocabulary, before=0):
    """Line, page and title of every heading, table and figure of `markdown`, whose first line has `before` lines above it."""
    found, line = [], before + 1
    for value, (page, title) in _parts(blocks, vocabulary):
        title = " ".join(re.sub(r"</?su[bp]>|<!-- page \d+ -->", "", title).split())
        if title := "".join(filter(str.isprintable, title)):        # a control character would spoil the head of the file
            found.append(f"{line} p{page} {title if len(title) <= TITLE else title[:TITLE].rsplit(' ', 1)[0] + ' …'}")
        line += value.count("\n") + 2
    return found


def _parts(blocks, vocabulary):
    """(text, (page, title)) of everything in the document, in order. The title is empty where a list of contents needs none."""
    blocks = join_paragraphs([b for b in blocks if b.text or b.kind == "page"], vocabulary)
    levels = heading_levels(blocks)
    has_title, shown = False, 0                         # the page the last mark names
    out = []
    for i, block in enumerate(blocks):
        value, title = block.text, block.title
        if block.page != shown:                         # also after a paragraph that ran on past a figure
            out.append((PAGE_MARK.format(block.page), (block.page, "")))
            shown = block.page
        if block.kind == "page":
            continue
        if block.kind == "doc_title":
            value = f"{'##' if has_title else '#'} {value}"
            has_title, title = True, block.text
        elif i in levels:
            title = value.removeprefix("- ")
            value = f"{'#' * levels[i]} {title}"
        elif block.kind in ("algorithm", "content"):
            value = text.fenced(value)
        elif block.kind == "reference_content":
            value = f"- {value}"
        elif block.kind == "footnote":
            value = f"[Footnote] {value}"
        elif block.kind in FLOWING:
            value = "\n".join(text.sentences(BULLET.sub("- ", line)) for line in value.split("\n"))
        out.append((value, (block.page, title)))
        shown = int(([str(shown)] + re.findall(PAGE_MARK.format(r"(\d{1,6})"), block.text))[-1])
    return out


def _numbered(rows):
    """Lines that begin the items of a numbered list: "1." and further down "2.", or "(a)" and "(b)"."""
    styles = defaultdict(list)                          # a list "(a)" may stand inside a list "1."
    for i, row in enumerate(rows):
        if mark := ITEM.match(row[0].text):
            styles[mark[1], mark[3], mark[2].isdigit()].append((i, _count(mark[2])))
    return {i for marks in styles.values() for (one, a), (two, b) in pairwise(marks) for i in (one, two) if b == a + 1}


def _count(value):
    return int(value) if value.isdigit() else ord(value)


def region_text(label, words, vocabulary):
    """The text of one region, with list items on lines of their own."""
    if label in ("algorithm", "content"):
        return text.verbatim(words)
    items, current = [], []
    rows = text.lines(words)
    numbered = _numbered(rows) if label != "reference_content" else set()
    for i, row in enumerate(rows):
        if (BULLET.match(row[0].text) or i in numbered) and current:
            items.append(current)
            current = []
        current = [*current, *row]
    items.append(current)
    return text.defused("\n".join(text.paragraph(item, vocabulary) for item in items if item))
