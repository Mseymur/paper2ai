"""Fill in the letters a PDF draws but cannot name, with what an AI read in the picture.

Both texts are compared letter by letter, whatever is raised or lowered: the AI may write min⁻¹, min^-1 or min-1 for what
the PDF holds as min<sup>�1</sup>. Only nameless letters are taken from the AI; everything else stays as the PDF has it.
"""
import re
import unicodedata
from difflib import SequenceMatcher
from itertools import groupby

from . import pdf

SAME_TEXT = 0.8          # how alike the PDF's text and the AI's reading must be before symbols are taken over
ANCHOR = 5               # letters in a row that show where the same text is
SCRIPTS = {"_": "sub", "^": "sup"}
LOWERED = re.compile(r"(?<=\S)([_^])(?:\{([^{}]*)\}|([-−+]?[^\W_]+|[⊥∥‖*∗†‡]))")          # u_t, x^{2}, 10^-3
SMALL = re.compile(r"[⁰¹²³⁴-⁹⁺⁻]+|[₀-₉₊₋]+")          # χ², ε₁
LATEX = {"ge": "≥", "geq": "≥", "le": "≤", "leq": "≤", "pm": "±", "times": "×", "cdot": "·", "sim": "∼", "approx": "≈",
         "neq": "≠", "ne": "≠", "perp": "⊥", "parallel": "∥", "propto": "∝", "infty": "∞", "in": "∈", "nabla": "∇",
         "partial": "∂", "circ": "°", "wedge": "∧", "land": "∧", "vee": "∨", "lor": "∨", "subset": "⊂", "supset": "⊃",
         "subseteq": "⊆", "supseteq": "⊇", "cap": "∩", "cup": "∪", "to": "→", "rightarrow": "→", "leftarrow": "←", "gets": "←",
         "leftrightarrow": "↔", "Rightarrow": "⇒", "Leftarrow": "⇐", "Leftrightarrow": "⇔", "implies": "⇒", "iff": "⇔",
         "ll": "≪", "gg": "≫"}
LIST_MARK = "- "


def fill_unknown(exact, seen):
    """`exact` with each run of unknown characters replaced by what `seen` has in the same place."""
    ours, theirs = _letters(exact), _letters(_with_scripts(_without_latex(" ".join(seen.split()))))
    a = "".join(unicodedata.normalize("NFKC", c) if SMALL.match(c) else c for c, _ in ours)
    theirs = theirs[slice(*_same_piece(a, "".join(c for c, _ in theirs)))]
    b = "".join(c for c, _ in theirs)
    match = SequenceMatcher(None, a, b, autojunk=False)
    if match.ratio() < SAME_TEXT:
        return exact
    steps, out = match.get_opcodes(), []
    accents = _loose_accents(steps, a, b)
    for i, step in enumerate(steps):
        _, a0, a1, b0, b1 = step
        if i in accents:
            out += [(c, ours[a0][1]) for c in b[b0:b1]]
        elif _is_list_mark(step, a):
            out += [(c, "") for c in LIST_MARK]
        elif _is_answer(step, ours, a, b):
            out += _dressed(ours[a0:a1], theirs[b0:b1])
        else:
            out += ours[a0:a1]
    return "".join(f"<{style}>{value}</{style}>" if style else value
                   for style, value in ((s, "".join(c for c, _ in run)) for s, run in groupby(out, key=lambda x: x[1])))


def _same_piece(a, b):
    """Where in `b` the text of `a` begins and ends. The picture shows slivers of the lines above and below, and some AIs copy
    them too. Cut only between words. A nameless letter at the edge that is part of a word may stand for several ("Th"), so the
    whole word counts; one that stands alone, such as a bullet, must not get the full stop of the line above."""
    blocks = SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    longest = max(blocks, key=lambda m: m.size)
    near = [m for m in blocks if m.size >= min(ANCHOR, longest.size) and abs((m.b - m.a) - (longest.b - longest.a)) <= len(a) / 5]
    first, last = near[0], near[-1]
    start, end = max(0, first.b - first.a), min(len(b), last.b + last.size + len(a) - last.a - last.size)
    word_start = max(b.rfind(" ", 0, start + 1) + 1, 0)
    word_end = len(b) if (found := b.find(" ", max(0, end - 1))) < 0 else found
    start = word_start if a.split(" ")[0].strip(pdf.UNKNOWN) or word_start == start else first.b
    end = word_end if a.split(" ")[-1].strip(pdf.UNKNOWN) or word_end in (end, len(b)) else last.b + last.size
    return start + len(b[start:end]) - len(b[start:end].lstrip()), end


def _letters(value):
    """[(letter, "" or "sup" or "sub")]"""
    out, style = [], ""
    for i, part in enumerate(re.split(r"<(/?su[bp])>", value)):
        if i % 2:
            style = "" if part[0] == "/" else part
        else:
            out += [(c, style) for c in part]
    return out


def _without_latex(seen):
    r"""AIs like to write χ as $\chi$. A name not known here keeps its backslash, and is then not used."""
    def symbol(match):
        kind = "CAPITAL" if match[1][0].isupper() else "SMALL"
        try:
            return LATEX.get(match[1]) or unicodedata.lookup(f"GREEK {kind} LETTER {match[1].replace('lambda', 'lamda')}")
        except KeyError:
            return match[0]
    return re.sub(r"\\([a-zA-Z]+)", symbol, seen).replace("$", "")


def _with_scripts(seen):
    """x², x^2 and x^{2} the way this program writes them: x<sup>2</sup>."""
    flat = re.sub(r"_(\{[^{}]*\}|[^\W_]*[₀-₉]+)", lambda m: unicodedata.normalize("NFKC", m[0]), seen)       # ν_{H₂}
    small = SMALL.sub(lambda m: f"{'_' if '₀' <= m[0][0] <= '₋' else '^'}{{{unicodedata.normalize('NFKC', m[0])}}}", flat)
    return LOWERED.sub(lambda m: f"<{SCRIPTS[m[1]]}>{m[2] or m[3]}</{SCRIPTS[m[1]]}>", small)


def _bare(value):
    """Without accents and spaces around it."""
    return "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c)).strip()


def _is_list_mark(step, a):
    """AIs leave out the mark of a list item."""
    tag, a0, a1, _, _ = step
    return tag == "delete" and a0 == 0 and pdf.UNKNOWN in a[:a1] and not a[:a1].replace(pdf.UNKNOWN, "").strip() \
        and a[a1:].lstrip()[:1].isalpha()


def _is_answer(step, ours, a, b):
    """The AI has something else here than the PDF, and nothing the PDF does know gets lost or becomes another number."""
    tag, a0, a1, b0, b1 = step
    part, new = a[a0:a1], b[b0:b1]
    known, bare = part.replace(pdf.UNKNOWN, "").strip(), _bare(new)
    if tag != "replace" or pdf.UNKNOWN not in part or not bare or "\\" in new:
        return False
    is_beside_a_digit = any(0 <= i < len(a) and a[i].isdigit() and ours[i][1] == ours[a0][1] for i in (a0 - 1, a1))
    adds_a_digit = re.search(r"\d", bare) and (len(bare) != part.count(pdf.UNKNOWN) or is_beside_a_digit)
    return known == bare or (not known and len(new) <= 2 * len(part) + 2 and not adds_a_digit)


def _dressed(part, new):
    """The AI's letters, raised or lowered as the nameless ones were; where the PDF does not say, as the AI has them."""
    styles = [style for c, style in part if c == pdf.UNKNOWN]
    count = sum(not c.isspace() for c, _ in new)
    out, n = [], 0
    for c, style in new:
        own = styles[min(n, len(styles) - 1)] if len(styles) == count else styles[0]
        out.append((c, own or style))
        n += not c.isspace()
    return out


def _loose_accents(steps, a, b):
    """Steps that put an accent on its letter, where the PDF stores it as a nameless character elsewhere in the same word:
    "Alvarez �" for "Álvarez"."""
    found = set()
    for i in range(len(steps) - 2):
        ends = {steps[i][0]: i, steps[i + 2][0]: i + 2}
        if set(ends) != {"replace", "delete"} or not a[steps[i + 1][1]:steps[i + 1][2]].strip(" ,.;").isalpha():
            continue
        (_, a0, a1, b0, b1), (_, d0, d1, _, _) = steps[ends["replace"]], steps[ends["delete"]]
        letter = a[a0:a1].strip()                       # "G oritz �": the lost accent may leave a gap
        is_accent = letter.isalpha() and letter == _bare(b[b0:b1])
        if is_accent and a[d0:d1].strip() == pdf.UNKNOWN and not found & set(ends.values()):
            found |= set(ends.values())
    return found
