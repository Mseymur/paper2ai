"""Letters that are not what the PDF says: fonts for symbols store "±" as "6", "μ" as "l" and "(" as "p"."""
import re
from dataclasses import replace

UNKNOWN = "\ufffd"
POSING = set("0123456789.,")
FLAT = (0.03, 0.25)      # height by width of a drawn dash; below, OCR text without a shape; above, letters set very wide
ON_THE_LINE = (0.1, 0.7) # of the font size: where the middle of a dash is; an accent is higher, an underline lower
LOW = 0.1                # of the font size: a letter that hangs further below the line than this has a tail
TAILLESS = set("abcdeiklmnorstuwx")     # not h: it has a tail in Fraktur
SQUARE = (0.96, 1.04)    # height by width of ±, × and +; a digit is taller, or one set wide by chance
LATIN = "abcdefghijklmnopqrstuvwxyz"
PLAIN_SYMBOL = re.compile(r"(^|\+)(Euclid)?Symbol(MT|PS|Std)?([-,]|$)", re.I)      # its digits are digits
# Latin letters that stand for symbols. The first alphabet is that of the font itself; of the other fonts, whose alphabets are
# not published, only pairs that were compared with a printed page. A letter missing here is read by the AI.
SYMBOL_ALPHABETS = (
    (PLAIN_SYMBOL,
     str.maketrans(LATIN + LATIN.upper(), "αβχδεφγηιϕκλμνοπθρστυϖωξψζ" "ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ")),
    (re.compile(r"Maths?-?Symbol", re.I), str.maketrans("hikr", "⟨⟩‖∇")),
    (re.compile(r"PSMP\d", re.I), str.maketrans("abelrv", "αβεμσχ")),
    # mathabx, a formula font that stores "(" as "p" and "∈" as "P"; every pair was compared with a printed page
    (re.compile(r"TeX-?matha", re.I), str.maketrans(
        "pqrstuP8bBXKR1z6@?:!\"{}“´`¨˚ďěăąÑÞˆ‘‚‰ĎĂŹ–˝˘»„«‹”˙À", "()[]{}∈∞⊗∂∩⊥∉′\\♮∀√†≪≫/‖=−+·*≤≥<>→|×⊕•≠⊆⊂▷≅∘±≃∼≈⋆≡⋉≲")),
    (re.compile(r"TeX-?mathx", re.I), str.maketrans("ÿřżşÀàŤ˜´ˆ`¸¯˙˘#!()‰", "∑∑∫∫⊕⊕⋃(((())))" "{{}}]")),
    (re.compile(r"TeX-?mathb", re.I), str.maketrans("l‚ã", "□■↪")),
    (re.compile(r"AdvP4C4E74"), str.maketrans("ðÞ¼þ", "()=+")),
    (re.compile(r"AdvGreek"), str.maketrans("adgm", "αδγμ")),
    (re.compile(r"MathematicalPi-One", re.I), str.maketrans("2m", "−μ")),
    (re.compile(r"GreekwithMathPi", re.I), str.maketrans("156", "+=±")))
# TeX's fonts for formulas, where the PDF gives a code and no name: the published tables OMX, OML and OMS.
CODES = (
    (re.compile(r"CMEX|[pt]xex|LMMathExt"), dict(enumerate("()[]⌊⌋⌈⌉{}⟨⟩|‖/\\()()[]⌊⌋⌈⌉{}⟨⟩/\\()[]⌊⌋⌈⌉{}⟨⟩/\\/\\"))
     | dict(enumerate("⟨⟩⊔⊔∮∮⊙⊙⊕⊕⊗⊗∑∏∫⋃⋂⊎⋀⋁∑∏∫⋃⋂⊎⋀⋁∐∐ˆˆˆ˜˜˜[]⌊⌋⌈⌉{}√√√√", 0x44))),
    (re.compile(r"CMMI"), {0x2c: "↪"}),
    (re.compile(r"CMSY"), {0x0c: "⊙", 0x30: "′"}),
    (re.compile(r"stmary"), {0x4a: "⟦", 0x4b: "⟧"}))
CHART_FONT = re.compile(r"DejaVu|(^|\+)Cmr10")           # of charts drawn with Python: a code without a name is the letter itself
ITSELF = re.compile(r"[a-zA-Z0-9.,:()\[\]=+/]")
# no letter in one of these is what it says
PI_FONT = re.compile(r"PSMP\d|Math(ematical)?Pi|TeX-?math[abx]|AdvGreek|AdvP4C4E74|PiStd|\bPi\b|dingbat", re.I)
SYMBOL_FONT = re.compile(r"(?<!itc)symbol(?!a|itc)|_symb$", re.I)      # ITC Symbol and Symbola are ordinary typefaces


def _by_code(c):
    """The letter that a code without a name stands for in this font, or None."""
    if not c or not c.unknown or len(c.text) != 1:
        return None
    known = next((codes.get(ord(c.text)) for font, codes in CODES if font.search(c.font)), None) \
        or (CHART_FONT.search(c.font) and ITSELF.fullmatch(c.text) and c.text)
    return replace(c, text=known, unknown=False) if known else None


def _symbol(c):
    """What a letter from a symbol font really shows, where its shape tells or the font is known to keep one alphabet."""
    alphabet = next((letters for font, letters in SYMBOL_ALPHABETS if font.search(c.font)), None)
    if alphabet:
        return replace(c, text=c.text.translate(alphabet))
    if not c.ink or not FLAT[0] < c.ink[0] < FLAT[1]:
        return c
    is_dash = ON_THE_LINE[0] < c.ink[1] < ON_THE_LINE[1]
    return replace(c, text=("−" if c.text.isdigit() else "–") if is_dash else UNKNOWN, unknown=c.unknown or not is_dash)


def _is_square(c):
    """A "6" as wide as it is high is a "±" or a "×"; which of them, only the picture tells."""
    return c.text.isdigit() and c.text != "0" and bool(c.ink) and SQUARE[0] < c.ink[0] < SQUARE[1]


def _has_wrong_tails(chars):
    """A "μ" stored as "m" and a "β" stored as "b" hang below the line, where the letters they claim to be never do."""
    tails = [c.ink[2] > LOW for c in chars if c.ink and c.text in TAILLESS]
    return sum(tails) > len(tails) / 3


def _is_posing(c):
    """A plain letter or digit from a font that has only symbols."""
    if not (c.text.isascii() and c.text.isalnum()) or PLAIN_SYMBOL.search(c.font):
        return False
    return bool(PI_FONT.search(c.font) or (SYMBOL_FONT.search(c.font) and not c.text.isupper()))


def mark_symbol_fonts(found):
    """Some publishers' symbol fonts store a minus or a star as a control code, "?" or "¼". A font with unknown
    characters and hardly any letters cannot be trusted at all, and a "?" from a font without letters is not a question
    mark. Some even store a sign as a digit or comma: "0.19 6 0.07" for "0.19 ± 0.07", or a Greek letter as a Latin one:
    "20 lg" for "20 μg"."""
    named = [_by_code(c) for c in found]
    found = [c and _symbol(c) for c in found]
    fonts = {}
    for c in found:
        if c:
            fonts.setdefault(c.font, []).append(c)
    broken = {font for font, chars in fonts.items() if any(c.unknown for c in chars)
              and sum(c.unknown or not _is_letter(c.text) for c in chars) > len(chars) / 2}
    between = _between_two_terms(found)
    broken |= {font for font, chars in fonts.items() if len(chars) > 1 and all(id(c) in between for c in chars)
               and sum(between[id(c)] for c in chars) > len(chars) / 2}
    broken |= {font for font, chars in fonts.items() if _has_wrong_tails(chars)}
    only_digits = {font for font, chars in fonts.items() if not any(c.text.isalpha() for c in chars)}
    wordless = {font for font, chars in fonts.items() if not any(c.text.isalnum() for c in chars)}

    def is_unknown(c):
        return c.unknown or c.font in broken or (c.text == "?" and c.font in wordless) or _is_posing(c) \
            or (c.font in only_digits and _is_square(c))

    return [known or (replace(c, text=UNKNOWN, unknown=True) if c and is_unknown(c) else c) for c, known in zip(found, named)]


def _is_letter(char):
    """Not "ð" or "Ã": broken fonts store brackets and signs under such codes. Greek, Cyrillic and later are letters."""
    return char.isalnum() and char.isascii() or (char.isalpha() and char >= "\u0370")


def _between_two_terms(found):
    """Digits, commas and points that stand by themselves, in a font of their own, between two terms of one line: the
    place of an operator. Each with whether a number follows it, as after most operators."""
    out, seen = {}, [(i, c) for i, c in enumerate(found) if c]
    for (h, before), (i, c), (j, after) in zip(seen, seen[1:], seen[2:]):
        if c.text not in POSING or h == i - 1 or j == i + 1 or c.font in (before.font, after.font):
            continue
        size = c.box[3] - c.box[1]
        gaps = (c.box[0] - before.box[2], after.box[0] - c.box[2]) if c.angle == 0 else (0, 0)
        level = max(abs(o.box[1] + o.box[3] - c.box[1] - c.box[3]) / 2 for o in (before, after)) if c.angle == 0 else 0
        if max(gaps) < size and min(gaps) > -size and level < size / 2:
            out[id(c)] = after.text.isdigit() or after.unknown
    return out
