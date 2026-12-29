"""The whole way from a PDF to one Markdown document."""
import hashlib
import io
import json
import re
import threading
import traceback
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import dataclass, replace
from itertools import islice
from pathlib import Path
from urllib.parse import quote

from PIL import Image

from . import (
    __version__,
    context,
    continued,
    cutoff,
    edges,
    figures,
    fractions,
    furniture,
    log,
    numbering,
    overview,
    pdf,
    prompts,
    text,
    visuals,
)
from .addresses import mended
from .assemble import Block, contents, markdown, region_text
from .layout import RENDER_DPI, Layout, area
from .readers import Cancelled

CROP_DPI = 300
SNIPPET_DPI = 150
FORMULAS_PER_REQUEST = 8
SNIPPETS_PER_REQUEST = 4
FIRST_PAGES = 3          # the title and the abstract are here, perhaps behind the cover sheet of a library
SCAN_WORDS = 15          # a page with fewer words than this, and none where the layout shows text, is a picture of a page
CONTENTS_FROM = 3        # a file with fewer headings, tables and figures needs no list of them
SIDEWAYS = 0.9            # of the letters of a table that is printed sideways
GARBLED = 0.3            # share of unknown characters from which a page is treated like a scan
SHORT = 0.4              # of the readable characters stored in the PDF: a transcription with fewer has lost text
PICTURES = {"image", "chart", "header_image", "footer_image", "seal"}
SCANNED = "Scanned page"
TRANSCRIBED = "An AI copied its text, and nothing could confirm it."
HARD_TO_READ = " It is hard to read: [?] stands after what the AI was not sure of, and other numbers and names may be wrong too."
MARGIN = 0.08
EDGE = 4                 # points around everything that is cut out
ATTENTION = {"doubtful", "failed", "left out"}
LINE_NUMBERS = 4         # this many lines with only a number each are the line numbers of a manuscript
IMAGE_LINK = re.compile(r"\]\(images/(page-[\w-]+\.png)\)")


WEAK = {"doubtful", "failed"}      # what a cheaper AI read so goes to the other one


@dataclass(frozen=True)
class Result:
    markdown: str
    images: dict          # file name -> PNG data
    report: dict


class _Paper:
    """Everything known about the paper while it is being converted."""

    def __init__(self, document, reader, pool, layout, options):
        self.document, self.reader, self.pool, self.layout = document, reader, pool, layout
        self.first = options.get("first")                # a cheaper AI, whose doubtful answers go to `reader`
        self.read_figures = options.get("figures", True)
        self.pages = [document.page(n) for n in range(1, len(document) + 1)]
        self.vocabulary = text.vocabulary(self.pages)
        self.about = 0, ""
        self.images, self.checks, self.formulas, self.snippets = {}, [], [], []

    def picture(self, page, box, dpi=CROP_DPI):
        box = _with_edge(page, box)
        longest = max(box[2] - box[0], box[3] - box[1]) / 72
        dpi = min(dpi, visuals.LONGEST_SIDE / longest)
        return self.document.picture(page.number, box, dpi, page.turn)

    def background(self, caption):
        about, named = self.about[1], context.mentions(self.pages, caption)
        return prompts.FIGURE_CONTEXT.format(about=about or "unknown", mentions=named or "nowhere") \
            if about or named else ""

    def keep(self, name, picture):
        """Pictures wait as PNG data: a thesis with many figures would not fit into memory otherwise."""
        data = io.BytesIO()
        picture.save(data, "PNG", compress_level=3)
        self.images[name] = data.getvalue()
        return f"images/{name}"

    def ask(self, read, name, *rest):
        """Let the AI read a kept picture as soon as one of the workers is free."""
        return self.submit(lambda: self.twice(read, Image.open(io.BytesIO(self.images[name])), *rest))

    def twice(self, read, *given):
        """One Reading, or a list of them for pictures that are sent together."""
        if self.first is None or read is visuals.read_figure:   # a figure has no check that finds the faults of a small AI
            return read(self.reader, *given)
        if read is visuals.read_table:
            return read(self.first, *given, then=self.reader)
        found = read(self.first, *given)
        if not isinstance(found, list):
            return _surer(found, read(self.reader, *given)) if found.state in WEAK else found
        weak = [i for i, reading in enumerate(found) if reading.state in WEAK]
        again = read(self.reader, *([part[i] for i in weak] for part in given)) if weak else []
        better = {i: _surer(found[i], reading) for i, reading in zip(weak, again)}
        return [better.get(i, reading) for i, reading in enumerate(found)]

    def submit(self, work, *arguments):
        """Work for the pool that remembers which page and table it belongs to, for the log."""
        return self.pool.submit(copy_context().run, work, *arguments)

    def checked(self, kind, page, reading, name=""):
        """Note how one part of the paper came out."""
        self.checks.append((kind, page.number, reading.state, reading.detail, name))
        log.note(f"{kind}: {reading.state}", name=name, why=reading.detail, ours=reading.markdown)


def _surer(before, after):
    return before if after.state == "failed" else after


def convert(path, reader=None, layout=None, progress=None, cancel=None, history=None, **options):
    """Convert one PDF. `reader` is a `readers.Reader` or None; `progress(done, total, message)` is called as it goes;
    setting the event `cancel` stops it. `history`, a `log.Log`, takes down every step, also of a conversion that fails."""
    with log.kept(history):
        log.note("start", paper=Path(path).name, version=__version__, reader=reader.name if reader else "none",
                 model=reader.model if reader else "", options=options)
        try:
            result = _convert(path, reader, layout, progress, cancel, options)
        except Exception as error:
            steps = [f"{Path(f.filename).name}:{f.lineno} {f.name}" for f in traceback.extract_tb(error.__traceback__)]
            log.note("stopped", error=f"{type(error).__name__}: {error}", code_path=steps)    # no folders: they hold names
            raise
        log.note("finished", report=result.report)
        return result


def _convert(path, reader, layout, progress, cancel, options):
    cancel = cancel or (reader.cancel if reader else threading.Event())
    progress = progress or (lambda *_: None)
    layout = layout or Layout()
    if reader:
        reader.start_count()
    if first := options.get("first"):
        first.start_count()
    with pdf.Document(path) as document, ThreadPoolExecutor(reader.at_once if reader else 1) as pool, \
            ThreadPoolExecutor(layout.at_once) as looking:
        paper = _Paper(document, reader, pool, layout, options)
        try:
            pending = []
            for page, picture, regions in _looked_at(paper, looking):
                if cancel.is_set():
                    raise Cancelled("Cancelled")
                progress(page.number - 1, 2 * len(document), f"Page {page.number} of {len(document)}")
                with log.about(page=page.number):
                    pending.append((page, _page_blocks(paper, page, picture, regions)))
            _send_queues(paper)
            blocks = []
            for page, items in pending:
                progress(len(document) + page.number - 1, 2 * len(document), f"Reading tables and figures, page {page.number}")
                blocks.append(Block("page", page.number, ""))
                with log.about(page=page.number):
                    for item in items:
                        blocks += item() if callable(item) else [item]
        except BaseException as error:
            if reader and not isinstance(error, Exception):      # Ctrl+C: also stop what is running
                reader.cancel.set()
            pool.shutdown(wait=False, cancel_futures=True)
            looking.shutdown(wait=False, cancel_futures=True)
            raise
        for one in filter(None, (paper.first, reader)):
            if one.blocked:                 # signed out or out of allowance: a file full of gaps would look finished
                raise one.blocked
        blocks, left_out = furniture.settle(blocks)
        blocks = continued.name_columns(blocks)
        numbers = numbering.printed(paper.pages)
        body = numbering.shown(mended(markdown(blocks, paper.vocabulary), document.addresses()), numbers)
        report = {**_report(paper, document, reader), "about": overview.about(blocks),
                  "printed pages": numbering.summary(numbers), "has tables": "\n| --- |" in body, "left out": left_out}
    progress(1, 1, "Done")
    head = _front(report, contents(blocks, paper.vocabulary))        # once to know its length, then with the right lines
    head = _front(report, contents(blocks, paper.vocabulary, before=head.count("\n")))
    return Result(head + body, paper.images, report)


def _looked_at(paper, looking):
    """Each page with its picture and its regions. The next pages are looked at while one is worked on; the pictures are
    drawn here, because PDFium must not be used by two threads."""
    ahead, pages = deque(), iter(paper.pages)
    while True:
        for page in islice(pages, paper.layout.at_once + 1 - len(ahead)):
            picture = None if page.broken else paper.document.picture(page.number, dpi=RENDER_DPI, turn=page.turn)
            ahead.append((page, picture, picture and looking.submit(paper.layout.regions, picture, page.width, page.height)))
        if not ahead:
            return
        page, picture, found = ahead.popleft()
        yield page, picture, found and found.result()


def _page_blocks(paper, page, picture, regions):
    """The page's blocks in reading order; those that wait for the AI are functions that return their blocks."""
    if page.broken:
        paper.checks.append(("page", page.number, "failed", "it is damaged in the PDF"))
        return [Block("text", page.number, "> Missing: this page is damaged in the PDF and cannot be opened.")]
    letters = sum(len(w.text) for w in page.words)
    log.note("page looked at", letters=letters, unknown=page.damaged, hidden=page.unseen,
             parts=[(r.order, r.label, [round(side) for side in r.box]) for r in regions])
    if page.unseen:
        paper.checks.append(("hidden text", page.number, "left out",
                             f"{page.unseen} characters that cannot be seen on the page, or belong to a watermark"))
    if _is_scan(page, regions):
        log.note("taken for a scan: the AI reads the whole page")
        return _scan(paper, page, regions)
    regions, words, loose, margin = _with_whole_tables(page, regions)
    whole = {r.order: fractions.written_out(_level(words[r.order]), () if r.label == "display_formula" else page.bars)
             for r in regions}
    texts = {r.order: region_text(r.label, whole[r.order], paper.vocabulary) for r in regions}
    if page.number <= FIRST_PAGES:
        paper.about = max(paper.about, context.about(regions, texts), key=lambda found: found[0])
    regions, texts = figures.join_captions(regions, texts)
    regions = figures.with_hidden_tables(regions, texts, whole, page.height)
    groups = _with_edges(picture, page, regions, figures.group(regions, texts, page.width, page.height))
    groups, loose = figures.take_strays(groups, loose, page.height)
    numbers = _formula_numbers(regions)
    captions = {g.caption.order for g in groups if g.caption}
    absorbed = {m.order for g in groups for m in g.members} | {c for c in captions if texts[c]} | set(numbers.values())
    items = []
    for region in regions:
        owner = next((g for g in groups if min(m.order for m in g.members) == region.order), None)
        if owner:
            items.append((region.order, _visual(paper, page, owner, words, texts)))
        elif region.order in absorbed:
            continue
        elif region.label == "display_formula":
            items.append((region.order, _formula(paper, page, region, texts.get(numbers.get(region.order), ""), texts)))
        elif not texts[region.order]:
            if region.label not in furniture.LABELS | PICTURES | {"aside_text", "formula_number"} and _is_blank(page, region):
                items.append((region.order, _picture_of_text(paper, page, region)))
        elif region.label in furniture.LABELS:
            items.append((region.order, Block(region.label, page.number, texts[region.order], place=_height(page, region.box))))
        else:
            items.append((region.order, _prose(paper, page, region, words[region.order], texts[region.order])))
    items += [(c.order + 0.5, _not_found(paper, page, texts[c.order]))
              for c in figures.alone(regions, texts, groups, page.height)]
    items += [(_place_of(row, regions), _loose_line(paper, page, row)) for row in loose]
    items += [(_place_of(row, regions), replace(_line_block(page, row), kind="footer")) for row in margin]
    return [item for _, item in sorted(items, key=lambda pair: pair[0])]


def _with_edges(picture, page, regions, groups):
    """Figures with the legends, colour bars and titles that the layout model cut off."""
    if not any(g.kind == "figure" for g in groups):
        return groups
    drawn, out = edges.ink(picture), []
    for group in groups:
        if group.kind == "figure":
            inside = {m.order for m in group.members}
            others = [r.box for r in regions if r.order not in inside] + [g.box for g in groups if g is not group]
            box = edges.grown(group.box, drawn, others, page.height)
            if box != group.box:
                log.note("figure was cut too tight", page=page.number, before=group.box, now=box)
                group = replace(group, box=box)
        out.append(group)
    return out


def _not_found(paper, page, caption):
    """The file must say so when a caption names a table or figure that was not found."""
    name = re.match(r"[^\W\d]+\.?\s*[\w.]+", caption)
    kind = "table" if figures.OWN_CAPTION.match(caption) else "figure"
    paper.checks.append((kind, page.number, "failed", "it was not recognised on the page", name.group() if name else ""))
    left = "Its rows may stand mixed up in the text of this page, so look" if kind == "table" \
        else "What it shows is missing here. Look"
    return Block("text", page.number, f"> Not recognised: no {kind} was found for this caption. {left} at the page of the PDF.")


def _line_block(page, row):
    return Block("text", page.number, text.defused(text.tidy(text.line_text(row))), row[0].size, place=_height(page, _box(row)))


def _height(page, box):
    return (box[1] + box[3]) / 2 / page.height


def _loose_line(paper, page, row):
    block = _line_block(page, row)
    whole = _completed(paper, page, _box(row), block.text)
    return (lambda: [replace(block, text=whole())]) if pdf.UNKNOWN in block.text else block


def _level(words):
    """Words of a region that runs sideways, such as a vertical label, turned to read normally."""
    angle = text.dominant_angle(words)
    if not angle:
        return words
    width, height = max(w.box[2] for w in words), max(w.box[3] for w in words)
    return pdf.upright(words, angle, width, height)


def _sideways(words):
    """The direction a table is printed in on a page that is upright itself. Sideways headings alone do not turn a table."""
    angle = text.dominant_angle(words)
    letters = sum(len(w.text) for w in words)
    return angle if sum(len(w.text) for w in words if w.angle == angle) >= SIDEWAYS * letters else 0


def _is_garbled(page, regions):
    """Too many letters without a name to copy the text. Those inside a chart say nothing about the text beside it."""
    charts = [r.box for r in regions if r.label in PICTURES]
    beside = [w.text for w in page.words if not any(x0 <= w.cx <= x1 and y0 <= w.cy <= y1 for x0, y0, x1, y1 in charts)]
    letters = "".join(beside or [w.text for w in page.words])
    return letters.count(pdf.UNKNOWN) > GARBLED * len(letters)


def _is_scan(page, regions):
    written = [r for r in regions if r.label not in PICTURES]
    if page.hidden or _is_garbled(page, regions):
        return True
    empty = sum(area(r.box) for r in written if r.label not in furniture.LABELS | {"table"} and _is_blank(page, r))
    is_stamped = empty > 0.8 * sum(area(r.box) for r in written)      # "Downloaded from ..." under a scanned page
    return empty > 0.02 * page.width * page.height and (is_stamped or len(page.words) < SCAN_WORDS)


def _is_blank(page, region):
    x0, y0, x1, y1 = region.box
    return not any(x0 <= w.cx <= x1 and y0 <= w.cy <= y1 for w in page.words)


def _share_out(page, regions):
    """Give each word to the smallest region it stands in. Words outside all regions come back as loose lines, and as lines
    that stand alone in the margin."""
    owned, outside = {r.order: [] for r in regions}, []
    by_size = sorted(regions, key=lambda r: area(r.box))
    for word in page.words:
        home = next((r for r in by_size if r.box[0] - 1 <= word.cx <= r.box[2] + 1
                     and r.box[1] - 1 <= word.cy <= r.box[3] + 1), None)
        (owned[home.order] if home else outside).append(word)
    rows = text.lines([w for w in outside if not w.angle])
    inner = [row for row in rows if MARGIN * page.height <= row[0].cy <= (1 - MARGIN) * page.height]
    near = [r.box for r in regions if r.label not in furniture.LABELS] + [_box(row) for row in inner]
    loose = [row for row in rows if row in inner or _touches(row, near)]
    numbered = [row for row in loose if len(row) == 1 and row[0].text.isdigit()]
    return (owned, [row for row in loose if len(numbered) < LINE_NUMBERS or row not in numbered],
            [row for row in rows if row not in loose])


def _with_whole_tables(page, regions):
    words, loose, margin = _share_out(page, regions)
    whole = cutoff.whole_tables(regions, loose)
    if whole == regions:
        return regions, words, loose, margin
    log.note("table was cut off too early", page=page.number, now=[r.box for r in whole if r not in regions])
    return whole, *_share_out(page, whole)


def _with_edge(page, box):
    """The box with a little of what surrounds it, as far as the page goes."""
    return max(0, box[0] - EDGE), max(0, box[1] - EDGE), min(page.width, box[2] + EDGE), min(page.height, box[3] + EDGE)


def _box(row):
    return row[0].box[0], min(w.box[1] for w in row), row[-1].box[2], max(w.box[3] for w in row)


def _touches(row, boxes):
    """Words in the margin that stand as close to the text as lines of one paragraph do, such as the first line of a
    caption."""
    if not any(c.isalnum() for w in row for c in w.text):
        return False
    x0, y0, x1, y1 = _box(row)
    return any(max(top - y1, y0 - bottom) < 0.5 * row[0].size and left < x1 and x0 < right for left, top, right, bottom in boxes)


def _place_of(row, regions):
    """Just after the last region that ends above the line, in the same column."""
    x0, x1, y = min(w.box[0] for w in row), max(w.box[2] for w in row), row[0].cy
    above = [r for r in regions if r.box[3] <= y + 2 and r.box[0] < x1 and x0 < r.box[2]]
    return max(above, key=lambda r: r.box[3]).order + 0.5 if above else -0.5


def _prose(paper, page, region, words, value):
    block = Block(region.label, page.number, value, max((w.size for w in words), default=0.0), place=_height(page, region.box))
    whole = _completed(paper, page, region.box, value)
    return (lambda: [replace(block, text=whole())]) if pdf.UNKNOWN in value else block


def _completed(paper, page, box, value):
    """Text from the PDF whose nameless symbols the AI reads in the picture; the function returned waits for the answer."""
    if pdf.UNKNOWN not in value:
        return lambda: value
    if paper.reader is None:
        paper.checks.append(("unknown symbols", page.number, "failed", "no AI was used"))
        return lambda: value
    entry = _queue(paper.snippets, page, paper.picture(page, box, dpi=SNIPPET_DPI), value)

    def finish():
        reading = entry["reading"]()
        paper.checked("unknown symbols", page, reading)
        return reading.markdown

    return finish


def _queue(queue, page, picture, printed):
    """Small cut-outs wait here, so that several can share one request."""
    entry = {"page": page.number, "picture": picture, "printed": printed, "reading": None}
    queue.append(entry)
    return entry


def _formula_numbers(regions):
    """{formula: its number} by order. The number goes to the nearest formula on its line, so the two columns of a page
    never swap numbers."""
    owner = {}
    for number in (r for r in regions if r.label == "formula_number"):
        middle = (number.box[1] + number.box[3]) / 2
        level = [r for r in regions if r.label == "display_formula" and r.box[1] < middle < r.box[3]]
        near = min(level, key=lambda r: (r.box[0] > number.box[0],      # numbers stand at the right, seldom at the left
                                         max(number.box[0] - r.box[2], r.box[0] - number.box[2])), default=None)
        if near is not None:
            owner.setdefault(near.order, number.order)
    return owner


def _formula(paper, page, region, number, texts):
    entry = _queue(paper.formulas, page, paper.picture(page, region.box), texts[region.order])

    def finish():
        reading = entry["reading"]() if entry["reading"] else visuals.Reading(entry["printed"], "failed", "no AI was used")
        paper.checked("formula", page, reading)
        value = reading.markdown
        if number:
            value = value.replace("\n$$", f" \\tag{{{number.strip('()[] ')}}}\n$$", 1) if value.startswith("$$") \
                else f"{value} {number}"
        return [Block("formula", page.number, value)]

    return finish


def _send_queues(paper):
    if paper.reader is None:
        return
    for queue, size, read in ((paper.formulas, FORMULAS_PER_REQUEST, visuals.read_formulas),
                              (paper.snippets, SNIPPETS_PER_REQUEST, visuals.read_snippets)):
        for start in range(0, len(queue), size):
            batch = queue[start:start + size]
            with log.about(item=f"{read.__name__.removeprefix('read_')} {start + 1} to {start + len(batch)}",
                           pages=[e["page"] for e in batch]):
                job = paper.submit(paper.twice, read, [e["picture"] for e in batch], [e["printed"] for e in batch])
            for i, entry in enumerate(batch):
                entry["reading"] = lambda job=job, i=i: job.result()[i]


def _visual(paper, page, visual, words, texts):
    """Send a table or figure to the AI; the function returned waits for the answer."""
    count = 1 + sum(name.startswith(f"page-{page.number:03}-{visual.kind}") for name in paper.images)
    file = f"page-{page.number:03}-{visual.kind}-{count}.png"
    inside = [*(w for m in visual.members for w in words[m.order]), *visual.stray]
    picture, box = paper.picture(page, visual.box), _with_edge(page, visual.box)
    if visual.kind == "table" and (angle := _sideways(inside)):
        picture, turned = picture.rotate(angle, expand=True), _level([replace(inside[0], box=box, angle=angle), *inside])
        box, inside = turned[0].box, turned[1:]
    link = paper.keep(file, picture)
    caption = texts[visual.caption.order] if visual.caption else ""
    whole = _completed(paper, page, visual.caption.box, caption) if caption else lambda: ""
    what = {"page": page.number, "item": f"{visual.kind} {count}"}
    with log.about(**what):
        log.note("cut out", picture=link, caption=caption, words=text.verbatim(inside))
        if visual.kind == "table":
            job = paper.ask(visuals.read_table, file, inside, paper.vocabulary, box)
        elif paper.read_figures:
            job = paper.ask(visuals.read_figure, file, inside, caption, paper.background(caption))
        else:
            job = None

    def finish():
        reading = job.result() if job else replace(visuals.read_figure(None, None, inside, caption), state="left as picture",
                                                   detail="figures were not asked for")
        name = re.match(r"[^\W\d]+\.?\s*[\w.]+", caption)
        with log.about(**what):
            paper.checked(visual.kind, page, reading, name.group() if name else "")
        title = whole()
        reading = replace(reading, markdown=text.defused(reading.markdown))
        parts = [title, *map(text.defused, reading.above)]
        if visual.kind == "table":
            parts += [reading.markdown, *map(text.defused, reading.below)]
        else:
            shown = f"![{(name.group() if name else 'Figure').rstrip('.')}]({link})"
            parts += ["\n".join(f"> {line}".rstrip() for line in f"{shown}\n\n{reading.markdown}".strip().split("\n"))]
        title = title or (continued.NO_CAPTION if visual.kind == "table" else "")
        sides = visual.box[0] / page.width, visual.box[2] / page.width
        return [Block(visual.kind, page.number, "\n\n".join(p for p in parts if p), title=title, sides=sides,
                      has_names=reading.has_names)]

    return finish


def _picture_of_text(paper, page, region):
    """A paragraph that the PDF holds only as a picture, on a page whose other text is real."""
    job = paper.submit(visuals.read_page, paper.reader, paper.picture(page, region.box)) if paper.reader else None

    def finish():
        reading = job.result() if job else visuals.Reading("", "failed", "no AI was used")
        paper.checked("picture of text", page, reading)
        copied = reading.markdown.replace("[[figure]]", "").strip()
        if reading.markdown and not copied:
            return []                                   # a picture without words
        if not copied:
            return [Block("scan", page.number, f"> Missing: some text on this page is only a picture ({reading.detail}).")]
        return [Block("scan", page.number, f"> The next passage is a picture in the PDF. {TRANSCRIBED}\n\n{copied}")]

    return finish


def _scan(paper, page, regions):
    """A page without usable text of its own: the AI copies it whole, and its figures are read one by one."""
    if paper.reader is None:
        paper.checks.append(("scanned page", page.number, "failed", "no AI was used"))
        return _stored_text(paper, page, regions, "no AI was used")
    job = paper.submit(visuals.read_page, paper.reader, paper.picture(page, (0, 0, page.width, page.height)), prompts.SCAN)
    empty = {r.order: "" for r in regions}
    shown = [_visual(paper, page, _with_caption(g), {r.order: [] for r in regions}, empty)
             for g in figures.group(regions, empty, page.width, page.height) if g.kind == "figure"]

    def finish():
        reading = job.result()
        stored = sum(len(w.text) for w in page.words) - page.damaged
        if reading.markdown and len("".join(reading.markdown.split())) < SHORT * stored:
            reading = visuals.Reading("", "failed", "the AI returned much less text than the PDF has stored")
        paper.checked("scanned page", page, reading)
        read = [block.text for show in shown for block in show()]
        if not reading.markdown:
            return [*_stored_text(paper, page, regions, reading.detail), *(Block("scan", page.number, value) for value in read)]
        parts = reading.markdown.split("[[figure]]")
        body = "".join(part + (read[i] if i < len(read) and i < len(parts) - 1 else "") for i, part in enumerate(parts))
        note = f"> This page is a scan. {TRANSCRIBED}{HARD_TO_READ if reading.state == 'doubtful' else ''}"
        return [Block("scan", page.number, "\n\n".join([note, body.strip(), *read[len(parts) - 1:]]), title=SCANNED)]

    return [finish]


def _with_caption(visual):
    """The figure with its caption in the picture: on a scan nothing else tells the AI what the caption says."""
    boxes = [visual.box, visual.caption.box] if visual.caption else [visual.box]
    return replace(visual, box=tuple(pick(side) for pick, side in zip((min, min, max, max), zip(*boxes))))


def _stored_text(paper, page, regions, reason):
    """What the PDF itself holds for a scanned page: often the output of an older OCR program, sometimes nothing."""
    is_garbled = _is_garbled(page, regions)
    words, loose, _ = _share_out(replace(page, words=[]) if is_garbled else page, regions)
    found = [Block("text", page.number, region_text(r.label, _level(words[r.order]), paper.vocabulary)) for r in regions]
    found += [_line_block(page, row) for row in loose]
    rest = ("The text below was stored in the PDF by an OCR program and may hold errors." if page.words and not is_garbled
            else "Its text is missing here.")
    note = f"> This page is a scan and was not read by an AI ({reason}). {rest}"
    return [Block("scan", page.number, note, title=SCANNED), *(b for b in found if b.text)]


def fingerprint(path):
    """Tells two papers apart that have the same name."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _report(paper, document, reader):
    asked = [one for one in (paper.first, reader) if one]
    counts = Counter((check[0], check[2]) for check in paper.checks)
    attention = [{"what": c[4] if len(c) > 4 and c[4] else c[0], "kind": c[0], "page": c[1], "state": c[2], "why": c[3]}
                 for c in paper.checks if c[2] in ATTENTION or (c[2] == "unchecked" and c[0] != "figure")]
    return {"source": document.path.name, "sha256": fingerprint(document.path), "pages": len(document), "version": __version__,
            "reader": ", then ".join(map(_who, asked)) or "none", "used": _together(one.used for one in asked),
            "requests": sum(one.calls for one in asked),
            "counts": {f"{kind} {state}": n for (kind, state), n in sorted(counts.items())}, "attention": attention}


def _together(counts):
    """What several AIs used, by model."""
    out = {}
    for model, used in (item for count in counts for item in count.items()):
        out[model] = {key: n + out.get(model, {}).get(key, 0) for key, n in used.items()}
    return out


def _who(reader):
    """The AI and model that read this paper. A name such as "sonnet" means a newer model every few months, so the model's
    own name stands beside it."""
    real = [name for name in sorted(reader.used) if name and name != reader.model]
    return f"{reader.name} {reader.model}".strip() + (f" ({', '.join(real)})" if real else "")


def _front(report, parts):
    """A few lines at the top that tell the reading AI what this file is and what it can rely on."""
    counts = report["counts"]
    tables = sum(n for name, n in counts.items() if name.startswith("table "))
    lines = ["---", f"source: {json.dumps(report['source'], ensure_ascii=False)}", f"pages: {report['pages']}",
             f"converter: paper2ai {report['version']}, reader {report['reader']}"]
    if report["printed pages"]:
        lines.append(f"printed pages: {report['printed pages']}")
    if tables and report["reader"] == "none":
        lines.append("tables: the PDF's own text, lined up as printed; no AI has sorted it into cells")
    elif tables:
        lines.append(f"tables: {counts.get('table verified', 0)} of {tables} match the PDF's own text; where "
                     "that text is unclear, a note under the table names the cells")
    if report["has tables"]:                             # those of scanned pages too, which are not counted above
        lines.append("merged cells: repeated in all rows and columns they cover, so do not add such a value twice")
    if filled := counts.get("unknown symbols unchecked", 0):
        lines.append(f"symbols: in {filled} passages an AI filled in symbols the PDF stores as unknown codes")
    if missing := counts.get("unknown symbols failed", 0):
        lines.append(f"unknown: in {missing} passages {pdf.UNKNOWN} stands for a symbol that could not be read")
    ai = " No AI was used: figures and formulas hold only the text printed in them." if report["reader"] == "none" else \
        " An AI wrote the quote blocks (>), which describe figures and tables, the LaTeX of formulas ($$), and the text of " \
        "pages marked as scans."
    lines.append(f"note: Running text is copied from the PDF.{ai}")
    is_described = any(name.startswith("figure ") and name != "figure left as picture" for name in counts)
    lines.append(f"how to use: {prompts.USE}{prompts.USE_FIGURES if is_described else ''}")
    if len(parts) >= CONTENTS_FROM:
        lines += ["contents: |  # line of this file, page of the PDF, title; read only the lines you need",
                  *(f"  {part}" for part in parts)]
    lines += ["---", "", ""]
    return "\n".join(lines)


def files_of(name, folder):
    """Where the pictures, the report and the log of the paper `name` go: apart, so that `folder` itself lists the papers only."""
    return Path(folder) / "files" / name


def save(result, folder, name=""):
    """Write the document as `name`.md into `folder`, its images and the report where `files_of` says; returns its path."""
    name = name or Path(result.report["source"]).stem
    files = files_of(name, folder)
    files.mkdir(parents=True, exist_ok=True)
    for old in files.glob("page-[0-9][0-9][0-9]-*.png"):       # of an earlier conversion
        if old.name not in result.images:
            old.unlink()
    for picture_name, picture in result.images.items():
        (files / picture_name).write_bytes(picture)
    target = Path(folder) / f"{name}.md"
    address = re.sub(r"[<>%#?\\\n\r]", lambda sign: quote(sign[0]), name)       # these would end the link
    target.write_text(IMAGE_LINK.sub(lambda link: f"](<files/{address}/{link[1]}>)", result.markdown), "utf-8")
    (files / "report.json").write_text(json.dumps(result.report, indent=2, ensure_ascii=False), "utf-8")
    return target
