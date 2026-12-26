"""The text objects a page is drawn from. They show what PDFium's list of characters does not: text that is cut away from
view, and letters that are drawn but have no name in the PDF."""
import ctypes
import math
from bisect import bisect_left, bisect_right

from pypdfium2 import raw

IDENTITY = (1, 0, 0, 1, 0, 0)
ASCENT, DESCENT = 0.7, -0.2      # of the cell most fonts give a letter, as parts of the font size
WIDTH = 0.67                     # of the line's height: a usual letter
SPECK = 0.05                     # of the line's height: less ink than this is no letter, though a minus is not much more
TALL = 1.8                       # of the line's height: ink beyond this is a big bracket or an odd font
COVERED = 0.6                    # of its width: text drawn a second time to look bold
THIN, SHORT = 1.3, (2, 150)      # points: a fraction's line
UNSEEN_MODES = {raw.FPDF_TEXTRENDERMODE_INVISIBLE, raw.FPDF_TEXTRENDERMODE_CLIP}


def text_objects(page):
    """Every text object of a page as (object, box of its ink, box of its line of type, angle, edges that cut it off)."""
    return list(_text_objects(page.raw, raw.FPDFPage_CountObjects, raw.FPDFPage_GetObject, IDENTITY, []))


def short_lines(page, to_view):
    """Boxes of the short level lines drawn on a page, from top to bottom."""
    found, edges = [], [ctypes.c_float() for _ in range(4)]
    for i in range(raw.FPDFPage_CountObjects(page.raw)):
        obj = raw.FPDFPage_GetObject(page.raw, i)
        if raw.FPDFPageObj_GetType(obj) == raw.FPDF_PAGEOBJ_PATH and raw.FPDFPageObj_GetBounds(obj, *edges):
            box = to_view(*(edge.value for edge in edges))
            if box[3] - box[1] < THIN and SHORT[0] < box[2] - box[0] < SHORT[1]:
                found.append(box)
    return tuple(sorted(found, key=lambda box: box[1]))


def nameless(page, text, drawn, to_view, turn, known):
    """(boxes, angle, text object) of letters that are drawn but have no name: PDFium leaves these out without a word, or
    calls them a space, as with the formula letters of some Word files. How many letters an object holds is judged by its
    width. `drawn` are the page's text objects, `known` the boxes of the characters that do have a name."""
    named = {address(raw.FPDFText_GetTextObject(text, i)) for i in range(text.count_chars())
             if not chr(raw.FPDFText_GetUnicode(text, i)).isspace()}
    known = sorted(known, key=lambda box: box[1])
    tops, tallest = [box[1] for box in known], max((box[3] - box[1] for box in known), default=0)
    width, height = page.get_size()
    out = []
    for obj, ink, line, angle, edges in drawn:
        if address(obj) in named or raw.FPDFTextObj_GetTextRenderMode(obj) in UNSEEN_MODES or _has_other_text(obj) \
                or is_clipped(ink, edges):
            continue
        angle = (angle + turn) % 360
        ink, line = to_view(*ink), to_view(*line)
        is_on_page = ink[2] > 0 and ink[3] > 0 and ink[0] < width and ink[1] < height
        across = 0 if angle in (90, 270) else 1
        size = line[across + 2] - line[across]
        if not is_on_page or min(ink[2] - ink[0], ink[3] - ink[1]) <= SPECK * size:
            continue
        near = known[bisect_left(tops, ink[1] - tallest):bisect_right(tops, ink[3])]
        if not _is_covered(ink, near):
            letters = _letters(ink, line, across)
            out.append((letters[::-1] if angle in (180, 270) else letters, angle, obj))        # in the order they are read
    return out


def _is_covered(ink, known):
    level = [k for k in known if k[1] < ink[3] and ink[1] < k[3]]
    middle = (ink[0] + ink[2]) / 2
    return any(k[0] - 1 < middle < k[2] + 1 for k in level) \
        or sum(max(0, min(k[2], ink[2]) - max(k[0], ink[0])) for k in level) > COVERED * (ink[2] - ink[0])


def _letters(ink, line, across):
    """The boxes of the letters that share this ink, as high as their line of type."""
    along = 1 - across
    low, high = line[across], line[across + 2]
    if ink[across + 2] - ink[across] > TALL * (high - low):
        low, high = ink[across], ink[across + 2]
    elif not low < (middle := (ink[across] + ink[across + 2]) / 2) < high:       # big brackets hang below their line
        low, high = middle - (high - low) / 2, middle + (high - low) / 2
    count = max(1, round((ink[along + 2] - ink[along]) / (WIDTH * (high - low))))
    step = (ink[along + 2] - ink[along]) / count
    starts = [ink[along] + i * step for i in range(count)]
    return [(s, low, s + step, high) if along == 0 else (low, s, high, s + step) for s in starts]


def _has_other_text(obj):
    """The PDF gives the text of a group of objects once, for all of them."""
    marks = (raw.FPDFPageObj_GetMark(obj, i) for i in range(raw.FPDFPageObj_CountMarks(obj)))
    return any(raw.FPDFPageObjMark_GetParamValueType(mark, b"ActualText") != raw.FPDF_OBJECT_UNKNOWN for mark in marks)


def address(obj):
    return ctypes.cast(obj, ctypes.c_void_p).value


def _text_objects(parent, count, get, outer, frame):
    """As `text_objects`, also of those inside nested forms, whose boxes and edges are written in the form's own coordinates.
    `frame`: the edges that cut off the form as a whole, and so everything in it."""
    for i in range(count(parent)):
        obj, own = get(parent, i), raw.FS_MATRIX()
        kind = raw.FPDFPageObj_GetType(obj)
        if kind not in (raw.FPDF_PAGEOBJ_FORM, raw.FPDF_PAGEOBJ_TEXT) or not raw.FPDFPageObj_GetMatrix(obj, own):
            continue
        matrix = _combined((own.a, own.b, own.c, own.d, own.e, own.f), outer)
        edges = [*frame, *(_moved(edge, outer) for edge in _clip_boxes(obj))]
        if kind == raw.FPDF_PAGEOBJ_FORM:
            yield from _text_objects(obj, raw.FPDFFormObj_CountObjects, raw.FPDFFormObj_GetObject, matrix, edges)
            continue
        sides, size = [ctypes.c_float() for _ in range(4)], ctypes.c_float()
        if raw.FPDFPageObj_GetBounds(obj, *sides) and raw.FPDFTextObj_GetFontSize(obj, size):
            ink = _moved([s.value for s in sides], outer)
            angle = round(math.degrees(math.atan2(matrix[2], matrix[0])) / 90) * 90 % 360      # as FPDFText_GetCharAngle
            is_level = abs(matrix[1]) < 0.01 * abs(matrix[0]) and matrix[3] > 0
            height, base = size.value * matrix[3], matrix[5]
            line = (ink[0], base + DESCENT * height, ink[2], base + ASCENT * height) if is_level else ink
            yield obj, ink, line, angle, edges


def _moved(box, matrix):
    x0, y0, x1, y1 = box
    a, b, c, d, e, f = matrix
    xs, ys = zip(*[(a * x + c * y + e, b * x + d * y + f) for x in (x0, x1) for y in (y0, y1)])
    return min(xs), min(ys), max(xs), max(ys)


def _combined(m, n):
    """The matrix that applies `m` first, then `n`."""
    return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
            m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5])


def is_clipped(box, edges):
    """Text can sit in a PDF yet be cut away from view: leftovers of an earlier version under a figure or table."""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return any(not (x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1) for x0, y0, x1, y1 in edges)


def _clip_boxes(obj):
    clip = raw.FPDFPageObj_GetClipPath(obj)
    boxes, x, y = [], ctypes.c_float(), ctypes.c_float()
    for path in range(max(0, raw.FPDFClipPath_CountPaths(clip)) if clip else 0):
        points = []
        for step in range(raw.FPDFClipPath_CountPathSegments(clip, path)):
            raw.FPDFPathSegment_GetPoint(raw.FPDFClipPath_GetPathSegment(clip, path, step), x, y)
            points.append((x.value, y.value))
        if points:
            xs, ys = zip(*points)
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
    return boxes
