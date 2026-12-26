"""What the AI sees on a page although the PDF does not store it as text: a bar drawn over letters, the line of a fraction, how
far a root reaches, the script form of a letter. Such a reading does not match the PDF's text, and is not wrong: it says more."""
import re
import unicodedata

BAR = "\u0304"                                          # a macron, which the PDF may store beside the letter as "¯"
BARRED = re.compile(r"(\w)\u0304")
FRACTION = re.compile("[¼-¾⅐-⅞]")
ROOT = re.compile(r"√\s*\(([^()]*)\)")
OVER = re.compile(r"overline\(((?:[^()]|\([^()]*\))*)\)")
SCRIPT = re.compile("[\U0001d49c-\U0001d56b\u2102\u210a-\u2112\u2115\u2119-\u211d\u2124\u2128\u212c-\u2134]")


def under_a_line(value, after_root):
    """How a line over `value` is written: as a bar over one letter, as the reach of a root, else in words."""
    if not value.strip():
        return value
    if after_root:
        return f"({value})"
    return unicodedata.normalize("NFC", value + BAR) if re.fullmatch(r"\w", value) else f"overline({value})"


def as_stored(value, printed):
    """The AI's text as a PDF holding the text `printed` would store it."""
    split = unicodedata.normalize("NFD", value).replace("\u0305", BAR)
    if BAR in split and BAR not in unicodedata.normalize("NFD", printed).replace("\u0305", BAR):
        value = unicodedata.normalize("NFC", BARRED.sub(r"¯\1" if "¯" in printed else r"\1", split))
    if "⁄" not in unicodedata.normalize("NFKC", printed):
        flat = FRACTION.sub(lambda sign: unicodedata.normalize("NFKC", sign[0]), value)
        parts = re.findall(r"(\d+)(?:</sup>)?⁄(?:<sub>)?(\d+)", flat)
        if not any(a + b in word for a, b in parts for word in printed.split()):      # "12" printed in one piece is no "½"
            value = flat.replace("⁄", " ")
    if "overline(" not in printed:
        value = OVER.sub(r"\1", value)
    if "√(" not in printed.replace(" ", ""):
        value = ROOT.sub(r"√\1", value)
    return SCRIPT.sub(lambda letter: letter[0] if letter[0] in printed else unicodedata.normalize("NFKC", letter[0]), value)
