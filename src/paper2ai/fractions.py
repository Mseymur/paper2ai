"""Small fractions inside a sentence. The PDF's text holds a "1" above and a "2" below the line, and nothing says that they belong
together, so "½" would come out as a "1" here and a "2" in the next line. The line between them is drawn: it says so."""
import re
from dataclasses import replace

from .text import SMALL, full_size, line_text, lines

FITS = 0.3               # of the text height: the line is as wide as the wider of the two parts, and both stand over its middle
REACH = 0.7              # of the text height: from the line to the part above or below it
LEVEL = 0.35             # of the text height: the line stands at the middle of the words beside it
TINY = 0.6               # of the text height: the parts of a fraction that itself stands in a power or an index
RAISED = 0.7             # of the text height: the size of such a fraction as a whole, and how far off the middle it may stand
BESIDE = 6               # text heights: how far off these words may be
ONE = re.compile(r"\d+(?:\.\d+)?|[^\W\d_][^\W_]*|[^\W_]*[^\W\d_](?:<su[bp]>[^<]*</su[bp]>)+")            # needs no brackets


def written_out(words, bars):
    """The words with each drawn fraction as one word: "1/2", "(a + b)/(2c)". What is not clear stays as it is."""
    if not words or not bars:
        return words
    full = full_size(words)
    for bar in bars:
        above, below = _part(words, bar, full, -1), _part(words, bar, full, 1)
        if not above or not below or not _is_fraction(bar, above, below, full) or _is_more(words, bar, above, below):
            continue
        is_tiny = max(w.size for w in (*above, *below)) < TINY * full
        if _is_in_a_line(bar, words, full, RAISED if is_tiny else LEVEL):
            y, gone = (bar[1] + bar[3]) / 2, {id(w) for w in (*above, *below)}
            size = RAISED * full if is_tiny else full
            whole = replace(above[0], text=f"{_written(above)}/{_written(below)}", size=size, glued=is_tiny and above[0].glued,
                            drop=None, box=(bar[0], y - size / 2, bar[2], y + size / 2))
            words = [*(_apart(w, whole) for w in words if id(w) not in gone), whole]
    return words


def _apart(word, fraction):
    """The word, with a space before it if it stands right behind the fraction: "1/2 X" is not "1/2X", one over two X."""
    is_next = abs(word.box[0] - fraction.box[2]) < LEVEL * fraction.size and abs(word.cy - fraction.cy) < LEVEL * fraction.size
    return replace(word, glued=False) if word.glued and is_next and word.text[0].isalnum() else word


def _part(words, bar, full, side):
    """The small words right above (-1) or below (1) the line, or nothing if one of them is not small."""
    found = [w for w in words if _is_over(bar, w) and 0 < side * (w.cy - (bar[1] + bar[3]) / 2) < REACH * full]
    return found if all(w.size < SMALL * full for w in found) else []


def _is_over(bar, word):
    return bar[0] - 1 <= word.cx <= bar[2] + 1


def _is_more(words, bar, above, below):
    """An index or a prime that belongs to a part, but stands too far off to be taken with it."""
    least = min(w.size for w in (*above, *below))
    parts = {id(w) for w in (*above, *below)}
    return any(_is_over(bar, w) and id(w) not in parts and w.size <= least
               and any(min(w.box[3], p.box[3]) > max(w.box[1], p.box[1]) for p in (*above, *below)) for w in words)


def _is_fraction(bar, above, below, full):
    ends = [(min(w.box[0] for w in part), max(w.box[2] for w in part)) for part in (above, below)]
    width, middle = bar[2] - bar[0], (bar[0] + bar[2]) / 2
    return abs(max(b - a for a, b in ends) - width) < FITS * full \
        and all(abs((a + b) / 2 - middle) < FITS * full for a, b in ends)


def _is_in_a_line(bar, words, full, reach):
    y = (bar[1] + bar[3]) / 2
    return any(w.size >= SMALL * full and abs(w.cy - y) < reach * full
               and max(bar[0] - w.box[2], w.box[0] - bar[2]) < BESIDE * full for w in words)


def _written(part):
    value = " ".join(line_text(row) for row in lines(part))
    return value if ONE.fullmatch(value) else f"({value})"
