"""Draws the pictures of the README and the paper, each for light and dark pages: python docs/images/draw.py

Every number stands in evaluation/RESULTS.md. The table in the first picture is Table 3 of Pini et al. 2023 (CC BY 4.0), cropped;
the blue boxes are the words and places its PDF stores, and the message is the program's own (docs/paper/planted_example.py)."""
import base64
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
SANS = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
THEMES = {"light": {"ground": "#ffffff", "ink": "#191919", "soft": "#5f6368", "line": "#d5d8dc", "ours": "#257de0", "other": "#b4b9c0",
                    "tint": "#eaf3fe", "pencil": "#c9302f", "good": "#006c10"},
          "dark": {"ground": "#0d1117", "ink": "#efefef", "soft": "#a3a9b1", "line": "#343a42", "ours": "#338ced", "other": "#666d76",
                   "tint": "#10243c", "pencil": "#ff7b72", "good": "#3fb950"}}
WORDS = json.loads((HERE / "pini-table-3.words.json").read_text("utf-8"))       # [word, left, top, width, height] in points


def text(x, y, words, size=20, fill="ink", weight=400, anchor="start", font=SANS):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="var(--{fill})" '
            f'text-anchor="{anchor}" xml:space="preserve">{escape(words)}</text>')


def picture(name, width, height, title, body):
    for theme, colours in THEMES.items():
        drawn = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">'
                 f"\n{body}\n</svg>\n")
        for colour, value in colours.items():             # not as CSS variables, which Typst does not know
            drawn = drawn.replace(f"var(--{colour})", value)
        (HERE / f"{name}-{theme}.svg").write_text(drawn, "utf-8")


def wordmark():
    parts, x, body = (("paper", 176), ("2", 40), ("ai", 60)), 8, []
    for part, width in parts:
        body.append(f'<rect x="{x}" y="14" width="{width}" height="68" fill="none" stroke="var(--ours)" stroke-width="2.5"/>'
                    + text(x + width / 2, 64, part, 58, weight=700, anchor="middle"))
        x += width + 8
    picture("wordmark", x, 96, "paper2ai", "\n".join(body))


def check():
    """One wrong digit on its way through the check."""
    scale, left, top = 1.56, 30, 64
    image = base64.b64encode((HERE / "pini-table-3.png").read_bytes()).decode()
    at = lambda x, y: (left + x * scale, top + y * scale)          # noqa: E731
    page = [f'<rect x="{left - 10}" y="{top - 8}" width="{374 * scale + 20}" height="{123 * scale + 16}" fill="#fff" stroke="var(--line)"/>',
            f'<image href="data:image/png;base64,{image}" x="{left}" y="{top}" width="{374 * scale}" height="{123 * scale}"/>']
    for word, x, y, width, height in WORDS:
        a, b = at(x - .8, y - .8)
        page.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{(width + 1.6) * scale:.1f}" height="{(height + 1.6) * scale:.1f}" fill="none" '
                    f'stroke="#257de0" stroke-width="{3 if word == "4.16" else 1}"/>')
    rows = [("", "M (SD)", "Mdn", "U", "p"), ("Technology, exp.", "2.93 (0.31)", "3", "320", "0.89"),
            ("Technology, control", "2.91 (0.35)", "2.91", "320", "0.89"), ("Quality, exp.", "", "4", "352.5", "0.43"),
            ("Quality, control", "4.02 (0.63)", "4", "352.5", "0.43")]
    columns, table = (660, 852, 992, 1062, 1136), []
    for i, row in enumerate(rows):
        y = 90 + 38 * i
        table.append(f'<line x1="660" x2="1180" y1="{y + 13}" y2="{y + 13}" stroke="var(--line)"/>')
        table += [text(x, y, cell, 19, "soft" if not i or not j else "ink") for j, (x, cell) in enumerate(zip(columns, row)) if cell]
    y = 90 + 38 * 3
    table += [text(852, y, "4.18", 19), text(893, y, "(0.77)", 19),
              f'<ellipse cx="872" cy="{y - 7}" rx="29" ry="17" fill="none" stroke="var(--pencil)" stroke-width="2.5"/>',
              f'<line x1="848" x2="896" y1="{y - 1}" y2="{y - 13}" stroke="var(--pencil)" stroke-width="2.5"/>',
              text(796, y, "4.16", 21, "pencil", 700)]
    below = [text(30, 338, "The check compares every cell with the words at its place", 21, weight=600),
             '<rect x="20" y="356" width="1160" height="50" fill="var(--tint)"/>',
             text(36, 388, "Row 4, column 3: '4.18 (0.77)' has '4.16' in the PDF's own text", 19, font=MONO),
             text(30, 446, "The AI reads the table again, and only what agrees with the page is called verified", 21, weight=600),
             text(36, 484, "| Exploratory behavior: quality | Experimental group | 4.16 (0.77) | 4 | 352.5 | 0.43 |", 19, font=MONO),
             text(36, 512, "| Exploratory behavior: quality | Control group | 4.02 (0.63) | 4 | 352.5 | 0.43 |", 19, font=MONO),
             text(1180, 552, "Table 3 of Pini et al. 2023, CC BY 4.0, cropped. The wrong digit was planted for this picture.", 15, "soft", anchor="end")]
    body = [text(30, 36, "The page, with the words its PDF stores", 21, weight=600), text(660, 36, "What the AI read in the picture", 21, weight=600),
            *page, *table, *below]
    picture("check", 1200, 566, "A table on the page, the AI's reading of it with one wrong digit, the message of the check, and the corrected rows",
            "\n".join(body))


RIGHT = (("paper2ai, Claude Sonnet", 94.3, 99.4, 5, 1), ("paper2ai, Claude Haiku", 93.8, 97.7, 4, 3),
         ("The PDF given to Claude Sonnet,", 98.3, 99.4, 3, 1), ("MinerU 4.4.6", 86.4, 78.6, 24, 37), ("Marker 2.2.1", 51.1, 50.3, 86, 86),
         ("MarkItDown 0.1.10", 11.4, 18.5, 156, 141))


def tables():
    body = [text(30, 34, "Tables that are right, in papers nobody had opened before", 22, weight=600)]
    for x, name in ((330, "First test: 176 tables, 59 papers"), (770, "Second test: 173 tables, 60 papers")):
        body += [text(x, 78, name, 18, weight=600), text(x + 390, 78, "silent errors", 16, "soft", anchor="end"),
                 f'<line x1="{x}" x2="{x}" y1="92" y2="392" stroke="var(--line)"/>']
    for i, (name, *shares, first, second) in enumerate(RIGHT):
        y = 98 + 49 * i
        ours = name.startswith("paper2ai")
        body.append(text(314, y + 17 - (10 if name.endswith(",") else 0), name, 18, weight=600 if ours else 400, anchor="end"))
        if name.endswith(","):
            body.append(text(314, y + 29, "one table a question", 18, anchor="end"))
        for x, share, silent in ((330, shares[0], first), (770, shares[1], second)):
            width = share * 2.5
            body += [f'<path d="M{x} {y}h{width - 4:.1f}q4 0 4 4v16q0 4 -4 4h-{width - 4:.1f}z" fill="var(--{"ours" if ours else "other"})"/>',
                     text(x + width + 8, y + 18, f"{share}%", 18, weight=600 if ours else 400),
                     text(x + 390, y + 18, str(silent), 18, weight=600 if ours else 400, anchor="end")]
    body.append(text(30, 424, "Judged against the printed page and the authors' LaTeX, without names of tools. Silent errors: wrong tables that the "
                     "file does not mark.", 15, "soft"))
    picture("tables", 1200, 440, "Share of right tables for six ways of reading them, in two tests", "\n".join(body))


def pipeline():
    def box(x, y, width, height, title, *lines, main=False):
        colours = ("tint", "ours") if main else ("ground", "line")
        return "\n".join([f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="var(--{colours[0]})" stroke="var(--{colours[1]})" '
                          f'stroke-width="{2 if main else 1.5}"/>', text(x + 16, y + 32, title, 20, weight=600),
                          *(text(x + 16, y + 60 + 25 * i, line, 17, "soft") for i, line in enumerate(lines))])

    def arrow(*points):
        (x, y), (a, b) = points[-2:]
        tip = f"M{a} {b}l-9 -5v10z" if a > x else f"M{a} {b}l-5 -9h10z"
        return (f'<polyline points="{" ".join(f"{p},{q}" for p, q in points)}" fill="none" stroke="var(--soft)" stroke-width="1.5"/>'
                f'<path d="{tip}" fill="var(--soft)"/>')

    body = [box(20, 150, 150, 92, "PDF", "a paper"),
            box(215, 60, 235, 118, "Printed words", "each letter and its", "place, from the PDF"),
            box(215, 214, 235, 118, "Page picture", "a layout model finds", "tables and figures"),
            box(500, 20, 330, 92, "Text", "copied, never retyped"),
            box(500, 132, 330, 118, "Tables", "an AI reads the picture; every cell", "is compared with the words", main=True),
            box(500, 270, 330, 118, "Figures, formulas, scans", "an AI reads them; compared where", "the PDF has text, and marked"),
            box(880, 122, 300, 142, "One Markdown file", "contents, printed page numbers,", "what was verified, and what", "to doubt"),
            arrow((170, 180), (192, 180), (192, 119), (215, 119)), arrow((170, 212), (192, 212), (192, 273), (215, 273)),
            arrow((450, 100), (475, 100), (475, 66), (500, 66)), arrow((450, 150), (500, 150)),
            arrow((450, 236), (500, 236)), arrow((450, 316), (500, 316)),
            arrow((830, 66), (855, 66), (855, 152), (880, 152)), arrow((830, 191), (880, 191)), arrow((830, 330), (855, 330), (855, 236), (880, 236))]
    picture("pipeline", 1200, 408, "How a paper is converted", "\n".join(body))


if __name__ == "__main__":
    for draw in (wordmark, check, tables, pipeline):
        draw()
