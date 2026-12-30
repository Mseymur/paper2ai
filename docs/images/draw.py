"""Draws the pictures of the README and the paper, each for light and dark pages: python docs/images/draw.py

Every number stands in evaluation/RESULTS.md. The table in the picture of the check is Table 3 of Pini et al. 2023 (CC BY 4.0), cropped;
its boxes are the words and places its PDF stores, and the message is the program's own (docs/paper/planted_example.py).
The colours are those of the app. Its typeface is drawn as outlines (letters.json, from take_letters.py): GitHub loads no fonts."""
import base64
import json
import re
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
GREEN, TOMATO, PINK, SKY, BUTTER, BLACK = "#00573f", "#ff5638", "#ffb5d5", "#92cfff", "#ffd836", "#121212"
THEMES = {"light": {"ink": BLACK, "soft": "#565656", "field": "#f1f1f1", "line": "#d4d4d4", "ours": GREEN, "other": "#c6c6c6"},
          "dark": {"ink": "#fafafa", "soft": "#b0b0b0", "field": "#262626", "line": "#444444", "ours": BUTTER, "other": "#5c5c5c"}}
WORDS = json.loads((HERE / "pini-table-3.words.json").read_text("utf-8"))       # [word, left, top, width, height] in points
LETTERS = json.loads((HERE / "letters.json").read_text("utf-8"))
TIGHT = {400: 0, 700: -8, 800: -24}                                             # thousandths of the size, after a letter


def places(words, weight):
    """Where each letter begins and where the line ends, in thousandths of the size."""
    known, found = LETTERS[str(weight)], [0]
    for i, sign in enumerate(words):
        found.append(found[-1] + known["letters"][sign][0] + known["pairs"].get(words[i:i + 2], 0) + TIGHT[weight] * (sign != " "))
    return found


def wide(words, size, weight=400):
    return places(words, weight)[-1] * size / 1000


def written(x, y, words, size, fill, weight=400, anchor="start"):
    """A line in the typeface of the app. `with_letters` adds the outlines it points to."""
    x -= {"start": 0, "middle": .5, "end": 1}[anchor] * wide(words, size, weight)
    letters = "".join(f'<use href="#l{weight}-{ord(sign)}" x="{at}"/>' for sign, at in zip(words, places(words, weight)) if sign != " ")
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 1000:g})" fill="{fill}">{letters}</g>'


def with_letters(drawn):
    used = sorted(set(re.findall(r'href="#l(\d+)-(\d+)"', drawn)))
    outlines = "".join(f'<path id="l{weight}-{sign}" d="{LETTERS[weight]["letters"][chr(int(sign))][1]}"/>' for weight, sign in used)
    return re.sub(r"(<svg[^>]*>)", lambda opening: f"{opening[0]}<defs>{outlines}</defs>", drawn, count=1)


def text(x, y, words, size=20, fill="ink", weight=400, anchor="start"):
    return written(x, y, words, size, fill if fill.startswith("#") else f"var(--{fill})", weight, anchor)


def code(x, y, words, size=19, fill="var(--ink)", weight=400):
    return (f'<text x="{x:g}" y="{y:g}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'textLength="{len(words) * .6 * size:.1f}" xml:space="preserve">{escape(words)}</text>')


def field(x, y, width, height, fill):
    return f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" fill="{fill if fill.startswith("#") else f"var(--{fill})"}"/>'


def picture(name, width, height, title, body):
    for theme, colours in THEMES.items():
        drawn = with_letters(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height}" role="img" '
                             f'aria-label="{escape(title)}">\n{body}\n</svg>\n')
        for colour, value in colours.items():             # not as CSS variables, which Typst does not know
            drawn = drawn.replace(f"var(--{colour})", value)
        (HERE / f"{name}-{theme}.svg").write_text(drawn, "utf-8")


def wordmark():
    size, x, body = 60, 0, []
    for part, ground, ink in (("paper", GREEN, "#ffffff"), ("2", BUTTER, BLACK), ("ai", PINK, BLACK)):
        width = round(wide(part, size, 800) + .64 * size)
        body.append(field(x, 0, width, 96, ground) + written(x + .33 * size, 67, part, size, ink, 800))
        x += width + 10
    picture("wordmark", x - 10, 96, "paper2ai", "\n".join(body))


def check():
    """One wrong digit on its way through the check."""
    scale, left, top = 1.5, 34, 76
    image = base64.b64encode((HERE / "pini-table-3.png").read_bytes()).decode()
    page = [field(left - 14, top - 14, 374 * scale + 28, 123 * scale + 28, "#ffffff")]
    marked = f'<rect x="{left - 14}" y="{top - 14}" width="{374 * scale + 28}" height="{123 * scale + 28}" fill="none" stroke="var(--line)" stroke-width="2"/>'
    around = []
    for word, x, y, width, height in WORDS:
        box = (left + (x - 1) * scale, top + (y - 1) * scale, (width + 2) * scale, (height + 2) * scale)
        if word == "4.16":
            page.append(field(*(round(n, 1) for n in box), BUTTER))
        line = f'stroke="{BLACK}" stroke-width="1.5"' if word == "4.16" else 'stroke="#a9a9a9"'
        around.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" fill="none" {}/>'.format(*box, line))
    # multiplied, the yellow shows through the white of the picture; a viewer that cannot do this still shows the box
    page += [f'<image href="data:image/png;base64,{image}" x="{left}" y="{top}" width="{374 * scale}" height="{123 * scale}" '
             'style="mix-blend-mode:multiply"/>', marked, *around]
    rows = [("", "M (SD)", "Mdn", "U", "p"), ("Technology, exp.", "2.93 (0.31)", "3", "320", "0.89"),
            ("Technology, control", "2.91 (0.35)", "2.91", "320", "0.89"), ("Quality, exp.", "", "4", "352.5", "0.43"),
            ("Quality, control", "4.02 (0.63)", "4", "352.5", "0.43")]
    columns, table = (660, 862, 994, 1062, 1130), []
    for i, row in enumerate(rows):
        table += [text(x, 92 + 40 * i, cell, 20, "soft" if not i or not j else "ink") for j, (x, cell) in enumerate(zip(columns, row)) if cell]
    y = 92 + 40 * 3
    table += [field(856, y - 21, 46, 29, PINK), text(862, y, "4.18", 20, BLACK), text(908, y, "(0.77)", 20)]
    says = "Row 4, column 3: '4.18 (0.77)' has '4.16' in the PDF's own text"
    below = [text(20, 344, "The check compares every cell with the words at its place", 24, weight=800),
             field(20, 362, 1160, 56, BUTTER), code(38, 397, says, 20, BLACK, 600),
             text(20, 472, "The AI reads the table again, and only what agrees with the page is called verified", 24, weight=800),
             field(20, 490, 1160, 88, "field"),
             code(38, 526, "| Exploratory behavior: quality | Experimental group | 4.16 (0.77) | 4 | 352.5 | 0.43 |"),
             code(38, 556, "| Exploratory behavior: quality | Control group | 4.02 (0.63) | 4 | 352.5 | 0.43 |"),
             text(1180, 606, "Table 3 of Pini et al. 2023, CC BY 4.0, cropped. The wrong digit was planted for this picture.", 16, "soft", anchor="end")]
    body = [text(20, 38, "The page, with the words its PDF stores", 24, weight=800), text(660, 38, "What the AI read in the picture", 24, weight=800),
            *page, *table, *below]
    picture("check", 1200, 620, "A table on the page, the AI's reading of it with one wrong digit, the message of the check, and the corrected rows",
            "\n".join(body))


RIGHT = (("paper2ai, Claude Sonnet", 94.3, 99.4, 5, 1), ("paper2ai, Claude Haiku", 93.8, 97.7, 4, 3),
         ("The PDF given to Claude Sonnet,", 98.3, 99.4, 3, 1), ("MinerU 4.4.6", 86.4, 78.6, 24, 37), ("Marker 2.2.1", 51.1, 50.3, 86, 86),
         ("MarkItDown 0.1.10", 11.4, 18.5, 156, 141))


def tables():
    body = [text(20, 40, "Tables that are right, in papers nobody had opened before", 28, weight=800)]
    for x, name in ((340, "First test: 176 tables, 59 papers"), (780, "Second test: 173 tables, 60 papers")):
        body += [text(x, 90, name, 18, weight=700), text(x + 400, 90, "silent errors", 16, "soft", anchor="end")]
    for i, (name, *shares, first, second) in enumerate(RIGHT):
        y, ours = 108 + 50 * i, name.startswith("paper2ai")
        weight = 700 if ours else 400
        body.append(text(322, y + 23 - (10 if name.endswith(",") else 0), name, 18, weight=weight, anchor="end"))
        if name.endswith(","):
            body.append(text(322, y + 35, "one table a question", 18, anchor="end"))
        for x, share, silent in ((340, shares[0], first), (780, shares[1], second)):
            body += [field(x, y, round(share * 2.5, 1), 34, "ours" if ours else "other"),
                     text(x + share * 2.5 + 10, y + 23, f"{share}%", 18, weight=weight), text(x + 400, y + 23, str(silent), 18, weight=weight, anchor="end")]
    body.append(text(20, 444, "Judged against the printed page and the authors' LaTeX, without names of tools. Silent errors: wrong tables that the "
                     "file does not mark.", 16, "soft"))
    picture("tables", 1200, 460, "Share of right tables for six ways of reading them, in two tests", "\n".join(body))


FILES = (("paper2ai", 98.8, 65, ""), ("MinerU, standard", 23.3, 104, ""), ("MinerU, advanced", 45.3, 105, ""), ("The plain PDF", None, 116, ""),
         ("Marker, fast", 29.9, 80, " *"))


def files():
    """Two measurements that must not be mixed: what stands in the file, and what a question takes. evaluation/RESULTS.md, 29 December 2026."""
    body = [text(300, 40, "Correctness of the file", 28, weight=800), text(300, 68, "facts of figures that are right; no question asked", 17, "soft"),
            text(760, 40, "Asking", 28, weight=800), text(760, 68, "tokens for one question, with Claude Sonnet", 17, "soft")]
    for i, (name, share, tokens, note) in enumerate(FILES):
        y, ours = 90 + 50 * i, name == "paper2ai"
        weight, fill = (700, "ours") if ours else (400, "other")
        body.append(text(282, y + 24, name, 19, weight=weight, anchor="end"))
        body += [text(300, y + 24, "not converted", 17, "soft")] if share is None else [
            field(300, y, round(share * 3.3, 1), 36, fill), text(300 + share * 3.3 + 10, y + 25, f"{share}%", 19, weight=weight)]
        end = 760 + tokens * 2.4
        body += [field(760, y, round(tokens * 2.4, 1), 36, fill), text(end + 10, y + 25, f"{tokens},000{note}", 19, weight=weight)]
    body.append(text(20, 372, "20 papers. Left: longer is better, 331 facts. Right: shorter is better, 117 questions. What converting costs is a third thing: see the table.", 16, "soft"))
    body.append(text(20, 398, "* With Marker's files about half of the answers were wrong or missing.", 16, "soft"))
    picture("files", 1200, 416, "Correctness of the file, facts of figures that are right: paper2ai 98.8%, MinerU advanced 45.3%, Marker 29.9%, MinerU standard 23.3%. "
            "Asking, tokens for one question: paper2ai 65,000, MinerU 104,000 and 105,000, the plain PDF 116,000, Marker 80,000 with half of the answers wrong", "\n".join(body))


DRAFTS = (("paper2ai", 365, 134, "start", -12), ("paper2ai with search, first version", 198, 131, "start", 28), ("The PDFs", 461, 131, "start", 6),
          ("MinerU, agent mode", 640, 128, "end", 2), ("MinerU, files", 595, 126, "end", 10), ("MarkItDown", 486, 110, "end", 6), ("Marker", 594, 109, "start", 6))          # thousand tokens a draft, right claims, where the label stands


def work():
    """Right work against what it takes: evaluation/BENCHMARK-RESULTS.md, A2."""
    left, bottom, wide_, high = 90, 450, 1050, 330
    at = lambda tokens, right: (left + tokens / 700 * wide_, bottom - (right - 104) / 30 * high)          # noqa: E731
    body = [text(20, 40, "Checking a draft: right verdicts, and what they take", 28, weight=800), text(20, 72, "Right verdicts on 134 claims, Claude Haiku", 18, "soft")]
    for right in (104, 114, 124, 134):
        y = at(0, right)[1]
        body += [f'<line x1="{left}" x2="{left + wide_}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--line)"/>', text(left - 14, y + 6, str(right), 17, "soft", anchor="end")]
    for tokens in (0, 200, 400, 600):
        body.append(text(at(tokens, 104)[0], bottom + 28, f"{tokens},000" if tokens else "0", 17, "soft", anchor="middle"))
    body.append(text(left + wide_, bottom + 58, "tokens the AI reads for a draft of five claims", 17, "soft", anchor="end"))
    for name, tokens, right, side, down in DRAFTS:
        (x, y), ours = at(tokens, right), name.startswith("paper2ai")
        fill = "none" if "first version" in name else f"var(--{'ours' if ours else 'other'})"
        body += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="{fill}" stroke="var(--{"ours" if ours else "other"})" stroke-width="4"/>',
                 text(x + (20 if side == "start" else -20), y + down, f"{name}, {right}", 18, weight=700 if ours else 400, anchor=side)]
    picture("work", 1200, 520, "Right verdicts on 134 claims against tokens a draft: paper2ai 134 with 365,000 tokens, paper2ai with search 131 with 198,000, the PDFs 131 with 461,000, "
            "MinerU's agent mode 128 with 640,000, MinerU's files 126 with 595,000, MarkItDown 110 with 486,000, Marker 109 with 594,000", "\n".join(body))


def pipeline():
    def box(x, y, width, height, title, *lines, ground="field", ink="ink", soft="soft"):
        return "\n".join([field(x, y, width, height, ground), text(x + 18, y + 36, title, 23, ink, 800),
                          *(text(x + 18, y + 63 + 25 * i, line, 18, soft) for i, line in enumerate(lines))])

    def arrow(*points):
        (x, y), (a, b) = points[-2:]
        tip = f"M{a} {b}l-11 -7v14z" if a > x else f"M{a} {b}l-7 -11h14z"
        way = " ".join(f"{p},{q}" for p, q in [*points[:-1], (a - 9, b)])
        return f'<polyline points="{way}" fill="none" stroke="var(--ink)" stroke-width="2"/><path d="{tip}" fill="var(--ink)"/>'

    body = [box(20, 150, 140, 92, "PDF", "a paper"),
            box(212, 60, 238, 122, "Printed words", "each letter and its", "place, from the PDF"),
            box(212, 210, 238, 122, "Page picture", "a layout model finds", "tables and figures"),
            box(502, 16, 326, 92, "Text", "copied, never retyped"),
            box(502, 132, 326, 122, "Tables", "an AI reads the picture; every", "cell is compared with the words", ground=BUTTER, ink=BLACK, soft=BLACK),
            box(502, 278, 326, 122, "Figures, formulas, scans", "an AI reads them; compared where", "the PDF has text, and marked"),
            box(880, 118, 300, 150, "One Markdown file", "contents, printed page numbers,", "what was verified, and what", "to doubt",
                ground=GREEN, ink="#ffffff", soft="#ffffff"),
            arrow((160, 180), (186, 180), (186, 121), (212, 121)), arrow((160, 212), (186, 212), (186, 271), (212, 271)),
            arrow((450, 96), (476, 96), (476, 62), (502, 62)), arrow((450, 157), (502, 157)),
            arrow((450, 230), (502, 230)), arrow((450, 308), (502, 308)),
            arrow((828, 62), (854, 62), (854, 152), (880, 152)), arrow((828, 193), (880, 193)), arrow((828, 339), (854, 339), (854, 234), (880, 234))]
    picture("pipeline", 1200, 416, "How a paper is converted", "\n".join(body))


if __name__ == "__main__":
    for draw in (wordmark, check, tables, files, work, pipeline):
        draw()
