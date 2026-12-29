"""Exact text and page pictures from a PDF, through PDFium.

Everything here uses *view* coordinates: points, origin at the top left of the page as a person sees it,
y growing downwards. PDFium is not thread-safe, so call this module from one thread only.
"""
import ctypes
import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import groupby, product
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from pypdfium2 import raw

from .fonts import UNKNOWN, mark_symbol_fonts
from .ligatures import restore
from .marks import without_watermark
from .objects import address, is_clipped, nameless, short_lines, text_objects

LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st",
                           "\u00a0": " ", "\u2002": " ", "\u2003": " ", "\u2009": " ", "\u200b": "", "\ufeff": "",
                           "\uf0b7": "•", "\uf0a7": "•", "\uf0d8": "•", "\uf0a8": "•"}
                          | dict.fromkeys(map(chr, range(0xfe00, 0xfe10)), ""))      # unseen marks that choose a form of a sign
NO_FONT = "\0"           # of letters without a name: no font in a PDF is called this
ACCENTS = {"\u00b4": "\u0301", "`": "\u0300", "\u02c6": "\u0302", "\u02dc": "\u0303", "\u00a8": "\u0308", "\u02c7": "\u030c",
           "\u02d8": "\u0306", "\u02d9": "\u0307", "\u02da": "\u030a",
           "\u00b8": "\u0327", "\u02db": "\u0328", "\u02dd": "\u030b", "\u00af": "\u0304"}
ACCENTS = {**ACCENTS, **{sign: sign for sign in (*ACCENTS.values(), "\u20d7")}}       # some fonts name them so
SOFT_HYPHENS = "\u00ad\u0002\ufffe"
LIGATURE = 2             # of the font size: the parts of an "ffi" all carry the box of the whole
MAX_PIXELS = 40_000_000  # of a page picture: an A3 page at 300 dpi fits, a poster gets fewer dots per inch
TINY = 1.5               # points: no one reads letters this small
PALE = 235               # of 255: letters this light are looked at on the page picture, because they may be white on white
SQUARE = 10              # points
LOW = 0.3                # of a cell: a sign no higher than this, as "_" or "−", stands where its line says
TALL = 1.6               # of a cell: a big bracket or sum
OVER = 0.6, 1.2          # of a cell: a line drawn this far above where a letter stands is its bar
UNDER = 0.5              # of a cell: what stands so close above a line is the upper part of a fraction
BELOW = 0.22             # of a cell: how far it hangs below its line
SLANTED = 2              # degrees off the horizontal or vertical
MISREAD = 0.9            # of the letters that seem cut away: if so many are in the picture, they are not
COVERED = 0.2            # of its width: with more of a white letter under other letters, the ink there is theirs
CONTRAST = 12            # of 255: with less than this, nothing can be seen
RANGE_DASHES = "-‐‑–−"
SMALL = 0.8              # of the size of the sign before: raised or lowered print
NO_WIDTH = 0.05          # of the type size
WORD_GAP = 0.18          # of the font size: a wider jump inside a run starts a new word
BOLD_NAME = re.compile(r"bold|black|heavy|semibold|\.B(\+|$)|-B$|(^|[-+])[A-Z]*BX\d", re.I)
ITALIC_NAME = re.compile(r"ital|obli|\.I(\+|$)|-I$|(^|\+)CMTI|(^|\+)CMMI", re.I)


class PdfError(ValueError):
    """The file cannot be opened as a PDF; the message is safe to show to a user."""


@dataclass(frozen=True)
class Word:
    text: str
    box: tuple            # x0, y0, x1, y1
    size: float           # height of the character cell, a font-size stand-in that works for every font type
    angle: int            # 0, 90, 180, 270: direction the text runs, clockwise
    bold: bool
    italic: bool
    glued: bool           # no space between this word and the one before it in the PDF
    drop: float = None    # how far its box hangs below the line the letters stand on; None where nothing tells

    @property
    def cx(self):
        return (self.box[0] + self.box[2]) / 2

    @property
    def cy(self):
        return (self.box[1] + self.box[3]) / 2


@dataclass(frozen=True)
class Page:
    number: int           # 1-based
    width: float
    height: float
    words: tuple
    damaged: int          # characters whose Unicode value the PDF does not know
    hidden: bool          # the text is invisible: a scan with a text layer made by some OCR program
    unseen: int = 0       # characters left out because a person looking at the page cannot see them
    turn: int = 0         # direction most of the text ran before `turned` made it upright
    broken: bool = False  # it cannot be opened
    bars: tuple = ()      # boxes of short drawn lines, such as those of fractions; none on a turned page


class Document:
    def __init__(self, path):
        self.path = Path(path)
        try:
            self._pdf = pdfium.PdfDocument(str(self.path))
            self._last = None, None         # the last page drawn: its tables and figures are cut out one after the other
        except (pdfium.PdfiumError, FileNotFoundError) as error:
            why = "It needs a password: save a copy without one" if "password" in str(error).lower() \
                else "It is damaged, or not a PDF"
            raise PdfError(f"Cannot open {self.path.name}. {why}") from error
        if not len(self._pdf):
            raise PdfError(f"{self.path.name} has no pages")

    def __len__(self):
        return len(self._pdf)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._pdf.close()

    def page(self, number):
        try:
            page = self._pdf[number - 1]
        except pdfium.PdfiumError:
            return Page(number, 0, 0, (), 0, False, broken=True)
        width, height = page.get_size()
        is_hidden = _is_hidden(page)
        chars = _characters(page, _to_view(page))
        seen = [c for c in chars if not (c and c.hidden and not (is_hidden and c.hidden == "invisible"))]
        bars = short_lines(page, _to_view(page))
        words, damaged = _words(restore(_with_overlines(_without_accents(mark_symbol_fonts(seen)), bars)))
        return turned(Page(number, width, height, tuple(words), damaged, is_hidden, sum(c is not None for c in chars)
                           - sum(c is not None for c in seen), bars=bars))

    def addresses(self):
        """The web addresses behind the links of all pages."""
        found, link = set(), raw.FPDF_LINK()
        for number in range(len(self._pdf)):
            try:
                page = self._pdf[number]
            except pdfium.PdfiumError:
                continue
            at = ctypes.c_int(0)
            while raw.FPDFLink_Enumerate(page, at, link):
                action = raw.FPDFLink_GetAction(link)
                if action and raw.FPDFAction_GetType(action) == raw.PDFACTION_URI:
                    size = raw.FPDFAction_GetURIPath(self._pdf, action, None, 0)
                    address = ctypes.create_string_buffer(size)
                    raw.FPDFAction_GetURIPath(self._pdf, action, address, size)
                    found.add(address.value.decode("utf-8", "replace"))
        return found

    def picture(self, number, box=None, dpi=150, turn=0):
        """The page as an RGB image, turned so that text running at `turn` reads normally; `box` cuts out a part, in the
        coordinates of the turned page."""
        page = self._pdf[number - 1]
        dpi = min(dpi, 72 * math.sqrt(MAX_PIXELS / max(1, page.get_width() * page.get_height())))
        image = self._drawn(page, number, dpi, turn)
        return image.crop(tuple(round(v * dpi / 72) for v in box)) if box else image.copy()

    def _drawn(self, page, number, dpi, turn):
        what, image = self._last
        if what != (number, dpi, turn):
            image = page.render(scale=dpi / 72).to_pil().convert("RGB")
            if turn:
                image = image.rotate(turn, expand=True)
            self._last = (number, dpi, turn), image
        return image


def page_count(path):
    """0 for a file that cannot be opened: what is wrong with it is said when it is converted."""
    try:
        with Document(path) as document:
            return len(document)
    except PdfError:
        return 0


def _to_view(page):
    """Function mapping a box in PDF user space to view coordinates, honouring /Rotate and the crop box."""
    box = raw.FS_RECTF()                                # as drawn: inherited, clipped and put in order
    raw.FPDF_GetPageBoundingBox(page, box)
    left, bottom, right, top = box.left, box.bottom, box.right, box.top
    turn = page.get_rotation() % 360

    def point(x, y):
        if turn == 90:
            return y - bottom, x - left
        if turn == 180:
            return right - x, y - bottom
        if turn == 270:
            return top - y, right - x
        return x - left, top - y

    def convert(x0, y0, x1, y1):
        ax, ay = point(x0, y0)
        bx, by = point(x1, y1)
        return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)

    return convert


def _characters(page, to_view):
    """The page's characters in PDF order; None marks a space or a line end. `hidden` says why one cannot be seen."""
    text = page.get_textpage()
    turn = page.get_rotation() % 360
    name, flags = ctypes.create_string_buffer(256), ctypes.c_int()
    x, y = ctypes.c_double(), ctypes.c_double()
    drawn, found, slanted, places = text_objects(page), [], set(), {}
    edges = {address(obj): cut for obj, *_, cut in drawn}
    types = {address(obj): line[3] - line[1] for obj, ink, line, angle, _ in drawn
             if not angle and not turn and line is not ink}                       # slanted text has no line, only its ink
    codes = [raw.FPDFText_GetUnicode(text, i) for i in range(text.count_chars())]
    for i, char in _characters_of(codes):
        if raw.FPDFText_IsGenerated(text, i) == 1 or (char >= " " and char.isspace()):
            found.append(None)
            continue
        box = text.get_charbox(i, loose=True)
        obj = raw.FPDFText_GetTextObject(text, i)
        is_cut = is_clipped(box, edges.get(address(obj), ()))
        hidden = "clipped" if is_cut else _why_unseen(raw.FPDFText_GetFillColor, (text, i), obj, box)
        raw.FPDFText_GetFontInfo(text, i, name, 256, ctypes.byref(flags))
        # PDFium measures the angle anticlockwise in user space from the reading direction of the glyph matrix.
        exact = math.degrees(raw.FPDFText_GetCharAngle(text, i))
        angle = (round(exact / 90) * 90 + turn) % 360
        is_slanted = abs(exact - round(exact / 90) * 90) > SLANTED      # its box says nothing about its shape
        is_unknown = char == UNKNOWN or raw.FPDFText_HasUnicodeMapError(text, i) == 1 \
            or (char < " " and char not in SOFT_HYPHENS) or ("\ue000" <= char <= "\uf8ff" and ord(char) not in LIGATURES)
        if is_slanted:
            slanted.add(len(found))
        raw.FPDFText_GetCharOrigin(text, i, x, y)
        seen_at, origin = to_view(*box), to_view(x.value, y.value, x.value, y.value)
        drop = abs(_along(seen_at, angle)[2] - _along(origin, angle)[2])
        if height := types.get(address(obj)):
            places[len(found)] = (height, origin[3], to_view(*text.get_charbox(i)))
        ink = None if is_slanted or not (char.isascii() and char.isalnum()) \
            else _ink(to_view(*text.get_charbox(i)), seen_at, origin, angle)
        found.append(Char(char, seen_at, angle, name.value.decode("utf-8", "replace"), raw.FPDFText_GetFontWeight(text, i),
                          is_unknown, hidden, drop, ink))
    found = _on_baselines(found, places)
    seen = [c for c in found if c]
    for boxes, angle, obj in nameless(page, text, drawn, to_view, turn, [c.box for c in seen]):
        hidden = _why_unseen(raw.FPDFPageObj_GetFillColor, (obj,), obj, boxes[0])
        found += [None, *(Char(UNKNOWN, box, angle, NO_FONT, 400, True, hidden) for box in boxes)]
    return without_watermark(_without_unseen(page, found), slanted)


def _on_baselines(found, places):
    """Every font says for itself how high the cell of its letters is, so of two letters side by side one seems smaller, or to
    stand in another line. Here all get the same cell by the size of their type and the line they stand on; a sign that is drawn
    off its line, as "∑" and "√" are in fonts for formulas, gets it around what is drawn.
    `places`: {position: (height of its cell, its baseline, box of its ink)}"""
    out = list(found)
    for i, (height, line, ink) in places.items():
        char, foot = found[i], line + BELOW * height
        if char.unknown or not char.text.isalnum():
            middle = (ink[1] + ink[3]) / 2
            if ink[3] - ink[1] >= TALL * height:
                continue                                # a big bracket
            if ink[3] - ink[1] > LOW * height and not foot - height < middle < foot:
                foot = middle + height / 2
        out[i] = replace(char, box=(char.box[0], foot - height, char.box[2], foot), drop=foot - line)
    return out


def _why_unseen(get_color, of, obj, box):
    if obj and raw.FPDFTextObj_GetTextRenderMode(obj) == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
        return "invisible"
    if max(box[2] - box[0], box[3] - box[1]) < TINY:
        return "tiny"
    red, green, blue, alpha = (ctypes.c_uint() for _ in range(4))
    if get_color(*of, red, green, blue, alpha) \
            and (min(red.value, green.value, blue.value) >= PALE or alpha.value < 255 - PALE):
        return "pale"
    return ""


def _without_unseen(page, found):
    """Letters that leave no trace on the page picture are hidden: outside the page, under a box, in the colour of their
    ground. White letters are fine on a dark ground, but not under other letters, whose ink is not their own."""
    scale = min(2, math.sqrt(MAX_PIXELS / max(1, page.get_width() * page.get_height())))
    picture = np.asarray(page.render(scale=scale).to_pil().convert("RGB"))

    def squares(x0, y0, x1, y1):
        return product(range(int(x0 // SQUARE), int(x1 // SQUARE) + 1), range(int(y0 // SQUARE), int(y1 // SQUARE) + 1))

    dark = defaultdict(set)                             # by the squares of the page they touch
    for c in found:
        if c and not c.hidden:
            for square in squares(*c.box):
                dark[square].add(c.box)

    def has_ink(c):
        x0, y0, x1, y1 = (max(0, round(v * scale)) for v in c.box)
        there = picture[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)]
        return there.size > 0 and int(np.ptp(there, axis=(0, 1)).max()) >= CONTRAST      # in grey, red may equal green

    def is_covered(c):
        x0, y0, x1, y1 = c.box
        across = [min(x1, b[2]) - max(x0, b[0]) for square in squares(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2) for b in dark[square]
                  if b[1] < (y0 + y1) / 2 < b[3]]
        return max(across, default=0) > COVERED * (x1 - x0)

    # Figures can hold whole earlier versions of the page, cut away from view. Only if the picture shows those letters after all
    # were the edges misread.
    cut = [c for c in found if c and c.hidden == "clipped"]
    alone = [c for c in cut if not is_covered(c)]
    is_misread = len(cut) > sum(c is not None for c in found) / 2 and sum(map(has_ink, alone)) > MISREAD * len(alone)
    wrongly = {"pale", "clipped"} if is_misread else {"pale"}
    shown = [replace(c, hidden="") if c and c.hidden in wrongly and has_ink(c) and not is_covered(c) else c for c in found]
    words = (list(word) for is_word, word in groupby(range(len(shown)), lambda i: shown[i] is not None) if is_word)
    empty = {i for word in words if not any(has_ink(shown[i]) for i in word) for i in word if not shown[i].hidden}
    if len(empty) > sum(bool(c and not c.hidden) for c in shown) / 2:      # the picture failed, not the text
        return shown
    return [replace(c, hidden="without a trace") if i in empty else c for i, c in enumerate(shown)]


def _ink(box, cell, origin, angle):
    """What is drawn of a letter: height by width; then, by the size, how far its middle is over the line, and how far it hangs
    below."""
    x0, y0, x1, y1 = box
    along, across = (y1 - y0, x1 - x0) if angle in (90, 270) else (x1 - x0, y1 - y0)
    size = cell[2] - cell[0] if angle in (90, 270) else cell[3] - cell[1]
    if not along or not size:
        return None
    foot = _along(box, angle)[2]
    line = _along(origin, angle)[2]
    low = (foot - line) * (-1 if angle in (90, 180) else 1)
    if low > across / 2:                               # no letter stands under its line: the file mirrors its text
        return None
    return across / along, (across / 2 - low) / size, low / size


def _characters_of(codes):
    """(position, character) for UTF-16 codes: characters beyond the first 65,536 come as two halves. The mathematical
    letters among them become ordinary letters; a half without its partner is unknown."""
    for i, code in enumerate(codes):
        if 0xDC00 <= code < 0xE000 and i and 0xD800 <= codes[i - 1] < 0xDC00:
            continue                                    # the second half, already used
        if 0xD800 <= code < 0xDC00 and i + 1 < len(codes) and 0xDC00 <= codes[i + 1] < 0xE000:
            code = 0x10000 + ((code - 0xD800) << 10) + (codes[i + 1] - 0xDC00)
        char = UNKNOWN if 0xD800 <= code < 0xE000 else chr(code)
        yield i, unicodedata.normalize("NFKC", char) if 0x1D400 <= code <= 0x1D7FF else char


@dataclass(frozen=True)
class Char:
    text: str
    box: tuple
    angle: int
    font: str
    weight: int
    unknown: bool         # the PDF does not say which character this is
    hidden: str           # "", or why a person cannot see it
    drop: float = None    # how far its box hangs below the line it stands on
    ink: tuple = None     # what is drawn of a plain letter or digit: see _ink


def _without_accents(found):
    """TeX sets an accent as a character of its own above its letter: put the two back together."""
    out = list(found)
    for i, accent in enumerate(out):
        if not accent or accent.text not in ACCENTS:
            continue
        beside = range(max(0, i - 2), min(len(out), i + 3))
        for reach in (beside, range(len(out))):                       # some files store the accents of a page behind its words
            shared = {j: _shared_with(accent, out[j]) for j in reach}
            j = max(shared, key=shared.get)
            if shared[j][0] > 0:
                break
        else:
            continue
        plain = {"ı": "i", "ȷ": "j"}.get(out[j].text, out[j].text)
        out[j], out[i] = replace(out[j], text=unicodedata.normalize("NFC", plain + ACCENTS[accent.text])), "drop"
    return [c for c in out if c != "drop"]


def _with_overlines(found, bars):
    """The bar of a mean "x̄" is often a drawn line, which the text does not mention: "x" alone is something else."""
    out = list(found)
    for x0, y0, x1, y1 in bars:
        near = [(i, c, (c.box[3] - c.drop - (y0 + y1) / 2) / _size(c)) for i, c in enumerate(found)
                if c and not c.angle and c.drop is not None and x0 - 1 < (c.box[0] + c.box[2]) / 2 < x1 + 1]
        size = max((_size(c) for _, c, below in near if OVER[0] < below < OVER[1]), default=0)
        under = [(i, c) for i, c, below in near if OVER[0] < below < OVER[1] and _size(c) > 0.9 * size]
        if len(under) != 1 or x1 - x0 > 3 * size or any(-UNDER < below <= 0 for *_, below in near):
            continue
        i, letter = under[0]
        beside = [c for c in found if c and abs(c.box[3] - letter.box[3]) < 0.2 * size
                  and min(abs(c.box[2] - letter.box[0]), abs(c.box[0] - letter.box[2])) < 0.2 * size]
        in_word = any(c.text.isalpha() and _size(c) > 0.9 * size for c in beside)      # an underlined link in the line above
        is_root = any(c and c.text == "√" and abs(c.box[2] - x0) < 0.2 * size for c in found)
        if letter.text.isalpha() and not in_word and not is_root:
            out[i] = replace(letter, text=unicodedata.normalize("NFC", letter.text + "\u0304"))
    return out


def _shared_with(accent, letter):
    """Height and width a letter shares with an accent that stands over it: less height with one of the next line, less width
    with its neighbour."""
    if not isinstance(letter, Char) or not letter.text.isalpha() or letter.text in ACCENTS:       # "ˆ" counts as a letter
        return 0, 0
    a, b = accent.box, letter.box
    across, down = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return (round(down / _size(letter), 1), across) if across > 0.4 * min(a[2] - a[0], b[2] - b[0]) else (0, 0)


def _words(chars):
    words, run, damaged, spaced, last = [], [], 0, True, None
    for char in chars:
        if char is None or (run and _breaks(run[-1], char)):
            if run:
                words.append(_word(run, glued=not spaced))
                spaced = char is None or not _touches(run[-1], char)
                run = []
            if char is None:
                spaced = True
                continue
        if not run and spaced and last and _is_unspaced(last, char):
            spaced = False
        last = char
        damaged += char.unknown
        run.append(char)
    if run:
        words.append(_word(run, glued=not spaced))
    return [w for w in words if w.text], damaged


def _is_unspaced(before, char):
    """A space in the file that has no width on the page: "3.19 -16.08" is printed "3.19-16.08", and "k ⁻³" is one sign.
    Only before the dash of a range and small print: 1,331 such spaces between words of 219 papers were real, as in "A New"."""
    is_range = char.text in RANGE_DASHES and before.text.isdigit()
    return (is_range or _size(char) < SMALL * _size(before)) and _touches(before, char) \
        and _along(char.box, char.angle)[0] - _along(before.box, before.angle)[1] < NO_WIDTH * _size(before)


def _along(box, angle):
    """(start, end, middle across) of a box along the direction its text runs."""
    x0, y0, x1, y1 = box
    return {0: (x0, x1, y1), 90: (y0, y1, x0), 180: (-x1, -x0, y0), 270: (-y1, -y0, x1)}[angle]


def _breaks(before, after):
    if before.angle != after.angle:
        return True
    size_a, size_b = _size(before), _size(after)
    if abs(size_a - size_b) > 0.12 * max(size_a, size_b):
        return True                                   # a superscript or subscript is its own word, glued
    _, end, base_a = _along(before.box, before.angle)
    start, _, base_b = _along(after.box, after.angle)
    size = max(size_a, size_b)
    return abs(base_a - base_b) > 0.15 * size or not -LIGATURE * size < start - end < WORD_GAP * size


def _touches(before, after):
    """True for a superscript or a font change with no space in between."""
    if before.angle != after.angle:
        return False
    _, end, base_a = _along(before.box, before.angle)
    start, _, base_b = _along(after.box, after.angle)
    size = max(_size(before), _size(after))
    return abs(base_a - base_b) < 0.7 * size and -LIGATURE * size < start - end < WORD_GAP * size


def _size(char):
    x0, y0, x1, y1 = char.box
    return x1 - x0 if char.angle in (90, 270) else y1 - y0


def _word(run, glued):
    boxes = [c.box for c in run]
    font = Counter(c.font for c in run).most_common(1)[0][0]
    text = "".join(c.text for c in run).translate(LIGATURES)
    for mark in SOFT_HYPHENS:
        text = text.replace(mark, "\u00ad")
    return Word(text, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes),
                       max(b[3] for b in boxes)), _size(run[0]), run[0].angle,
                max(c.weight for c in run) >= 600 or bool(BOLD_NAME.search(font)), bool(ITALIC_NAME.search(font)), glued,
                run[0].drop)


def _is_hidden(page):
    """True when most of the text is drawn invisibly."""
    text = page.get_textpage()
    sample = range(0, text.count_chars(), max(1, text.count_chars() // 40))
    modes = [raw.FPDFTextObj_GetTextRenderMode(obj) for i in sample if (obj := raw.FPDFText_GetTextObject(text, i))]
    return bool(modes) and sum(mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE for mode in modes) > len(modes) / 2


def turned(page):
    """The page turned so that most of its text reads normally: papers print wide tables sideways."""
    angles = Counter(w.angle for w in page.words for _ in w.text)
    angle = angles.most_common(1)[0][0] if angles else 0
    if not angle:
        return page
    words = tuple(upright(page.words, angle, page.width, page.height))
    sideways = angle in (90, 270)
    return replace(page, words=words, bars=(), turn=angle, width=page.height if sideways else page.width,
                   height=page.width if sideways else page.height)


def upright(words, angle, width, height):
    """The same words as if the page were turned until text running at `angle` reads normally."""
    if not angle:
        return list(words)
    moved = []
    for word in words:
        x0, y0, x1, y1 = word.box
        box = {90: (y0, width - x1, y1, width - x0), 180: (width - x1, height - y1, width - x0, height - y0),
               270: (height - y1, x0, height - y0, x1)}[angle]
        moved.append(replace(word, box=box, angle=(word.angle - angle) % 360))
    return moved
