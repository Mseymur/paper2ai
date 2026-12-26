"""Compare every table row of a hand-made reference with a conversion.

    python evaluation/score_tables.py REFERENCE.md CONVERTED.md [-v]

A row counts as right when one row of the conversion holds the same non-empty cells in the same order. Typography
(dash style, bold, spaces, which kind of star) does not count; signs, stars and digits do. Header rows are left out,
because a reference writes a two-level header its own way.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


def clean(value):
    value = re.sub(r"</?(?:b|sup|sub|strong|em)>|\*\*|<br\s*/?>|\\", "", value)
    for dash in "−–—‐‑":
        value = value.replace(dash, "-")
    for star in "★⋆☆∗⁺":
        value = value.replace(star, "*")
    value = value.replace("≤", "<=").replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", "", value).casefold()


class HtmlRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.open = [], False

    def handle_starttag(self, tag, _):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th") and self.rows:
            self.rows[-1].append("")
            self.open = True

    def handle_endtag(self, tag):
        self.open = self.open and tag not in ("td", "th")

    def handle_data(self, data):
        if self.open:
            self.rows[-1][-1] += data


def rows(text):
    parser = HtmlRows()
    parser.feed(text)
    found = parser.rows
    for line in text.splitlines():
        line = line.lstrip("> ").strip()
        if line.startswith("|") and not re.fullmatch(r"[|\s:-]+", line):
            found.append(re.split(r"(?<!\\)\|", line.strip("|")))
    cleaned = ([c for c in map(clean, row) if c] for row in found)
    return [row for row in cleaned if row]


def main(reference, converted, verbose=False):
    text = Path(reference).read_text("utf-8")
    have = {tuple(row) for row in rows(Path(converted).read_text("utf-8"))}
    total = right = 0
    for section in re.split(r"\n(?=## )", text):
        body = re.sub(r"(?m)^\|.*\n(?=\|[\s:|-]+\|?$)", "", section)
        wanted = [row for row in rows(body) if len(row) > 1]
        title = section.split("\n", 1)[0].strip("# ")
        if not wanted or "able" not in title:
            continue
        misses = [row for row in wanted if tuple(row) not in have]
        total, right = total + len(wanted), right + len(wanted) - len(misses)
        print(f"{len(wanted) - len(misses):3}/{len(wanted):<3} {title}")
        if verbose:
            for row in misses:
                print("      not found:", " | ".join(row)[:200])
    print(f"{right}/{total} rows right")


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a != "-v"]
    if len(names) != 2 or names[0].startswith("-"):
        sys.exit(__doc__)
    main(*names, verbose="-v" in sys.argv)
