"""Check a table an AI read against the words and positions in the PDF itself.

The AI sees a picture. The PDF's text layer is a second, independent source: it knows every printed word and where it
stands, but not which cells exist. A table passes when every printed word is in exactly one cell, no cell holds
anything that is not printed, and the words of each cell stand where that row and column stand.
"""
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from functools import lru_cache
from itertools import combinations
from operator import attrgetter
from statistics import median

from . import asdrawn, merged, pdf, spelling, tables, text
from .spelling import DASHES, POWER, SAME_LOOK

DESCRIBED = re.compile(r"\[[^\[\]\d]*\]")          # numbers in brackets are data, such as a confidence interval
OPENING = "([{,;:=<>≤≥~±/"                       # a dash after one of these, before a number, is a minus
MINUS = "~"
UNDER = re.compile(r"(?=<su([pb])>[^<]*</su\1>\s*<su(?!\1)[pb]>)|(?<=</sup>)\s*(?=<sub>)|(?<=</sub>)\s*(?=<sup>)")
TOUCHING = 0.05          # of the text height: "100" and "-500" this close are a range, not a minus
MAX_REPORTED = 12
PHRASE_GAP = 0.6          # of the text height: a wider gap may be the gap between two columns
OFF_CENTRE = 0.25        # of the width of the spanned columns
RULE = re.compile(r"[|¦:]|(?=.*[-=|¦])[-=|+:¦]{3,}")     # typewriter tables draw their lines with characters; "+++" is a grade
LEADERS = re.compile(r"\s*(?:[-=]{3,}|\.{4,})")          # typed lines, and dots that lead to the next column
DRAWN = re.compile(r"(?=\+*[-=.|¦])[-=.|+¦]{3,}|(?<!\w)[|¦:]|[|¦:](?!\w)")      # lines and dot leaders typed around a value
CUT_RANGE = re.compile(r"(?<=\d) (?=[-−–]\d)")        # "100 -500", stored in two pieces, is printed "100-500"
JOINED = re.compile("(ff[il]|f[fil]|qu)")
INDIAN = re.compile(r"(?!\d)[\u0900-\u0dff]")     # scripts whose letters a PDF often stores in a wrong order or changed
HALFWAY = 0.5            # of the text height
IN_LINE = 0.25           # of the text height: a dash this close to the middle of a row stands in it
MEANT = set("<>≤≥=≠±+*†‡§") | {MINUS}      # signs that say something: no other sign can stand for them
REGULAR = 3              # times: a sign that a PDF calls by another name
CELL_GAP = 1.5           # of the text height: running text never has gaps this wide, neighbouring cells do


@dataclass(frozen=True)
class Verdict:
    table: tables.Table   # both sources agree on every letter, digit and sign
    missing: tuple        # printed words that are in no cell
    invented: tuple       # (row, col, text) that no printed word accounts for
    misplaced: tuple      # (row, col, text, reason): stands elsewhere, or reads otherwise in the PDF
    hints: tuple          # the same, for what words and lines only suggest: the AI looks again, and then its answer stands
    above: tuple          # printed lines that stand above or below the table itself: captions and notes
    below: tuple
    trusted: tuple        # cells that only the AI could read in full: the PDF's own text is unclear there
    described: tuple      # what the AI put in [brackets] for a mark that is not text
    renamed: tuple        # (what the PDF calls a sign, what the AI sees there), all through this table
    words: int            # how many printed words were compared

    @property
    def ok(self):
        return self.words > 0 and not (self.faults or self.hints)

    @property
    def faults(self):
        return len(self.missing) + len(self.invented) + len(self.misplaced)

    def feedback(self, limit=None):
        """What is wrong, in words the AI can act on; at most `limit` faults of each kind."""
        parts = []
        if self.missing:
            parts.append("Printed in the table but missing from your cells: "
                         + ", ".join(repr(w) for w in self.missing[:limit]))
        parts += [f"Row {r + 1}, column {c + 1}: {t!r} is not printed there" for r, c, t in self.invented[:limit]]
        parts += [f"Row {r + 1}, column {c + 1}: {t!r} {why}" for r, c, t, why in (*self.misplaced[:limit], *self.hints)]
        return "\n".join(parts)


@lru_cache(maxsize=100_000)
def normal(value, before=""):
    """Text reduced to what must agree: letters, digits, signs. A hyphen inside words or ranges is typography; a minus
    in front of a number is data and stays."""
    value = unicodedata.normalize("NFKC", value).translate(DASHES).translate(SAME_LOOK)
    value = LEADERS.sub("", value)
    value = re.sub(r"(?<!\w)-\s*\.\s+(?=\d)", "-.", value)
    value = re.sub(rf"(^|[{re.escape(OPENING)}]\s*)-\s+(?=\.?\d)", r"\1-", value)
    out = []
    for i, char in enumerate(value):
        previous = value[i - 1] if i else before
        if char == "-":
            is_number = re.match(r"\.?\d", value[i + 1:])
            is_minus = is_number and not (previous.isalnum() or previous in (")", "%"))
            out.append(MINUS if is_minus else "")
        elif not char.isspace():
            out.append(char.casefold())
    return "".join(out)


def cell_key(value):
    """`normal` of a cell. The minus of a lower bound under an upper one is a sign, not the dash of a range."""
    return normal(tables.plain(UNDER.sub(" ", value)))


def _is_under(word, other):
    """One of the two is raised and the other lowered: small print of one size on two levels, glued to one another or stacked."""
    return other is not None and abs(word.size - other.size) < 0.12 * other.size \
        and 0.5 * word.size < abs(word.cy - other.cy) < 1.5 * word.size \
        and other.box[0] - word.size < word.box[2] and word.box[0] < other.box[2] + word.size


def _word_keys(words):
    keys, before = [], None
    for word, after in zip(words, [*words[1:], None]):
        is_sign = _is_lone_minus(before, word, after)
        is_bound = _is_under(word, before) or _is_under(word, after)
        is_glued = before and not is_bound and (word.glued or _is_near(before, word, TOUCHING))
        keys.append(MINUS if is_sign else normal(word.text, before.text[-1:] if is_glued else ""))
        before = word
    return keys


def _is_lone_minus(before, word, after):
    """A minus printed as a word of its own just before its number, and not the dash of a range such as "4 - 8", which stands in
    the middle."""
    return word.text.translate(DASHES) == "-" and _is_near(word, after) and after.text[0] in ".0123456789" \
        and (not _is_near(before, word) or before.text[-1] in OPENING)


def _is_near(a, b, gap=PHRASE_GAP):
    """`b` follows `a` on its line, no further off than the next word of a sentence. A sign can have a box twice as high,
    or only as high as its stroke, so the size of the word beside it counts."""
    sizes = [w.size for w in (a, b) if w and w.text.translate(DASHES) != "-"] or [w.size for w in (a, b) if w]
    size = min(sizes) if a and b else 0
    return size > 0 and abs(a.cy - b.cy) < 0.6 * size and -size < b.box[0] - a.box[2] < gap * size


@dataclass(frozen=True)
class _Spot:
    index: int            # of the word
    key: str
    word: object


def verify(table, words, vocabulary, drawn=None):
    """Compare a table with the PDF words of its region (already turned upright) and with the lines `drawn` in it. Cells in which
    the AI saw more than the PDF stores are compared by what it does store, and stay as the AI wrote them."""
    printed = " ".join(w.text for w in words)
    stored = [asdrawn.as_stored(c.text, printed) for c in table.cells]
    fuller = {i: c.text for i, c in enumerate(table.cells) if stored[i] != c.text}
    found = _compared(table.with_cells(replace(c, text=stored[i]) if i in fuller else c for i, c in enumerate(table.cells)),
                      words, vocabulary, drawn)
    if not fuller:
        return found
    cells = [replace(c, text=fuller.get(i, c.text)) for i, c in enumerate(found.table.cells)]
    changed = tuple((c.row, c.col, tables.plain(fuller[i]), f"reads {tables.plain(c.text)!r} in the PDF's own text")
                    for i, c in enumerate(found.table.cells) if i in fuller
                    and any(says(c.text) != says(stored[i]) for says in (spelling.marks, spelling.letters)))
    found = replace(found, misplaced=found.misplaced + changed)
    said = tuple(dict.fromkeys(tables.plain(value) for value in fuller.values()))
    return replace(found, table=found.table.with_cells(cells), trusted=found.trusted + said)


def _compared(table, words, vocabulary, drawn):
    spots = [_Spot(i, key, word) for i, (key, word) in enumerate(zip(_word_keys(words), words)) if key]
    keys = {i: cell_key(c.text) for i, c in enumerate(table.cells)}
    placed, left, missing = _place(table, spots, keys)
    placed, left, missing = _mend(table, placed, left, missing)
    missing, renamed = _renamed(table, placed, left, missing)
    above, missing = _outside(placed, missing, -1)
    below, missing = _outside(placed, missing, 1)
    drawn_marks = _drawn_lines(words)
    missing = [s for s in missing if s.index not in drawn_marks and not _is_accent(s.word, words)]
    cells = _snap(table, placed, left, words, vocabulary)
    invented = [(c.row, c.col, tables.plain(c.text)) for i, c in enumerate(table.cells)
                if _is_altered(c, keys[i], placed.get(i, ()))
                or (left[i] and normal(DESCRIBED.sub("", tables.plain(c.text))) and not _only_described(c, left[i])
                    and not _is_respelled(c, placed.get(i, ())))]
    dashes, unprinted, homes = _lone_dashes(table, words, placed)
    powers = _lost_powers(table, placed, words, vocabulary)
    in_cells = {i: [s.word for s in placed.get(i, ())] + homes.get(i, []) for i in {*placed, *homes}}
    described = tuple("".join(DESCRIBED.findall(tables.plain(c.text))) for i, c in enumerate(table.cells)
                      if left[i] and _only_described(c, left[i]))
    strays, hanging = _misplaced(table, placed)
    return Verdict(table.with_cells(cells), tuple(s.word.text for s in missing), tuple(invented),
                   tuple(_disputed(table, placed) + strays + dashes + powers),
                   tuple(hanging + merged.faults(table, in_cells, drawn)),
                   above, below, _trusted(table, placed) + unprinted, described, renamed, len(spots))


def _lone_dashes(table, words, placed):
    """A dash with nothing beside it is a value: "not tested", or the minus of a "+/−" table. `normal` drops dashes, so they are
    compared here: (faults, dashes that the PDF does not hold as text, {place in table.cells: dashes printed there})."""
    is_dash = [w.text.translate(DASHES) == "-" for w in words]
    alone = [w for w, before, after, found in zip(words, [None, *words], [*words[1:], None], is_dash)
             if found and not _is_near(before, w) and not _is_near(w, after)]
    written = {i: tables.plain(c.text).translate(DASHES) for i, c in enumerate(table.cells)}
    only = {i for i, value in written.items() if value.strip() == "-"}
    if not alone:
        return [], tuple(tables.plain(table.cells[i].text) for i in sorted(only)), {}
    near = [_nearest(table, w, *_bands(table, placed)) for w in alone]
    lost = {some[0] for some in near if not any("-" in written[i] for i in some)}
    found = [(i, "lacks the dash or minus that is printed there") for i in lost] \
        + [(i, "is empty on the page, without a dash") for i in only.difference(*near)]
    homes = {some[0]: [w for w, others in zip(alone, near) if others[0] == some[0]] for some in near}
    faults = [(table.cells[i].row, table.cells[i].col, tables.plain(table.cells[i].text), why) for i, why in sorted(found)]
    return faults, (), homes


def _nearest(table, word, rows, cols):
    """The cells a word may belong to: the nearest, and those that are as near."""
    far = {i: min(_distance(replace(cell, row=row, col=col, rowspan=1, colspan=1), word, rows, cols)
                  for row in range(cell.row, cell.row + cell.rowspan) for col in range(cell.col, cell.col + cell.colspan))
           for i, cell in enumerate(table.cells)}
    first, *others = [i for i in sorted(far, key=far.get) if far[i] <= min(far.values())]
    own = table.cells[first]
    if own.rowspan == 1 and own.row in rows and abs(median(sum(b) / 2 for b in rows[own.row]) - word.cy) < IN_LINE * word.size:
        others = [i for i in others if table.cells[i].row <= own.row < table.cells[i].row + table.cells[i].rowspan]
    return [first, *others]


def _drawn_lines(words):
    """Characters that draw the lines of a typewriter table: rows of "=", and bars that stand one above the other."""
    marks = [i for i, w in enumerate(words) if RULE.fullmatch(w.text) and not (w.text == ":" and _is_ratio(words[i - 1:i + 2]))]
    return {i for i in marks if len(words[i].text) > 1
            or sum(words[k].text == words[i].text and abs(words[k].cx - words[i].cx) < 0.5 * words[i].size for k in marks) > 2}


def _is_accent(word, words):
    """An accent stored apart from the letter it stands over, as in "Wager ¨". A degree sign beside its number is data."""
    return word.text in pdf.ACCENTS and any(w is not word and w.box[0] < word.cx < w.box[2] and abs(w.cy - word.cy) < w.size
                                            and any(map(str.isalpha, w.text)) for w in words)


def _is_ratio(three):
    """The colon of "1 : 4" is data, however many stand one above the other."""
    return len(three) == 3 and _is_near(*three[:2]) and _is_near(*three[1:]) \
        and three[0].text[-1].isdigit() and three[2].text[0].isdigit()


def _is_altered(cell, key, spots):
    """A misread word beside a symbol the PDF cannot name. The cell cannot be mended with the printed text, which lacks
    the symbol, so the AI has to read it again."""
    return any(pdf.UNKNOWN in s.key for s in spots) and (
        spelling.splits_a_number(cell.text, [s.word.text for s in spots])
        or any(pdf.UNKNOWN not in s.key and s.key not in key for s in spots))


def _only_described(cell, left):
    """What is left over is only the [bracketed description] of something that is not text."""
    described = normal("".join(DESCRIBED.findall(tables.plain(cell.text))))
    return bool(described) and left in described


def _place(table, spots, keys):
    """Give each word to a cell that contains it. Whole cells first, then printed phrases, then single words: the more
    text a piece has, the fewer cells it fits. Pieces that fit several cells go to the nearest."""
    left, placed = dict(keys), defaultdict(list)
    spots = _place_whole_cells(table, spots, keys, left, placed)
    for pieces in (_phrases(spots), None):
        pieces = [[s] for s in spots] if pieces is None else pieces
        done = {s.index for piece in pieces if _place_if_unique(piece, keys, left, placed) for s in piece}
        pieces = [piece for piece in pieces if piece[0].index not in done]
        # Twice: the first round shows roughly where rows and columns are, the second uses that.
        rough = {i: list(p) for i, p in placed.items()}
        _share(table, pieces, dict(left), rough, _bands(table, placed))
        done |= _share(table, pieces, left, placed, _bands(table, rough))
        spots = [s for s in spots if s.index not in done]
    return placed, left, spots


def _phrases(spots):
    """Words that stand next to each other on one printed line."""
    out = []
    for spot in spots:
        before = out[-1][-1].word if out else None
        if before and abs(before.cy - spot.word.cy) < 0.6 * spot.word.size \
                and -0.3 * spot.word.size < spot.word.box[0] - before.box[2] < PHRASE_GAP * spot.word.size:
            out[-1].append(spot)
        else:
            out.append([spot])
    return [phrase for phrase in out if len(phrase) > 1]


def _key(piece):
    return "".join(s.key for s in piece)


def _place_if_unique(piece, keys, left, placed):
    key = _key(piece)
    homes = [i for i, whole in keys.items() if key in whole]
    if len(homes) != 1 or keys[homes[0]].count(key) != 1 or key not in left[homes[0]]:
        return False
    _take(homes[0], piece, left, placed)
    return True


def _share(table, pieces, left, placed, bands):
    """Pieces that fit several cells, longest first, so "12" is not used up by a "1". Returns the words placed."""
    groups, done = defaultdict(list), set()
    for piece in pieces:
        groups[_key(piece)].append(piece)
    for key in sorted(groups, key=len, reverse=True):
        pairs = sorted((sum(_distance(table.cells[i], s.word, *bands) for s in piece), n, i)
                       for i, rest in left.items() if key in rest for n, piece in enumerate(groups[key]))
        used = set()
        for _, n, i in pairs:
            if n not in used and key in left[i]:
                used.add(n)
                _take(i, groups[key][n], left, placed)
                done |= {s.index for s in groups[key][n]}
    return done


def _place_whole_cells(table, spots, keys, left, placed):
    """Cells whose whole text stands together in the PDF exactly as often as in the table. Unique ones first: they show
    where the rows and columns are, which then tells equal cells apart. Returns the words not used."""
    groups = defaultdict(list)
    for i, key in keys.items():
        if key:
            groups[key].append(i)
    free = list(spots)
    for key, cells in sorted(groups.items(), key=lambda g: (len(g[1]), -len(g[0]))):
        runs = _runs(free, key)
        if len(runs) != len(cells):
            continue
        rows, cols = _bands(table, placed) if len(cells) > 1 else ({}, {})
        pairs = sorted((sum(_distance(table.cells[c], s.word, rows, cols) for s in run), c, r)
                       for c in cells for r, run in enumerate(runs))
        used = set()
        for _, c, r in pairs:
            if left[c] and r not in used:
                used.add(r)
                left[c] = ""
                placed[c].extend(runs[r])
        taken = {s.index for run in runs for s in run}
        free = [s for s in free if s.index not in taken]
    return free


def _runs(spots, key):
    """Stretches of neighbouring words that together spell `key`."""
    runs, i = [], 0
    while i < len(spots):
        j, built = i, ""
        while j < len(spots) and len(built) < len(key) and key.startswith(built + spots[j].key) \
                and (j == i or _continues(spots[i:j], spots[j].word)):
            built += spots[j].key
            j += 1
        if built == key:
            runs.append(spots[i:j])
            i = j
        else:
            i += 1
    return runs


def _continues(run, b):
    """The word stands beside the last one, or on the next line below the run."""
    a = run[-1].word
    size = max(a.size, b.size)
    if abs(a.cy - b.cy) < 0.6 * size:
        return -size < b.box[0] - a.box[2] < CELL_GAP * size
    left, _, right, _ = _extent(run)
    return 0 < b.cy - a.cy < 2.5 * size and b.box[0] < right + size and b.box[2] > left - size


def _take(cell, piece, left, placed):
    left[cell] = left[cell].replace(_key(piece), "", 1)
    placed.setdefault(cell, []).extend(piece)


def _extent(spots):
    boxes = [s.word.box for s in spots]
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _bands(table, placed, skip=None):
    """Where each row and column stands, from the cells already placed that span one row or column."""
    rows, cols = defaultdict(list), defaultdict(list)
    for i, spots in placed.items():
        if not spots or i == skip:
            continue
        cell, (x0, y0, x1, y1) = table.cells[i], _extent(spots)
        if cell.rowspan == 1:
            rows[cell.row].append((y0, y1))
        if cell.colspan == 1:
            cols[cell.col].append((x0, x1))
    return rows, cols


def _distance(cell, word, rows, cols):
    def gap(bands, first, span, low, high, centre):
        near = [b for k in range(first, first + span) for b in bands.get(k, ())]
        if near:
            return median(max(b[0] - high, low - b[1], 0) + 0.01 * abs((b[0] + b[1]) / 2 - centre) for b in near)
        known = sorted(bands)
        if not known:
            return 0
        below = [k for k in known if k < first]
        above = [k for k in known if k > first]
        a = median((b[0] + b[1]) / 2 for b in bands[below[-1]]) if below else None
        b = median((b[0] + b[1]) / 2 for b in bands[above[0]]) if above else None
        if a is not None and b is not None:
            guess = a + (b - a) * (first - below[-1]) / (above[0] - below[-1])
            return 0.5 * abs(guess - centre)
        return max(0, a - centre) if a is not None else max(0, centre - b)

    x0, y0, x1, y1 = word.box
    return 2 * gap(rows, cell.row, cell.rowspan, y0, y1, word.cy) + gap(cols, cell.col, cell.colspan, x0, x1, word.cx)


def _mend(table, placed, left, missing):
    """The PDF has "0.312", the AI wrote "0.321" in the cell that stands exactly there: two readings of one word."""
    still = []
    for spot in missing:
        rows, cols = _bands(table, placed)
        near = [i for i, rest in left.items() if rest and _same_word(rest, spot.key)
                and _covers(table.cells[i], spot.word, rows, cols)]
        if len(near) == 1:
            left[near[0]] = left[near[0]].replace(_same_word(left[near[0]], spot.key), "", 1)
            placed[near[0]].append(spot)
            continue
        again = {i: rest for i in placed if pdf.UNKNOWN in spot.key and _covers(table.cells[i], spot.word, rows, cols)
                 and (rest := _shared_out(cell_key(table.cells[i].text), [spot, *placed[i]])) is not None}
        if len(again) == 1:
            left.update(again)
            placed[next(iter(again))].append(spot)
        else:
            still.append(spot)
    return placed, left, sorted(still, key=lambda s: s.index)


def _renamed(table, placed, left, missing):
    """A PDF can call "●" a "C" and "−" a "¡", all through a table. No misreading is that regular, so where each such letter that
    is left over stands on one same sign that is left over in a cell, the AI's sign counts."""
    names, rows_cols = defaultdict(list), _bands(table, placed)
    for spot in missing:
        names[spot.key].append(spot)
    renamed = []
    for name, spots in names.items():
        homes = [_nearest(table, s.word, *rows_cols)[0] for s in spots]
        signs = {left[i] for i in homes}
        can_differ = len(name) == 1 and name not in MEANT and not name.isdigit()
        if can_differ and len(spots) >= REGULAR and len(signs) == 1 and len(set(homes)) == len(homes) \
                and re.fullmatch(r"[^\w\s]", sign := signs.pop()):
            renamed.append((spots[0].word.text, "−" if sign == MINUS else sign))
            for i, spot in zip(homes, spots):
                left[i] = ""
                placed[i].append(replace(spot, key=sign))
            missing = [s for s in missing if s not in spots]
    return missing, tuple(renamed)


def _shared_out(key, spots):
    """What a cell has left when each printed word gets a place of its own, or None. Words with an unknown symbol choose
    first: the "0.01" printed below "(0,0.01)" would take the place inside the brackets. A lone symbol gets what is left."""
    for spot in sorted(spots, key=lambda s: (not s.key.strip(pdf.UNKNOWN), pdf.UNKNOWN not in s.key, -len(s.key))):
        word = _same_word(key, spot.key) if pdf.UNKNOWN in spot.key else spot.key
        if not word or word not in key:
            return None
        key = key.replace(word, pdf.UNKNOWN, 1)         # not a space: it could be taken for the sign that is missing
    return key.replace(pdf.UNKNOWN, "")


def _same_word(seen, printed):
    """The part of the text left in a cell that is this printed word, or ""."""
    if pdf.UNKNOWN in printed:                          # the PDF does not know this symbol; the AI may
        parts = re.split(f"({pdf.UNKNOWN}+)", printed)
        bare = not printed.strip(pdf.UNKNOWN)

        def filling(i):
            """What may stand there. Alone, before a digit or behind the last one it is a sign, and no more; inside a word it may
            be "fi" or nothing; an "f" at the end, as in "Jeff" and "wifi", must not take letters of the next word."""
            if parts[i - 1][-1:] == "f" and not parts[i + 1]:
                return "(?:f|i|l|)"
            is_last = not parts[i + 1] and parts[i - 1][-1:].isdigit()
            is_sign = bare or is_last or parts[i + 1][:1].isdigit()
            digits = r"\d" if is_sign and not bare or parts[i - 1][-1:].isdigit() else ""      # never a digit of a number
            return f"[^?{pdf.UNKNOWN}{digits}]{{{len(parts[i]) if is_sign else '0,3'}}}"

        pattern = "".join(filling(i) if i % 2 else re.escape(part) for i, part in enumerate(parts))
        match = re.search(pattern, seen)
        return match.group() if match else ""
    is_same = SequenceMatcher(None, seen, printed).ratio() >= 0.5 and abs(len(seen) - len(printed)) <= 2
    return seen if is_same else ""


def _differs_in_looks(seen, printed):
    """The PDF's text is damaged where only the eye can tell: an accent lost ("Zabka" for "Żabka"), another letter for an
    apostrophe ("Lymeís"), lines typed around a value ("19.2%:"). Digits, signs and plain letters must agree."""
    seen, printed = DRAWN.sub("", seen), DRAWN.sub("", printed)
    apostrophes = "".join("'" if c.isalpha() and not c.isascii() else c for c in printed)
    return _bare(seen) == _bare(printed) or seen == apostrophes or _has_lost_letters(printed, seen) \
        or bool(INDIAN.search(printed)) and _bare(INDIAN.sub("", seen)) == _bare(INDIAN.sub("", printed))


def _has_lost_letters(printed, seen):
    """Of letters joined into one shape a PDF may hold the first alone: "Modifed", "Diferent", "Techniqe". Never the reverse."""
    parts = JOINED.split(seen)
    return bool(re.fullmatch("".join(f"{p[0]}(?:{p[1:]})?" if i % 2 else re.escape(p) for i, p in enumerate(parts)), printed))


def _bare(value):
    """Without the accents on letters. The stroke that turns "=" into "≠" is no accent."""
    out = ""
    for char in unicodedata.normalize("NFKD", value):
        if not (unicodedata.combining(char) and out[-1:].isalpha()):
            out += char
    return out


def _covers(cell, word, rows, cols):
    on_row = any(b[0] <= word.cy <= b[1] for k in range(cell.row, cell.row + cell.rowspan) for b in rows.get(k, ()))
    in_col = any(b[0] - 1 <= word.box[2] and word.box[0] <= b[1] + 1
                 for k in range(cell.col, cell.col + cell.colspan) for b in cols.get(k, ()))
    return on_row and in_col


def _trusted(table, placed):
    return tuple(tables.plain(table.cells[i].text) for i, spots in sorted(placed.items())
                 if any(pdf.UNKNOWN in s.key for s in spots) or _is_respelled(table.cells[i], spots))


def _is_respelled(cell, spots):
    """The PDF's text has the word, but spelled as nobody would print it."""
    key = cell_key(cell.text)
    return any(DRAWN.sub("", s.key) not in key for s in spots) and _differs_in_looks(key, _in_order(spots))


def _disputed(table, placed):
    """Words the AI and the PDF's text read differently. Either can be wrong, so neither is taken over in silence."""
    found = []
    for i, spots in sorted(placed.items()):
        cell = table.cells[i]
        key = cell_key(cell.text)
        other, rest = [], key
        for spot in sorted(spots, key=lambda s: -len(s.key)):       # each printed word needs a place of its own in the cell
            if spot.key in rest:
                rest = rest.replace(spot.key, " ", 1)
            elif pdf.UNKNOWN not in spot.key:
                other.append(spot.word.text)
        if other and not _differs_in_looks(key, _in_order(spots)):
            found.append((cell.row, cell.col, tables.plain(cell.text), f"has {' '.join(other)!r} in the PDF's own text"))
    return found


def _in_order(spots):
    return "".join(s.key for s in sorted(spots, key=lambda s: s.index))


def _outside(placed, missing, side):
    """Whole lines of running text before the first or after the last row: a caption or note, not a lost cell."""
    used = [s.word for spots in placed.values() for s in spots]
    if not used or not missing:
        return (), missing
    top, bottom = min(w.box[1] for w in used), max(w.box[3] for w in used)
    beyond = [s for s in missing if (s.word.box[3] < top + 0.3 * s.word.size if side < 0
                                     else s.word.box[1] > bottom - 0.3 * s.word.size)]
    rows = text.lines([s.word for s in beyond])
    if any(_is_cell_gap(a, b, used) for row in rows for a, b in zip(row, row[1:])):
        return (), missing
    return tuple(text.line_text(row) for row in rows), [s for s in missing if s not in beyond]


def _is_cell_gap(a, b, used):
    """Between two cells, not two words: too wide for a sentence, or rather wide just where the table has a blank strip."""
    gap, size = b.box[0] - a.box[2], max(a.size, b.size)
    return gap > CELL_GAP * size or gap > PHRASE_GAP * size and not any(
        w.box[0] < b.box[0] - 0.2 * size and w.box[2] > a.box[2] + 0.2 * size for w in used)


def _snap(table, placed, left, words, vocabulary):
    cells = []
    body = [i for i, c in enumerate(table.cells) if placed.get(i) and not c.header]
    bold = {i for i in body if all(s.word.bold for s in placed[i])}
    for i, cell in enumerate(table.cells):
        spots = placed.get(i)
        if spots and not left[i]:
            exact = LEADERS.sub("", text.paragraph(_with_dashes(spots, words), vocabulary))
            whole = CUT_RANGE.sub("", exact)
            if cell_key(whole) == cell_key(cell.text):
                exact = whole
            if _is_better(exact, cell, spots, words):
                cell = replace(cell, text=_escape(exact))
        cells.append(replace(cell, strong=i in bold and len(bold) <= 0.4 * len(body)))
    return cells


def _with_dashes(spots, words):
    """The words of a cell in reading order, with the lone dashes between them and a raised minus behind them, which are not
    compared."""
    mine = {s.index for s in spots}
    x0, y0, x1, y1 = _extent(spots)
    return [w for i, w in enumerate(words) if i in mine or (not normal(w.text) and {i - 1, i + 1} <= mine
                                                            and x0 <= w.cx <= x1 and y0 <= w.cy <= y1)
            or (i - 1 in mine and i not in mine and _is_raised_minus(words[i - 1], w))]


def _is_raised_minus(before, word):
    """The charge of an ion or a particle, "W⁻": small, high, and close behind its name."""
    return word.text.translate(DASHES) == "-" and word.size < 0.86 * before.size and word.cy < before.cy - 0.1 * before.size \
        and (word.glued or word.box[0] - before.box[2] < TOUCHING * before.size)


def _beside(spots, words):
    mine = {s.index for s in spots}
    return mine | {k for i in mine for k in (i - 1, i + 1) if 0 <= k < len(words) and not normal(words[k].text)
                   and (_is_near(words[i], words[k]) or _is_near(words[k], words[i]))}


def _is_better(exact, cell, spots, words):
    """Whether the PDF's characters say something that the AI's do not: another letter, gap or dash, or small print of which the
    AI wrote none. Else the AI's stay: it sees what is one word and what is raised, the PDF only has sizes and places."""
    key = cell_key(cell.text)
    if cell_key(exact) != key:
        return False
    if _loses_a_dash(exact, cell.text, spots, words):
        return False
    return spelling.says_more(exact, cell.text, [s.word.text for s in spots])


def _loses_a_dash(exact, seen, spots, words):
    """The AI has a dash that the cell's own words lack, and it is printed right beside them."""
    near = _beside(spots, words)
    return spelling.dashes(exact) < spelling.dashes(seen) <= sum(words[k].text.translate(DASHES).count("-") for k in near)


def _lost_powers(table, placed, words, vocabulary):
    """A list in a cell keeps the AI's lines, so a small digit it wrote large cannot be put right: "105" for 10⁵."""
    return [(c.row, c.col, tables.plain(c.text), "has a raised or lowered digit on the page that is not marked with sup or sub")
            for i, c in enumerate(table.cells) if "<br>" in c.text and placed.get(i)
            and len(POWER.findall(text.paragraph(_with_dashes(placed[i], words), vocabulary))) > len(POWER.findall(c.text))]


def _escape(value):
    parts = re.split(r"(</?su[pb]>)", value)
    return "".join(p if i % 2 else p.replace("<", "&lt;").replace(">", "&gt;") for i, p in enumerate(parts))


def _misplaced(table, placed):
    """Cells whose words stand in another row or column than the rest of theirs: (certain, only likely). A label that wraps can
    hang down beside the next row, and so does the label of a lost row: only the picture shows which."""
    found, hanging = [], []
    filled = {(table.cells[i].row, table.cells[i].col) for i, spots in placed.items() if spots}
    for i, spots in sorted(placed.items()):
        cell = table.cells[i]
        rows, cols = _bands(table, placed, skip=i)
        beside = [_wrong_band(rows, cell.row, cell.rowspan, s.word.box[1], s.word.box[3]) for s in spots]
        under = [_wrong_band(cols, cell.col, cell.colspan, s.word.box[0], s.word.box[2]) for s in spots]
        wrong = [(name, k) for name, ks in (("beside row", beside), ("under column", under)) for k in ks if k is not None]
        if wrong:
            name, k = wrong[0]
            is_label = any(map(str.isalpha, cell.text))
            is_hanging = is_label and not any(k is not None for k in under) and None in beside and (k, cell.col) not in filled
            fault = cell.row, cell.col, tables.plain(cell.text), f"stands {name} {k + 1} on the page"
            (hanging if is_hanging else found).append(fault)
        elif reach := _one_line_of_many(cell, spots, rows, cols):
            hanging.append((cell.row, cell.col, tables.plain(cell.text), reach))
        elif cell.colspan > 1 and _is_off_centre(cell, _extent(spots), cols, spots[0].word.size):
            found.append((cell.row, cell.col, tables.plain(cell.text), "does not stand over the columns it spans"))
    return found + _out_of_order(table, placed), hanging


def _one_line_of_many(cell, spots, rows, cols):
    """A value that the AI gave to several rows or columns, but that stands in line with one of them and not in the middle of
    all: perhaps the others are empty on the page. Labels and sentences often stand beside the first of their rows."""
    if cell.header or not cell.col or not any(c.isdigit() for c in cell.text):
        return ""
    x0, y0, x1, y1 = _extent(spots)
    near = HALFWAY * spots[0].word.size / 2
    for first, span, bands, place, name in ((cell.row, cell.rowspan, rows, (y0, y1), "row"),
                                             (cell.col, cell.colspan, cols, (x0, x1), "column")):
        parts = [_edges_and_middle(bands[k]) for k in range(first, first + span) if bands.get(k)]
        if len(parts) < 2:
            continue
        own = _edges_and_middle([place])
        is_in_line = any(abs(mine - its) < near for part in parts for mine, its in zip(own, part, strict=True))
        if is_in_line and abs(own[1] - (parts[0][1] + parts[-1][1]) / 2) > near:
            return f"covers {span} {name}s in your table; does the page show it for all of them, or for one {name} only?"
    return ""


def _edges_and_middle(places):
    """Where the values of a row or column usually begin, have their middle and end."""
    return tuple(median(value) for value in zip(*((low, (low + high) / 2, high) for low, high in places), strict=True))


def _out_of_order(table, placed):
    """Two cells of one row or column that stand the other way round on the page. In a small table, or where the rest of
    a column is empty, no other cell shows that they were swapped."""
    found, boxes = {}, {table.cells[i]: _extent(spots) for i, spots in placed.items() if spots}
    rows, cols = defaultdict(list), defaultdict(list)
    for cell in boxes:
        for k in range(cell.row, cell.row + cell.rowspan):
            rows[k].append(cell)
        for k in range(cell.col, cell.col + cell.colspan):
            cols[k].append(cell)
    for lines, begins, low, where in ((rows, "col", 0, "left of"), (cols, "row", 1, "above")):
        for first, second in (pair for line in lines.values() for pair in combinations(sorted(line, key=attrgetter(begins)), 2)):
            a, b, side = boxes[first], boxes[second], 1 - low
            if b[low + 2] <= a[low] and _overlaps(a[side], a[side + 2], b[side], b[side + 2]):
                found[second] = (second.row, second.col, tables.plain(second.text),
                                 f"stands {where} {tables.plain(first.text)!r} on the page")
    return list(found.values())


def _wrong_band(bands, first, span, low, high):
    """The row or column a word stands in, when more of that one's cells agree with it than of its own."""
    def support(k):
        near = bands.get(k, ())
        return sum(_overlaps(low, high, *b) for b in near) / len(near) if near else 0

    own = [support(k) for k in range(first, first + span)]
    if max(own) >= 0.5:
        return None
    others = {k: support(k) for k in bands if not first <= k < first + span}
    best = max(others, key=others.get, default=None)
    return best if best is not None and others[best] > max(own) else None


def _is_off_centre(cell, box, cols, size):
    """A heading over several columns starts with the first or stands in their middle."""
    bands = [b for k in range(cell.col, cell.col + cell.colspan) for b in cols.get(k, ())]
    if len({k for k in range(cell.col, cell.col + cell.colspan) if cols.get(k)}) < cell.colspan:
        return False                                    # a column without words: its place is not known
    left, right = min(b[0] for b in bands), max(b[1] for b in bands)
    return box[0] - left > 2 * size and abs((box[0] + box[2]) / 2 - (left + right) / 2) > OFF_CENTRE * (right - left)


def _overlaps(low, high, other_low, other_high):
    """A real overlap: lines set close together touch each other's boxes a little."""
    return min(high, other_high) - max(low, other_low) > 0.3 * min(high - low, other_high - other_low)
