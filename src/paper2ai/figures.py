"""Which pictures and captions belong together, and how a figure's readout is written."""
import math
import re
from dataclasses import dataclass, replace
from itertools import pairwise

from .check import DASHES, normal
from .layout import VISUAL, area, overlap
from .text import LONE_LABEL, defused, lines

CAPTION_REACH = 0.15     # of the page height: a caption further away belongs to something else
WRONG_KIND = 0.06        # a caption that begins with "Table" seldom belongs to a figure
WRONG_COLUMN = 0.2       # nor does one beside it that has its own picture
WRONG_SIDE = 0.03        # captions usually stand above tables and below figures
TOUCH = 0.03             # of the page height: panels, legends and titles this close to a figure are part of it
NEXT = 0.06              # of the page height: a caption this close stands at a picture
AT_CAPTION = 0.015       # of the page height: nothing stands between the caption and what it names
COLUMN_GAP = 2           # letter sizes between two headings
LEVEL = 4                # points: two halves of a caption start on the same line
LEGEND = 80              # characters: a longer line is running text, not a legend
LEGEND_HEIGHT = 0.05     # of the page height: a drawn line of text, not a paragraph
LINES = {"text", "vision_footnote", "number", "footnote"}
LOGO = 0.01              # of the page area: smaller pictures without a caption are logos and icons
MORE = r"(?:(?:suppl|extended|online|append)[^\W\d]*\.?\s+(?:data\s+)?)?"           # "Extended Data Table 1"
FIGURES = "fig|abb|chart|scheme|рис|图"
NAMED = re.compile(rf"{MORE}(?:tab|{FIGURES}|algorithm|listing)[^\W\d]*\.?\s*(?:[A-Z]?\.?\d|S?[IVX]+\b)",
                   re.I)                                                               # "Fig. 3", "TABLE IV", "TABLE SII"
TITLE = re.compile(r"(?:tab|fig|abb)[^\W\d]*\.?\s*[A-Z]?\.?\d+[.:|]\s", re.I)          # "Table 2. ", not "Table 2 shows"
TABLE_WORD = re.compile(rf"{MORE}tab", re.I)
FIGURE_WORD = re.compile(rf"{MORE}(?:{FIGURES})", re.I)
OWN_CAPTION = re.compile(rf"{MORE}tab[^\W\d]*\.?\s*(?:[A-Z]?\.?\d+|S?[IVX]+)\s*(?:[.:|]|$)", re.I)      # not "Table 2 gives"
OWN_FIGURE = re.compile(rf"{MORE}(?:{FIGURES})[^\W\d]*\.?\s*(?:[A-Z]?\.?\d+|S?[IVX]+)\s*(?:[.:|]|$)", re.I)
NUMBERS = re.compile(r"[-−–]?\d[\d.,]*")
NEGATIVE = re.compile(r"-\s*(\d[\d.,]*)")
RANGE = re.compile(r"\d\s*-\s*\d")


@dataclass(frozen=True)
class Visual:
    kind: str             # "table" or "figure"
    box: tuple
    caption: object       # the caption's region or None
    members: tuple        # the regions it is made of, panel captions included
    stray: tuple = ()     # words of legends and titles that the layout gave to no region


def group(regions, texts, width, height):
    """Tables and figures of a page, each with its caption. Panels that share a caption become one figure."""
    titles = [r for r in regions if r.label == "figure_title" or (r.label not in VISUAL and TITLE.match(texts[r.order]))]
    captions = [c for c in titles if texts[c.order]] or titles                          # a scan has no texts at all
    mains = [c for c in captions if NAMED.match(texts[c.order])] or captions
    regions = _with_drawn_legends(regions, texts, mains, height)
    panels = [c for c in titles if c not in mains]
    sides = {kind: _side(kind, regions, mains, height) for kind in ("table", "figure")}
    owned = {}
    for region in (r for r in regions if r.label in VISUAL):
        kind = _kind(region)
        side, taken = sides[kind]
        def reach(caption, region=region, kind=kind, side=side):
            says = _kind_of(texts[caption.order])
            return _distance(region, caption, height) + (WRONG_KIND if says and says != kind else 0) \
                + (WRONG_SIDE if _is_above(caption, region) != side else 0) \
                + (WRONG_COLUMN if _is_next_column(caption, region, mains, regions, height) else 0)

        near = min((c for c in mains if not (c.order in taken and _is_above(c, region) != side)), key=reach, default=None)
        if near is not None and reach(near) > CAPTION_REACH:
            near = None
        owned.setdefault((kind, near.order if near else -1 - region.order), (near, []))[1].append(region)
    owned = _with_one_owner(owned, texts)
    owned = {key: (caption, members if key[0] == "table" else _with_panel_captions(caption, members, panels, height))
             for key, (caption, members) in owned.items()}
    visuals = []
    for (kind, _), (caption, members) in _with_loose_panels(owned, height).items():
        if kind == "table":
            visuals += [Visual(kind, r.box, caption if i == 0 else None, (r,)) for i, r in enumerate(members)]
        elif caption or area(_around(members)) > LOGO * width * height:
            visuals.append(Visual(kind, _around(members), caption, tuple(members)))
    return visuals


def _with_drawn_legends(regions, texts, captions, height):
    """A legend that is part of a drawing looks like a table or a line of text. Without a word in the PDF and without a
    table's caption, what touches a figure is part of it."""
    drawn = [r for r in regions if r.label in VISUAL - {"table"}]
    tables = [c for c in captions if _kind_of(texts[c.order]) == "table"]

    def is_legend(r):
        is_line = r.label in LINES and r.box[3] - r.box[1] < LEGEND_HEIGHT * height
        return (is_line or r.label == "table" and all(_distance(r, c, height) > NEXT for c in tables)) \
            and not texts[r.order] and any(_gap(r.box, d.box) < TOUCH * height for d in drawn)

    return [replace(r, label="image") if is_legend(r) else r for r in regions]


def with_hidden_tables(regions, texts, words, height):
    """A table of sentences is taken for program code by the layout model. What stands right at the caption of a table, and has
    headings set apart in its first line, is one."""
    captions = [r for r in regions if r.label == "figure_title" and OWN_CAPTION.match(texts[r.order])]
    return [replace(r, label="table") if r.label == "algorithm" and _has_columns(words[r.order])
            and any(_distance(r, c, height) < AT_CAPTION for c in captions) else r for r in regions]


def _has_columns(words):
    first = next(iter(lines(words)), [])
    return any(b.box[0] - a.box[2] > COLUMN_GAP * a.size for a, b in pairwise(first))


def alone(regions, texts, groups, height):
    """Captions of tables and figures that stand alone: no table, picture, code or formula is near that could be meant."""
    seen = {g.caption.order for g in groups if g.caption}
    things = [r for r in regions if r.label in VISUAL | {"algorithm", "display_formula"}]
    return [c for c in regions if c.label == "figure_title" and c.order not in seen
            and (OWN_CAPTION.match(texts[c.order]) or OWN_FIGURE.match(texts[c.order]))
            and all(_distance(r, c, height) > NEXT for r in things)]


def _is_next_column(caption, region, captions, regions, height):
    """Whether the caption stands in the column beside, at a picture of its own there, while this column has a caption too."""
    return not _share_column(caption, region) and any(_share_column(c, region) for c in captions) \
        and any(r.label in VISUAL and _share_column(r, caption) and _distance(r, caption, height) < NEXT for r in regions)


def _share_column(a, b):
    return min(a.box[2], b.box[2]) > max(a.box[0], b.box[0])


def _with_panel_captions(caption, members, panels, height):
    near = _grow(_around(members), TOUCH * height)
    return [*members, *(p for p in panels if p is not caption and overlap(p.box, near) > 0.5 * area(p.box))]


def _side(kind, regions, captions, height):
    """(whether this page has its captions above, those that stand so at a picture: a picture on their other side has its own).
    Tables usually have them above and figures below."""
    def beside(is_above):
        return {c.order for c in captions for r in regions if r.label in VISUAL and _kind(r) == kind
                and _is_above(c, r) == is_above and _distance(r, c, height) < NEXT}

    found = {is_above: beside(is_above) for is_above in (True, False)}
    usual = kind == "table"
    side = usual if len(found[usual]) >= len(found[not usual]) else not usual
    return side, found[side]


def _kind(region):
    return "table" if region.label == "table" else "figure"


def _is_above(caption, region):
    return caption.box[1] + caption.box[3] < region.box[1] + region.box[3]


def _kind_of(caption):
    """What a caption says it belongs to, in the languages whose words are known here."""
    return "table" if TABLE_WORD.match(caption) else "figure" if FIGURE_WORD.match(caption) else ""


def _with_one_owner(owned, texts):
    """A caption near a table and a figure belongs to one of them: the one it names, else the table."""
    out = {}
    for (kind, order), (caption, members) in owned.items():
        other = "table" if kind == "figure" else "figure"
        if caption is not None and (other, order) in owned and (_kind_of(texts[caption.order]) or "table") != kind:
            out |= {(kind, -1 - m.order): (None, [m]) for m in members}
        else:
            out[kind, order] = (caption, members)
    return out


def join_captions(regions, texts):
    """A caption printed in two pieces is one caption: beside each other in two columns, or the title under a lone "TABLE 1"."""
    texts, dropped = dict(texts), set()
    captions = [r for r in regions if r.label == "figure_title"]
    for first in (c for c in captions if NAMED.match(texts[c.order])):
        is_lone = bool(LONE_LABEL.fullmatch(texts[first.order]))
        for second in captions:
            is_beside = abs(first.box[1] - second.box[1]) < LEVEL and first.box[2] <= second.box[0] + LEVEL
            is_under = is_lone and _is_above(first, second) \
                and second.box[1] - first.box[3] < first.box[3] - first.box[1] \
                and first.box[0] < second.box[2] and second.box[0] < first.box[2]
            if (is_beside or is_under) and not NAMED.match(texts[second.order]):
                texts[first.order] = f"{texts[first.order]} {texts[second.order]}"
                dropped.add(second.order)
    return [r for r in regions if r.order not in dropped], texts


def _with_loose_panels(owned, height):
    """Panels too far from the caption belong to the nearest captioned figure, directly or through other panels."""
    groups = {key: (caption, list(members)) for key, (caption, members) in owned.items()}
    while True:
        apart = [(min(_gap(a.box, b.box) for a in members for b in others), key, home)
                 for key, (caption, members) in groups.items() if key[0] == "figure" and caption is None
                 for home, (own, others) in groups.items() if home[0] == "figure" and own is not None]
        least, key, home = min(apart, default=(math.inf, None, None))
        if least >= NEXT * height:
            return groups
        panels = groups.pop(key)[1]
        groups[home][1].extend(p for p in panels if p not in groups[home][1])       # a letter between two panels stands near both


def take_strays(visuals, rows, height):
    """Give short loose lines to the figure they touch. Returns the visuals and the lines that are left."""
    left = []
    for row in rows:
        box = _box(w.box for w in row)
        near = min((v for v in visuals if v.kind == "figure"), key=lambda v: _gap(v.box, box), default=None)
        is_text = sum(len(w.text) for w in row) > LEGEND
        if near is None or _gap(near.box, box) > TOUCH * height or is_text:
            left.append(row)
            continue
        wider = replace(near, box=_box([near.box, box]), stray=(*near.stray, *row))
        visuals = [wider if v is near else v for v in visuals]
    return visuals, left


def _gap(a, b):
    return max(a[0] - b[2], b[0] - a[2], 0) + max(a[1] - b[3], b[1] - a[3], 0)


def _distance(region, caption, height):
    a, b = region.box, caption.box
    aside = max(a[0] - b[2], b[0] - a[2], 0)
    apart = max(a[1] - b[3], b[1] - a[3], 0)
    return (apart + aside) / height


def _around(regions):
    return _box(r.box for r in regions)


def _box(boxes):
    boxes = list(boxes)
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _grow(box, by):
    return box[0] - by, box[1] - by, box[2] + by, box[3] + by


def unsupported(readout, words):
    """Numbers the AI calls printed that the PDF's own text inside the figure does not hold. None when there is nothing to
    compare: the figure is a bitmap, or the AI calls no number printed."""
    printed = normal(" ".join(w.text for w in words))
    if not re.search(r"\d", printed):
        return None
    known = {normal(n) for w in words for n in NUMBERS.findall(w.text)} | {normal(w.text) for w in words}
    claimed = [cell for table in readout["data"] if table["values"] == "printed" for row in table["rows"] for cell in row]
    numbers = [n for cell in claimed for n in NUMBERS.findall(cell)]
    negative = {normal(n) for n in NEGATIVE.findall(" ".join(w.text for w in words).translate(DASHES))}
    if not numbers:
        return None
    added = {n for cell in claimed if NEGATIVE.match(cell.translate(DASHES)) and not RANGE.search(cell.translate(DASHES))
             for n in NUMBERS.findall(cell)[:1] if normal(n).lstrip("~") not in negative}
    return sorted(added | {n for n in numbers if normal(n) not in known and normal(n).lstrip("~") not in known})


def _line(text):
    return defused(" ".join(str(text).replace("|", "\\|").split()))


def render(readout, doubtful=None):
    """A figure's readout as Markdown lines. `doubtful` is what `unsupported` said."""
    out = [f"**{_line(readout['kind']).capitalize()}.** {_line(readout['summary'])}"]
    for table in readout["data"]:
        columns = [_line(c) for c in table["columns"]]
        rows = [[_line(c) for c in row] for row in table["rows"]]
        width = max([len(columns), *map(len, rows)], default=0)
        if not rows or not width:
            continue
        kind = {"printed": "values printed in the figure" + (", all numbers found in the PDF's text" if doubtful == [] else ""),
                "estimated": "values estimated from the axes",
                "mixed": "some values estimated from the axes"}[table["values"]]
        out.append(f"{_line(table['title']) or 'Data'} ({kind}):")
        filled = [row + [""] * (width - len(row)) for row in [columns, *rows]]
        lines = ["| " + " | ".join(row) + " |" for row in filled]
        out.append("\n".join([lines[0], "|" + " --- |" * width, *lines[1:]]))
    if readout["relations"]:
        out.append("Connections:\n" + "\n".join(f"- {_line(r)}" for r in readout["relations"]))
    if readout["text"]:
        out.append("Other text in the figure: " + "; ".join(_line(t) for t in readout["text"]))
    if readout["unreadable"].strip():
        out.append(f"Unsure: {_line(readout['unreadable'])}")
    if doubtful:
        out.append("Check these against the image; the PDF's own text does not hold them: " + ", ".join(doubtful))
    return "\n\n".join(out)
