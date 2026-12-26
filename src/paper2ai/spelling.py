"""Who spells a table's cell: the AI that sees the page, or the PDF's own characters. The AI's text stays unless the PDF's says
something else. It sees what is one word and what is raised; the PDF only has sizes and places."""
import re
import unicodedata
from collections import Counter

from . import tables

DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹣－\u00ad"), "-")
SAME_LOOK = str.maketrans({"µ": "μ", "∗": "*", "⁎": "*", "·": ".", "⋅": ".", "•": ".", "∙": ".", "’": "'", "‘": "'",
                           "“": '"', "”": '"', "`": "'", "×": "x", "∑": "Σ",
                           "ı": "i", "∆": "Δ", "Ω": "Ω", "′": "'", "~": "∼", "_": "", "^": "",
                           "◦": "°", "∘": "°"} | dict.fromkeys(map(chr, range(0xfe00, 0xfe10)), ""))     # last: unseen marks
JUST_LOOKS = {sign: like for sign, like in SAME_LOOK.items() if chr(sign) not in "·⋅•∙ı^"} \
    | {ord("″"): "''", ord("ℎ"): "h"}                          # the signs left out change a value or a name
SMALL_PRINT = re.compile(r"<(su[pb])>[^<]*</\1>")
# behind a letter; at the start of a word only with a digit or sign, "<sup>13</sup>C": the PDF often lowers the β of "βₘ" too
CLEAN_SMALL_PRINT = re.compile(r"(?:(?<=[\w)\]>])|(?:^|(?<=[\w)\]>] ))(?=<su[pb]>[\d−+*†‡§]))"
                               r"<(su[pb])>[^<()\[\]]*[\w−+*†‡§][^<()\[\]]*</\1>")
SIGNED = re.compile(r"-\s*(\d+)")
POWER = re.compile(r"\d<su[pb]>[-−–]?\d")


def says_more(exact, seen, pieces):
    """Whether the PDF's text of a cell says something that the AI's does not: another letter, digit, gap or dash, or small print
    that the AI wrote flat. `pieces` are the printed words of the cell."""
    if letters(exact) != letters(seen) or exact.count("_") > seen.count("_") or splits_a_number(seen, [exact, *pieces]):
        return True
    (numbers, powers), (read, powers_read) = marks(exact), marks(seen)
    if Counter(numbers) != Counter(read) or not SMALL_PRINT.search(seen) and numbers != read or _signed(exact) - _signed(seen):
        return True
    is_clean = len(_small(exact)) == len(CLEAN_SMALL_PRINT.findall(exact))
    is_more = _count_small(exact) > _count_small(seen)
    return "<br>" not in seen and is_more and (powers > powers_read or is_clean)


def marks(value):
    """What of a cell may never differ: its digits, the gaps between them, dashes and powers."""
    return re.sub(r"[^0-9 -]", "", with_small_marks(re.sub(r"(?<=\w)\s+(?=<su[pb]>)", "", value))), len(POWER.findall(value))


def _small(value):
    return [tables.plain(m[0]) for m in SMALL_PRINT.finditer(value)]


def _count_small(value):
    """Characters in small print. An AI can put small print into small print, "3d<sub>z<sup>2</sup></sub>"; the PDF's
    text cannot."""
    depth, count = 0, 0
    for part in re.split(r"(</?su[pb]>)", value):
        if part.startswith(("<sup>", "<sub>")):
            depth += 1
        elif part.startswith("</su"):
            depth -= 1
        elif depth > 0:
            count += len("".join(part.split()))
    return count


def _signed(value):
    """Numbers with a minus of their own: "s<sup>−1</sup>" has one, "Γ<sup>−</sup><sub>2</sub>" has none."""
    return Counter(SIGNED.findall(re.sub(r"</?su[pb]>", "|", value).translate(DASHES)))


def dashes(value):
    return tables.plain(value).translate(DASHES).count("-")


def letters(value):
    """The characters of a cell without gaps and dashes, except for what only looks different: "∆" and "Δ", "’" and "'"."""
    return re.sub(r"[\s-]", "", unicodedata.normalize("NFC", tables.plain(value)).translate(DASHES).translate(JUST_LOOKS))


def splits_a_number(value, printed):
    """The AI raised or lowered the end of a number that is printed in one piece: 0.472 is not 0.47 with a note 2."""
    return any(re.search(rf"(?<!\d){re.escape(a + b)}(?!\d)", some)
               for a, b in re.findall(r"([\d.,]*\d)<su[pb]>(\d+)", value) for some in printed)


def with_small_marks(value):
    """What `normal` leaves out although it can change a number: the dash of "12-15" or "10-5", the gap of "12 34"."""
    value = " ".join(tables.plain(value).translate(DASHES).split())
    value = re.sub(r"(?<=[^\W\d])[-_ ]+(?=[^\W\d])", "", value)
    return re.sub(r"(?<!\d) | (?!\d)|_", "", value)
