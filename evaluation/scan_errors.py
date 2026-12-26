"""Which words of a page did a reader get wrong, leave out or make up? Two texts of one page are lined up word by word.

    python evaluation/scan_errors.py READ.md TRUE.md      both files with our page marks; prints every difference

What only looks different is no difference: markup, capitals, punctuation, hyphens, and a block that stands at another place.
Compare pages without larger formulas: LaTeX and printed signs line up word by word only in short ones."""
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from paper2ai.visuals import SIGNS

PAGE = re.compile(r"<!-- page (\d+)[^>]*-->|^\[page (\d+)[^\]]*\]", re.M)
LEFT_OUT = re.compile(r"<!--.*?-->|```.*?```|!\[[^\]]*\]\([^)]*\)|^>[^\n]*$|\[\[figure\]\]", re.S | re.M)
MARKUP = re.compile(r"</?[a-zA-Z][^>]*>|&lt;/?u>|\]\([^)]*\)|[*_`#|\\$^{}~]")
SPELLED = re.compile(r"\\(?:mathrm|mathbf|text|textbf|textit|boldsymbol|hat|widehat|bar|tilde|ldots|cdots|dots|quad|left"
                     r"|right|,|;)(?![a-zA-Z])")
UNSURE = re.compile(r"\s*\[\?\]")              # how the AI marks a word it is not sure of
FLAG, LOST = "qqq", "unreadable"
DASH = re.compile("[\u2010-\u2015\u2212\u00ad-]")
NUMBER = re.compile(r"\d")


def unsure(text):
    """The words of a text, and the places of those the AI marked as unsure."""
    found = words(UNSURE.sub(FLAG, text))
    return [w.replace(FLAG, "") for w in found], {i for i, w in enumerate(found) if FLAG in w}


def words(text):
    text = SPELLED.sub(" ", LEFT_OUT.sub(" ", text))
    text = re.sub(r"\\([a-zA-Z]+)", lambda name: f" {SIGNS.get(name[1], '')} ", text)
    text = MARKUP.sub(" ", re.sub(r"^\s*[-•] ", " ", text.replace("∼", " ").replace("\\%", "%"), flags=re.M))
    text = re.sub(r"(?<=\d)(['’′″\"]+)\.?(?=\d|\s|$)", " ", text)        # minutes and seconds of arc
    text = unicodedata.normalize("NFKC", text).replace("’", "'").lower()
    text = re.sub(r"(?<![\w)])" + DASH.pattern + r"\s?(?=\.?\d)", "~", text)        # the minus of a number stays
    text = re.sub(r"(?<=\w)" + DASH.pattern + r"\s*(?=\w)", "", text)
    found = (re.sub(r"^[^\w~%]+|[^\w%]+$", "", word) for word in re.split(r"[\s,;:()\[\]/=<>]+", text))
    return [word for word in found if re.search(r"\w", word)]


def differences(read, true):
    """[(place in `read`, words of `read`, words of `true`)]; a block found elsewhere in the other text is no difference."""
    changed = [(a0, read[a0:a1], true[b0:b1]) for kind, a0, a1, b0, b1
               in SequenceMatcher(None, read, true, autojunk=False).get_opcodes() if kind != "equal"]
    extra, lacking = Counter(w for _, a, _ in changed for w in a), Counter(w for _, _, b in changed for w in b)
    moved = extra & lacking
    here, there = Counter(moved), Counter(moved)
    out = []
    for place, a, b in changed:
        a, b = _without(a, here), _without(b, there)
        if "".join(a) != "".join(b):                      # "data base" and "database" are the same
            out.append((place, a, b))
    return out


def _without(found, moved):
    kept = []
    for word in found:
        if moved[word]:
            moved[word] -= 1
        else:
            kept.append(word)
    return kept


def counted(changes):
    """{"wrong", "missing", and the same for numbers}: words only one of the two texts has."""
    wrong, missing = [w for _, a, _ in changes for w in a], [w for _, _, b in changes for w in b]
    return {"wrong": len(wrong), "missing": len(missing), "wrong numbers": sum(bool(NUMBER.search(w)) for w in wrong),
            "missing numbers": sum(bool(NUMBER.search(w)) for w in missing)}


def pages(markdown):
    """{number: text}; a page can have two marks, when a paragraph from before a table or figure ends on it."""
    parts, found = PAGE.split(markdown), {}
    for i in range(1, len(parts) - 2, 3):
        number = int(parts[i] or parts[i + 1])
        found = {**found, number: f"{found.get(number, '')}\n\n{parts[i + 2]}"}
    return found


def main(read, true):
    read, true = (pages(Path(p).read_text("utf-8")) for p in (read, true))
    total = Counter()
    for number in sorted(read.keys() & true.keys()):
        a, b = words(read[number]), words(true[number])
        changes = differences(a, b)
        total += Counter({"words": len(b), "numbers": sum(bool(NUMBER.search(w)) for w in b), **counted(changes)})
        print(f"\npage {number}: {len(b)} words, {counted(changes)}")
        for place, got, want in changes:
            print(f"   ...{' '.join(a[max(0, place - 3):place])} [{' '.join(got)}] should be [{' '.join(want)}]")
    print("\nTotal:", dict(total))


if __name__ == "__main__":
    main(*sys.argv[1:3])
