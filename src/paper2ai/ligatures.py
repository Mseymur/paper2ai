"""Joined letters that a PDF calls by their first letter only: "specifc", "diferent", "efcient".

Some publishers' files say that the one shape of "fi" means "f". No text shows the loss, but the shape does: the next letter
stands much further off than after a plain "f" of that font. Which letters are missing is told by common words; a rare word
follows the common ones on its page whose shape is as wide. Where nothing tells, the unknown sign asks the AI to look.
"""
import re
from collections import defaultdict
from dataclasses import replace
from statistics import median

from .fonts import UNKNOWN

WIDE = 1.45              # times the step after a plain "f": joined letters take 1.6 or more, kerning changes a few percent
PLAIN = 2                # so many plain letters show how wide an "f" of this font is
GAP = 0.05               # of the font size: with more room behind the letter itself, a space was left out
SAME = 0.025             # of the font size: a shape further off than this from all known ones is not judged ("ff" to "fi": 0.034)
CLEAR = 3                # times nearer to one known shape than to the next: only then the width alone decides
PROVEN = 3               # so many common words with a loss show that the font has it, so that rare words have it too
KNOWN = {
    "fi": "first field five find final figur fill film filter finger fine finish fix fit file fidel specifi identifi "
          "modifi classifi defin confid confir benefi signific signifi notifi artifi verifi scientifi justifi "
          "qualifi simplifi unifi quantifi satisfi profi configur refin infin amplifi clarifi exemplifi codifi "
          "financ fitting outfit deficit deficien fiat",
    "fl": "flow influen reflect conflict flex float flash flag inflat briefly flight flick flip floor fluen fluct flat fluid "
          "deflect inflect flavo flaw flatt",
    "ff": "differ effect offer effort affect afford buffer suffer affirm off stuff staff coffee offset cutoff tradeoff stiff "
          "diffus offens",
    "ffi": "effici offic difficult suffici affili traffic coeffici affin",
    "ffl": "offline affluen shuffl baffl",
}
KNOWN = {letters: stems.split() for letters, stems in KNOWN.items()}
WHOLE = {"off", "of", "for", "if", "from"}         # words by themselves: "xoff" and "offx" say nothing
COMPLETE = "for from of if form fact face fast famil inter safe befor after often soft left shift draft craft further "\
           "four found food front feel feat feed felt fram free frequen futur func full function".split()
ONLY_FI = re.compile(r"[^aeiouy]|el")         # "fl" has a vowel behind it, but so has "fi" at times: "rifles", "fiat"


def restore(found):
    """The characters with the swallowed letters put back. `found` is in reading order, None between words."""
    words = list(_words_with_f(found))
    wide = _wide(found, words)
    if not wide:
        return found
    told, complete, rest = defaultdict(dict), defaultdict(int), {}
    for start, end in words:
        for i in (i for i in range(start, end) if i in wide):
            before, after = ("".join(c.text for c in found[a:b]).casefold() for a, b in ((start, i), (i + 1, end)))
            if before == "o" and not after:                 # "of" is a word too: only a font known to lose letters means "off"
                rest[i] = after
            elif letters := _by_word(before, after):
                told[found[i].font][i] = letters
            elif _is_common(f"{before}f{after}", COMPLETE):
                complete[found[i].font] += 1
            elif not after.startswith("t"):                 # "ft" is a joined shape too, whose letters are both there
                rest[i] = after
    lossy = {font for font, known in told.items() if len(known) > PROVEN * complete[font]}
    new = {i: letters for font in lossy for i, letters in told[font].items()}
    for i, after in rest.items():
        known = told.get(found[i].font, {})
        if found[i].font in lossy and len(known) >= PROVEN:
            new[i] = _by_shape(wide[i], after, [(wide[k], letters) for k, letters in known.items()]) or f"f{UNKNOWN}"
    return [replace(c, text=new[i]) if i in new else c for i, c in enumerate(found)]


def _words_with_f(found):
    start = None
    for i, c in enumerate([*found, None]):
        if c and c.text.isalpha() and c.angle == 0:
            start = i if start is None else start
        elif start is not None:
            if any(found[k].text == "f" for k in range(start, i)):
                yield start, i
            start = None


def _wide(found, words):
    """{position: width} of each "f" that takes the room of more letters than one, in parts of the font size."""
    steps, shapes = defaultdict(dict), defaultdict(dict)
    for start, end in words:
        for i in range(start, end):
            c = found[i]
            size = c.box[3] - c.box[1]
            if c.text != "f" or not size or any(found[k].text == "f" for k in (i - 1, i + 1) if start <= k < end):
                continue                                        # of "ff" both letters are there
            shapes[c.font][i] = (c.box[2] - c.box[0]) / size
            after = found[i + 1] if i + 1 < end else None
            if after and after.font == c.font and after.box != c.box and after.box[0] - c.box[2] < GAP * size:
                steps[c.font][i] = (after.box[0] - c.box[0]) / size
    out = {}
    for font, known in steps.items():
        least = sorted(s for s in known.values() if s > 0)[:PLAIN]      # not the very least alone: it may be a flaw
        if len(least) < PLAIN or least[-1] > WIDE * least[0]:
            continue
        limit = WIDE * median(s for s in known.values() if 0 < s <= WIDE * least[-1])
        out |= {i: s for i, s in known.items() if s > limit}
        shape = median(shapes[font][i] for i, s in known.items() if s <= limit)
        out |= {i: s for i, s in shapes[font].items() if s > WIDE * shape and (i + 1 == len(found) or not found[i + 1])}
    return out


def _by_word(before, after):
    """The letters that make this a common word, or None. Of two such words the longer counts: "reflect", not "reffect"."""
    lengths = ((_is_common(before + letters + after, stems), letters) for letters, stems in KNOWN.items())
    fits = sorted((length, letters) for length, letters in lengths if length)
    return fits[-1][1] if fits and (len(fits) == 1 or fits[-1][0] > fits[-2][0]) else None


def _is_common(word, stems):
    """How many letters of the word belong to one of these stems."""
    return max((len(s) for s in stems if (word == s if s in WHOLE else s in word)), default=0)


def _by_shape(width, after, known):
    """The letters of the shape on this page whose width is nearest. "fi" and "fl" are nearly as wide; a consonant
    follows only "fi", and before a vowel nothing tells."""
    widths = defaultdict(list)
    for other, letters in known:
        widths[len(letters), letters[:2] == "ff"].append(other)
    (away, (length, is_double)), *others = sorted((abs(median(all_) - width), kind) for kind, all_ in widths.items())
    if away > SAME or others and others[0][0] < CLEAR * away:
        return None
    if length == 2 and is_double:
        return "ff"
    return "f" * (length - 1) + "i" if not after or ONLY_FI.match(after) else None
