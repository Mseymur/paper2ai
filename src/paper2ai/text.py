"""Prose, rebuilt from the PDF's own characters: lines, words split over lines, superscripts, paragraphs."""
import re
import unicodedata
from collections import Counter
from statistics import median

from . import pdf

HYPHENS = "-\u00ad\u2010"
# "s−¹": the minus is stored with the unit and printed with the number. Behind capitals, "HIV−³", the number is a note.
SMALL = 0.86             # a word smaller than this share of its line is a superscript or subscript
SAME_LINE = 0.035        # of the font size: letters whose feet are closer than this are neither raised nor lowered
INITIAL = 1.7            # of the usual size: a drop capital
STRAY = 0.1              # of a line's characters: larger ones than this share do not set the line's size
CUT_DOI = re.compile(r"(?:\b10\.\d{4,9}/(?:\S*[-/_])?|\bdoi\W{0,2}(?:\S*/)?10\.)$", re.I)        # no DOI ends like this
OPEN_DOI = re.compile(r"\b10\.\d{4,9}/\S*\.$")                                                 # here perhaps the sentence ends
REST_OF_DOI = re.compile(r"(?!\d{1,4}\W*(?:\s|$))(?!\S*:)(?=\S*\d)[a-z\d]\S{4}")             # "04.026", not "12. Smith"
LONE_LABEL = re.compile(r"[^\W\d]+\.? ?[A-Z]?\.?(\d[\d.]*|[IVX]+)[A-Za-z]?[.:]?")
LIST_MARK = re.compile(r"(\d{1,2}|[a-z]|[ivx]+)\)\s", re.I)      # the "a)" of a list
SENTENCE_END = re.compile(r"[.!?:;。！？][\"'”’)\]]*(<sup>[^<]*</sup>)?$")
NEXT_SENTENCE = re.compile(r"(?<=[.!?])((?:</?su[bp]>|[\d,\s–-]*</sup>|[\"”’)\]])*) +(?=[\"“(\[]?[A-Z])")
SHORTENED = re.compile(r"(?:\b(?:et al|e\.g|i\.e|cf|vs|figs?|eqs?|secs?|tabs?|refs?|nos?|vol|pp?|approx|resp|dr|mrs?|ms|prof|st"
                       r"|inc|ltd|corp|ca|eds?)|\b[A-Z])\.\s*$", re.I)
LIST_NUMBER = re.compile(r"(?:^|[.!?:;] )\(?(?:\d{1,2}|[a-z])[.)]$")
UNSAFE_TAG = re.compile(r"<(?=[a-z/!?])(?!/?(?:su[bp]|table|thead|tbody|tfoot|caption|t[rdh]|br|b|i|em|strong)"
                        r"(?:\s+(?:row|col)span=[\"']?\d+[\"']?)*\s*/?>)", re.I)
TOUCHING = 0.02          # of the font size
TOUCHING_SMALL = 0.13    # of the font size: before and behind small print; a space is 0.2 or more
LEADER = re.compile(r"\s*(?:\.\s*){5,}")      # the dots between a chapter and its page number
WORD = re.compile(r"[^\W\d_]+(?:[-‐][^\W\d_]+)*")


def dominant_angle(words):
    return Counter(w.angle for w in words for _ in w.text).most_common(1)[0][0] if words else 0


def lines(words):
    """Words grouped into printed lines, top to bottom, each line left to right."""
    if not words:
        return []
    full = median(w.size for w in words for _ in w.text)
    roots = {id(w): behind for w in words if w.text == "√" and (behind := _covered(w, words))}
    hanging, words = [w for w in words if id(w) in roots], [w for w in words if id(w) not in roots]
    initials = [w for w in words if w.size > INITIAL * full and len(w.text) < 4]
    big = [w for w in words if w.size >= SMALL * full and w not in initials]
    rows = []
    for word in sorted(big, key=lambda w: w.cy):
        if rows and abs(word.cy - rows[-1][-1].cy) < 0.45 * word.size:
            rows[-1] = [*rows[-1], word]
        else:
            rows.append([word])
    letters = [*rows]                                   # not the small print: "+0.1" above "−0.2" says nothing about its line
    for word in (w for w in words if w.size < SMALL * full):
        near = max(range(len(letters)), key=lambda i: _shared(word, letters[i]), default=None)
        if near is not None and _shared(word, letters[near]) > 0:
            rows[near] = [*rows[near], word]
        else:
            rows.append([word])
    for word in initials:                               # a drop capital belongs to the first line it stands beside
        beside = [i for i, row in enumerate(rows) if word.box[1] - 0.3 * full < row[0].cy < word.box[3]]
        if beside:
            first = min(beside, key=lambda i: rows[i][0].cy)
            rows[first] = [*rows[first], word]
        else:
            rows.append([word])
    rows.sort(key=lambda row: median(w.cy for w in row))
    rows = [[*row, *(root for root in hanging if any(w is roots[id(root)] for w in row))] for row in rows]
    return [sorted(row, key=lambda w: w.box[0]) for row in rows]


def _covered(root, words):
    """The word right behind a root sign. The sign hangs down from its own line, so its middle often lies in the line above."""
    def height(w):
        return min(root.box[3], w.box[3]) - max(root.box[1], w.box[1])

    behind = [w for w in words if w.text != "√" and abs(w.box[0] - root.box[2]) < 0.2 * root.size and height(w) > 0]
    return max(behind, key=height, default=None)


def _shared(word, row):
    """Height the word has in common with the words of the row next to it."""
    near = min(row, key=lambda w: max(w.box[0] - word.box[2], word.box[0] - w.box[2], 0))
    return min(word.box[3], near.box[3]) - max(word.box[1], near.box[1])


def defused(value):
    """Words of a paper, or of an AI, that cannot act as HTML or load a picture. The marks of tables and small print stay."""
    return UNSAFE_TAG.sub("&lt;", value).replace("![", "!\\[")


def fenced(value):
    """A block to be shown letter by letter, whatever it holds."""
    fence = "`" * max(3, 1 + max(map(len, re.findall("`+", value)), default=0))
    return f"{fence}\n{value}\n{fence}"


def line_text(row, marks=True):
    """One printed line as text. Raised and lowered small print becomes <sup> and <sub>."""
    if not row:
        return ""
    letters = [w for w in row if w.text not in ("−", "√")] or row      # the font of these often says a wrong size
    full = full_size(letters)
    main = [w for w in letters if w.size >= SMALL * full]
    out, before, shift_before = "", None, ""
    for word in row:
        shift = _shift(word, main, full) if marks else ""
        text = word.text
        if before is not None and not _joined(before, word):
            out += " "
            shift_before = ""
        if not shift and shift_before and word.size < SMALL * min(full, before.size) and _joined(before, word):
            shift = shift_before                        # a power of an index: "L²" stands low, its "2" about on the line
        if shift and shift == shift_before:
            out = out.removesuffix(f"</{shift}>") + f"{text}</{shift}>"
        elif shift:
            out += f"<{shift}>{text}</{shift}>"
        else:
            out += text
        before, shift_before = word, shift
    return out


def full_size(row):
    """Size of the line's ordinary letters: the largest size that is more than a stray symbol."""
    total, seen = sum(len(w.text) for w in row), 0
    for word in sorted(row, key=lambda w: -w.size):
        seen += len(word.text)
        if seen > STRAY * total:
            return word.size
    return row[0].size


def _shift(word, main, full):
    if word.size >= SMALL * full or not main or not word.text.strip(HYPHENS):
        return ""
    near = min(main, key=lambda w: max(w.box[0] - word.box[2], word.box[0] - w.box[2], 0))
    if word.drop is not None and near.drop is not None \
            and not (word.text[0].isdigit() and near.text[-1].isdigit()) \
            and abs(word.box[3] - word.drop - near.box[3] + near.drop) < SAME_LINE * near.size:
        return ""                                       # only a font with a lower box; of two numbers, the place tells
    offset = (word.cy - near.cy) / near.size
    return "sup" if offset < -0.08 else "sub" if offset > 0.08 else ""


def _joined(before, word):
    gap = word.box[0] - before.box[2]
    if before.size > INITIAL * word.size and before.text.isalpha() and len(before.text) == 1 and word.text[0].islower():
        return gap < 0.5 * word.size
    size = max(word.size, before.size)
    if word.glued:
        return gap < pdf.WORD_GAP * size
    is_behind_fraction = "/" in before.text and word.size >= SMALL * size and word.text[0].isalnum()       # "1/2 X" is not 1/(2X)
    is_small_print = min(word.size, before.size) < SMALL * size and not is_behind_fraction
    is_one_number = before.text[-1].isdigit() and word.text[0].isdigit() and abs(before.cy - word.cy) < 0.1 * size
    is_close = is_one_number or before.text == "√"
    return gap < TOUCHING_SMALL * size and is_small_print or abs(gap) < TOUCHING * size and is_close \
        or gap < TOUCHING * size and _is_wide(before.text[-1], word.text[0])


def _is_wide(a, b):
    """Chinese, Japanese and Korean characters are written without spaces."""
    return all(unicodedata.east_asian_width(c) in "WF" and not "\uac00" <= c <= "\ud7a3" for c in (a, b))


def vocabulary(pages):
    """Words the document itself uses in the middle of a line: they tell a real hyphen from a line break."""
    found = Counter()
    for page in pages:
        for before, word in zip((None, *page.words), page.words):
            is_piece = before is None or word.text[-1] in HYPHENS or (before.text[-1] in HYPHENS and len(before.text) > 1)
            if not is_piece:
                found.update(m.group().lower().replace("‐", "-") for m in WORD.finditer(word.text))
    return found



def sentences(line):
    """One sentence on each line: a search then returns the sentence, not the whole paragraph. On the page it looks the same."""
    if line.startswith(("- ", "|", ">", "`")):
        return line
    parts, last = [], 0
    for end in NEXT_SENTENCE.finditer(line):
        if LIST_NUMBER.search(line[last:end.start()]):                  # "1." belongs to what follows
            continue
        if not SHORTENED.search(line, last, end.start()) and line.count("$", 0, end.start()) % 2 == 0:
            parts.append(line[last:end.end(1)])
            last = end.end()
    return "\n".join([*parts, line[last:]])


def join(first, second, vocabulary):
    """Join two pieces of running text that a line, column or page break separated."""
    if not first or not second:
        return first or second
    if first[-1] == "–" and first[-2:-1].isdigit() and second[0].isdigit():
        return first + second
    if CUT_DOI.search(first) or (OPEN_DOI.search(first) and REST_OF_DOI.match(second)):
        return first + second
    if first[-1] not in HYPHENS or len(first) < 2 or first[-2].isspace():
        return first + ("" if _is_wide(first[-1], second[0]) else " ") + second
    left = re.search(r"([^\W\d_]+(?:-[^\W\d_]+)*)$", first[:-1])
    right = re.match(r"[^\W\d_]+", second)
    if not left or not right:
        return first[:-1] + "-" + second
    a, b = left.group(1).lower(), right.group().lower()
    if vocabulary[a + b] and vocabulary[a + b] >= vocabulary[f"{a}-{b}"]:
        return first[:-1] + second
    is_acronym = len(a) > 1 and left.group(1).isupper() and right.group().islower()
    is_participle = vocabulary[a] and len(a) > 3 and len(b) > 4 and b.endswith("ed")          # "reality-enabled"
    is_compound = vocabulary[f"{a}-{b}"] or right.group()[0].isupper() or "-" in a or (vocabulary[a] and vocabulary[b]) \
        or is_acronym or is_participle
    return first[:-1] + ("-" if is_compound else "") + second


def paragraph(words, vocabulary):
    out = ""
    for row in lines(words):
        out = join(out, line_text(row), vocabulary)
    return tidy(out)


def verbatim(words):
    """Lines kept as printed, with their indentation: for algorithms, code and contents pages."""
    rows = lines(words)
    if not rows:
        return ""
    left = min(row[0].box[0] for row in rows)
    width = median((w.box[2] - w.box[0]) / len(w.text) for w in words)
    return "\n".join(" " * min(40, round((row[0].box[0] - left) / width)) + LEADER.sub(" ... ", line_text(row, marks=False))
                     for row in rows)


def tidy(text):
    """Soft hyphens left inside a line are invisible in print, so they go; at its end they are seen. Spaces are made single."""
    return re.sub(r"\s+", " ", re.sub("\u00ad+$", "-", text.rstrip()).replace("\u00ad", "")).strip()


def is_unfinished(text):
    """A lone label such as "TABLE 1" is complete as it stands."""
    return bool(text) and not SENTENCE_END.search(text) and not LONE_LABEL.fullmatch(text)


def closes(first, second):
    """`first` leaves a bracket open and `second` closes it: "(Gentner &" and "Medina, 1997)". The "2)" that begins a
    list item closes nothing, and "(0, 1]" is an interval."""
    return bool(re.search(r"\([^()\[\]]*$", first)) and ")" in second.partition("(")[0] and not LIST_MARK.match(second)


def continues(text):
    """It starts in the middle of a sentence. The "a)" of a list does not."""
    if LIST_MARK.match(text):
        return False
    first = text.lstrip("(\"'“‘")[:1]
    return bool(first) and first.islower()
