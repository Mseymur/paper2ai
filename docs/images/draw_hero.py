"""Draws the moving picture at the top of the README, for light and dark, wide and phone screens: python docs/images/draw_hero.py

Everything in it is real: two pages of Pini et al. 2023 (CC BY 4.0, taken out by take_pages.py), lines of the converted file, and the
question and answer of the picture `purpose` in draw.py. The pictures are drawn in their last state, which tells the whole story; the
movement is only CSS on top. So a viewer that does not animate, or a reader who wants no motion, sees that last state."""

import base64
import json
import math
from html import escape
from pathlib import Path

from draw import ANSWER, MONO

HERE = Path(__file__).parent
PINI = json.loads((HERE / "pini-spread.json").read_text("utf-8"))
SPREAD = base64.b64encode((HERE / "pini-spread.png").read_bytes()).decode()
PAGE_WIDTH, PAGE_HEIGHT = 595.276, 790.866 * 0.91
SANS = "Helvetica, Arial, 'Liberation Sans', sans-serif"  # three fonts with the same widths, which WIDTHS holds
WIDTHS = dict(
    zip(
        map(chr, range(32, 127)),
        map(
            int,
            (
                "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 "
                "667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 "
                "556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584"
            ).split(),
        ),
    )
)
PAPER = {"boxes": "#1f6fdc", "pencil": "#c9302f"}  # on the white cuttings, in both themes
THEMES = {
    "light": {
        "field": "#1b62c9",
        "sheet": "#ffffff",
        "ink": "#16191f",
        "soft": "#57616e",
        "line": "#d3dbe6",
        "tint": "#d9e8fc",
        "ours": "#1f6fdc",
        "red": "#c9302f",
    },
    "dark": {
        "field": "#143f83",
        "sheet": "#111a27",
        "ink": "#e9edf3",
        "soft": "#a5afbc",
        "line": "#2b3a4f",
        "tint": "#1f3f6b",
        "ours": "#6aacf7",
        "red": "#ff7b72",
    },
}
TITLE = (
    "Two pages of a real paper, with a table, two columns of text and a chart. Their words become lines of a file that an AI reads, "
    "with printed page numbers. The AI answers a question and names pages 2124 and 2125."
)

ROWS = [
    f"| Granola bars | {value} | {group} group | {count} |"
    for value, group, count in (
        ("High", "Experimental", 22),
        ("High", "Control", 9),
        ("Low", "Experimental", 3),
        ("Low", "Control", 16),
    )
]
SENTENCE = (
    "As for the factors that affected participants’ choices, the quantity of the product in the package was considered more important "
    "(U = 202.5, p = 0.03) for participants in the control group (MeanRank=29.90, …) than participants in the experimental group "
    "(MeanRank = 21.10, …) …"
)
CHART = [("Healthiness", "~29.4", "~21.6", ""), ("Aesthetics", "~22.4", "~28.6", ""), ("Quantity", "~21.1", "~29.9", "*")]
QUESTION = "For which product attribute did the AR group and the control group differ in importance?"
CREDIT = (
    "Pini et al. 2023, CC BY 4.0, cropped. Question to Claude Haiku 5.5 and its answer from the converted file, both shortened."
)

CYCLE, TIMES, OUT = 19, 2, 0.5  # seconds; how often it plays; how long the last state takes to clear
WORDS_FROM, LIFT, TABLE, TEXT, FIGURE, ASK, TELL, MARK = 1.8, 4.1, 5.3, 6.5, 8, 9.7, 10.5, 12

WIDE = {
    "name": "hero",
    "size": (1200, 772),
    "sheet": (572, 0),
    "slide": (640, 0),
    "headline": (150, 78, 42),
    "places": {"2124": (150, 116, 0.756), "2125": (600, 116, 0.756)},
    "cuts": {
        "table": (28, 62, 1.365),
        "text": (0, 211, 1.704),
        "chart": (28, 367, 1.2),
        "2124": (28, 20, 2),
        "2125": (460, 367, 2),
    },
    "over": (102, 43),
    "credit": (28, 708, 13.5, 510),
    "left": 602,
    "width": 556,
    "top": 43,
    "heading": 21,
    "mono": 16.5,
    "lead": 24.5,
    "rows": 4,
    "bars": 3,
    "sans": 18.5,
}
PHONE = {
    "name": "hero-phone",
    "size": (640, 1466),
    "sheet": (0, 640),
    "slide": (0, 840),
    "headline": (40, 70, 33),
    "places": {"2124": (80, 110, 0.806), "2125": (80, 740, 0.806)},
    "cuts": {
        "table": (24, 70, 1.566),
        "text": (0, 198, 2.006),
        "chart": (24, 376, 1.06),
        "2124": (24, 24, 2.2),
        "2125": (408, 376, 2.2),
    },
    "over": (104, 50),
    "credit": (408, 436, 14, 210),
    "left": 24,
    "width": 580,
    "top": 686,
    "heading": 25,
    "mono": 19.6,
    "lead": 29,
    "rows": 2,
    "bars": 1,
    "sans": 23,
}


def wide(words, size):
    return sum(WIDTHS.get(letter, {"…": 1000, "–": 556, "’": 222}.get(letter, 556)) for letter in words) * size / 1000


def wrap(words, fits):
    lines = [""]
    for word in words.split(" "):
        longer = f"{lines[-1]} {word}".strip()
        lines = [*lines[:-1], longer] if fits(longer) or not lines[-1] else [*lines, word]
    return lines


class Film:
    """Keyframes over one common cycle. Each begins and ends with the state in which the thing is drawn."""

    def __init__(self):
        self.names = {}

    def play(self, *frames):
        body = "".join(f"{max(0, min(100, at / CYCLE * 100)):.2f}%{{{style}}}" for at, style in frames)
        return self.names.setdefault(body, f"k{len(self.names)}")

    def show(self, at, takes=0.3):
        return self.play((0, "opacity:1"), (OUT, "opacity:0"), (at, "opacity:0"), (at + takes, "opacity:1"), (CYCLE, "opacity:1"))

    def only(self, start, end, fade=0.35):
        return self.play(
            (0, "opacity:0"),
            (start, "opacity:0"),
            (start + fade, "opacity:1"),
            (end, "opacity:1"),
            (end + fade, "opacity:0"),
            (CYCLE, "opacity:0"),
        )

    def uncover(self, at, takes):
        """For a patch over a line: it shrinks to the right, as if the line were written."""
        return self.play(
            (0, "opacity:0"),
            (OUT, "opacity:1;transform:none"),
            (at, "opacity:1;transform:none;animation-timing-function:linear"),
            (at + takes, "opacity:1;transform:scaleX(0)"),
            (at + takes + 0.02, "opacity:0;transform:scaleX(0)"),
            (CYCLE, "opacity:0"),
        )

    def stroke(self, at, takes):
        return self.play(
            (0, "opacity:1;stroke-dashoffset:0"),
            (OUT, "opacity:0;stroke-dashoffset:0"),
            (OUT + 0.02, "opacity:0;stroke-dashoffset:1"),
            (at, "opacity:0;stroke-dashoffset:1"),
            (at + 0.02, "opacity:1;stroke-dashoffset:1"),
            (at + takes, "opacity:1;stroke-dashoffset:0"),
            (CYCLE, "opacity:1;stroke-dashoffset:0"),
        )

    def travel(self, at, takes, x, y, scale):
        there = f"transform:translate({x:.1f}px,{y:.1f}px) scale({scale:.4f})"
        return self.play(
            (0, "opacity:1;transform:none"),
            (OUT, "opacity:0;transform:none"),
            (OUT + 0.02, f"opacity:0;{there}"),
            (at - 0.02, f"opacity:0;{there}"),
            (at, f"opacity:1;{there}"),
            (at + takes, "opacity:1;transform:none"),
            (CYCLE, "opacity:1;transform:none"),
        )

    def fly(self, at, takes, x, y):
        there = f"transform:translate({x:.1f}px,{y:.1f}px)"
        return self.play(
            (0, "opacity:0"),
            (at, f"opacity:0;{there}"),
            (at + 0.1, f"opacity:1;{there}"),
            (at + takes, "opacity:1;transform:none"),
            (at + takes + 0.25, "opacity:0;transform:none"),
            (CYCLE, "opacity:0"),
        )

    def slide(self, at, takes, x, y):
        away = f"transform:translate({x}px,{y}px)"
        return self.play(
            (0, "transform:none"), (OUT, away), (at, away), (at + takes, "transform:none"), (CYCLE, "transform:none")
        )

    def css(self):
        frames = "".join(f"@keyframes {name}{{{body}}}.{name}{{animation-name:{name}}}" for body, name in self.names.items())
        return (
            f"@media (prefers-reduced-motion:no-preference){{.a{{animation-duration:{CYCLE}s;animation-iteration-count:{TIMES};"
            f"animation-timing-function:cubic-bezier(.4,0,.2,1)}}.p{{transform-box:fill-box;transform-origin:100% 50%}}.s{{stroke-dasharray:1}}{frames}"
            "svg:target .a{animation:none}}"
        )  # hero-light.svg#still does not move


def text(x, y, words, size, fill, weight=400, font=SANS, width=None):
    width = width or (len(words) * 0.6 * size if font == MONO else wide(words, size))
    return (
        f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}" textLength="{width:.1f}" '
        f'xml:space="preserve">{escape(words)}</text>'
    )


def group(inner, *classes):
    return f'<g class="a {" ".join(classes)}">{inner}</g>'


def rings(x, y, width, height, colour, moves):
    """A ring drawn by hand with a pencil: a little more than once round."""
    turn = [(i / 40, 2 * math.pi * (i / 40 * 1.12) - 2.3) for i in range(41)]
    points = [
        (x + width / 2 * (1 + 0.1 * part - 0.05) * math.cos(at), y + height / 2 * (1.08 - 0.16 * part) * math.sin(at))
        for part, at in turn
    ]
    d = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in points)
    return f'<path class="a s {moves}" d="{d}" pathLength="1" fill="none" stroke="{colour}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'


def boxes(words, colour, width):
    d = "".join(
        f"M{x - 0.7:.1f} {y - 0.7:.1f}h{right - x + 1.4:.1f}v{bottom - y + 1.4:.1f}H{x - 0.7:.1f}z"
        for x, y, right, bottom in words
    )
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width:.2f}"/>'


def cutting(name, layout, film):
    """A piece of a page at its place in the last picture. In the film it comes from its place on the page."""
    crop, (x, y, scale) = PINI["crops"][name], layout["cuts"][name]
    left, top, right, bottom = crop["box"]
    if name == "table" and layout["rows"] == 2:
        bottom = 125
    if name == "text" and layout is PHONE:
        left = 231.5
    inner = [f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" fill="#fff"/>']
    inner += [
        f'<path d="{d}" fill="{fill or "none"}"'
        + (f' stroke="{stroke}" stroke-width="{max(width, 0.6)}"' if stroke else "")
        + "/>"
        for d, fill, stroke, width in crop["shapes"]
    ]
    inner += [f'<use href="#g{letter}" x="{a}" y="{b}"/>' for letter, a, b in crop["letters"]]
    marked = crop["words"]
    if name == "text":
        first = next(i for i, word in enumerate(marked) if word[0] == "As")
        marked = marked[first:]
    if name in ("table", "text"):
        inner.append(boxes([word[1:] for word in marked if word[4] < bottom], PAPER["boxes"], 0.8 / scale * 1.2))
    page_x, page_y, page_scale = layout["places"][crop["page"]]
    small = page_scale / scale
    move = film.travel(LIFT, 1, page_x + left * page_scale - small * x, page_y + top * page_scale - small * y, small)
    return group(
        f'<svg x="{x}" y="{y}" width="{(right - left) * scale:.1f}" height="{(bottom - top) * scale:.1f}" '
        f'viewBox="{left} {top} {right - left} {bottom - top}">{"".join(inner)}</svg>',
        move,
    )


def pages(layout, film):
    """The first scene: the open paper, and the words it stores, in the order in which it is read."""
    body, colours = [], PAPER["boxes"]
    for i, (name, (x, y, scale)) in enumerate(layout["places"].items()):
        page = [
            f'<svg x="{x}" y="{y}" width="{PAGE_WIDTH * scale:.1f}" height="{PAGE_HEIGHT * scale:.1f}" '
            f'viewBox="{PAGE_WIDTH * i} 0 {PAGE_WIDTH} {PAGE_HEIGHT}"><use href="#spread"/></svg>'
        ]
        words, step = PINI["words"][name], 12
        for start in range(0, len(words), step):
            at = WORDS_FROM + (1.7 * start / len(words) if not i else 0.4 + 1.3 * start / len(words))
            page.append(
                f'<g transform="translate({x} {y}) scale({scale})">{group(boxes(words[start : start + step], colours, 1), film.show(at, 0.12))}</g>'
            )
        body.append("".join(page))
    if layout is WIDE:
        x, y, scale = layout["places"]["2125"]
        body.append(f'<path d="M{x} {y}v{PAGE_HEIGHT * scale:.1f}" stroke="#c3ccd8"/>')
    x, y, size = layout["headline"]
    first, second = "A PDF is made for printing.", "paper2ai makes it readable for your AI."
    return (
        f'<g class="a {film.only(0.15, LIFT)}" opacity="0">{"".join(body)}</g>'
        f'<g class="a {film.only(0.3, WORDS_FROM, 0.25)}" opacity="0">{text(x, y, first, size, "#fff", 700)}</g>'
        f'<g class="a {film.only(WORDS_FROM + 0.2, LIFT, 0.25)}" opacity="0">{text(x, y, second, size, "#fff", 700)}</g>'
    )


class Sheet:
    """The white half: lines of the file, then the question and the answer."""

    def __init__(self, layout, colours, film):
        self.layout, self.colours, self.film = layout, colours, film
        self.behind, self.body, self.chips, self.at = [], [], [], {}
        self.left, self.y, self.step = layout["left"], layout["top"], layout["mono"] * 0.6

    def patch(self, y, width, height, at, takes):
        self.body.append(
            f'<rect class="a p {self.film.uncover(at, takes)}" opacity="0" x="{self.left - 3}" y="{y - height * 0.78:.1f}" width="{width + 6:.1f}" '
            f'height="{height}" fill="{self.colours["sheet"]}"/>'
        )

    def heading(self, words, at=None):
        drawn = text(self.left, self.y, words, self.layout["heading"], self.colours["ink"], 700)
        self.body.append(group(drawn, self.film.show(at)) if at else drawn)

    def line(self, words, at, takes=0.4, fill="ink"):
        size = self.layout["mono"]
        self.body.append(text(self.left, self.y, words, size, self.colours[fill], font=MONO))
        self.patch(self.y, len(words) * self.step, self.layout["lead"], at, takes)
        self.y += self.layout["lead"]
        return self.y - self.layout["lead"]

    def cut(self, at):
        """Lines of the file are left out here."""
        size = self.layout["mono"]
        dots = text(self.left, round(self.y - size * 0.42, 1), "…", size, self.colours["soft"], font=MONO)
        self.body.append(group(dots, self.film.show(at)))
        self.y += self.layout["lead"] * 0.72

    def carry(self, crop, word, line, y, at, find=None, which=0):
        """A value that flies from the cutting to its place in the line."""
        x, top, scale = self.layout["cuts"][crop]
        box, size = PINI["crops"][crop]["box"], self.layout["mono"]
        left = PINI["crops"][crop]["box"][0]
        if isinstance(find, tuple):
            a, b = find
        else:
            spot = [w for w in PINI["crops"][crop]["words"] if (find or word) in w[0]][which]
            a, b = (spot[1] + spot[3]) / 2, (spot[2] + spot[4]) / 2
        from_x, from_y = x + (a - left) * scale, top + (b - box[1]) * scale
        width, to_x = len(word) * self.step, self.left + line.index(word) * self.step
        move = self.film.fly(at, 0.6, from_x - to_x - width / 2, from_y - y + size * 0.3)
        self.chips.append(
            f'<g class="a {move}" opacity="0"><rect x="{to_x - 5:.1f}" y="{y - size:.1f}" width="{width + 10:.1f}" height="{size * 1.35:.1f}" fill="#fff" '
            f'stroke="{PAPER["boxes"]}" stroke-width="2"/>{text(round(to_x, 1), y, word, size, "#16191f", 700, MONO)}</g>'
        )

    def tint(self, word, line, y, at):
        size = self.layout["mono"]
        self.behind.append(
            f'<rect class="a {self.film.show(at)}" x="{self.left + line.index(word) * self.step - 3:.1f}" y="{y - size:.1f}" '
            f'width="{len(word) * self.step + 6:.1f}" height="{size * 1.35:.1f}" fill="{self.colours["tint"]}"/>'
        )


def file_lines(sheet):
    layout, lead = sheet.layout, sheet.layout["lead"]
    sheet.heading("What your AI reads")
    sheet.y += lead * 1.5
    sheet.at["2124"] = sheet.line("<!-- page 8, printed 2124 -->", TABLE - 0.25, 0.3, "ours")
    sheet.cut(TABLE - 0.1)
    for i, row in enumerate(ROWS[: layout["rows"]]):
        at = TABLE + 0.22 * i
        y = sheet.line(row, at)
        sheet.carry("table", row.split()[-2], row, y, at, which=0)
    sheet.cut(TEXT - 0.1)
    lines = wrap(SENTENCE, lambda words: len(words) * sheet.step <= layout["width"] + 1)
    for i, line in enumerate(lines):
        at = TEXT + 0.17 * i
        y = sheet.line(line, at, 0.3)
        for value in ("202.5", "29.90", "21.10"):
            if value in line:
                sheet.carry("text", value, line, y, at)
                sheet.tint(value, line, y, TELL + 0.3)
    sheet.y += lead * 0.5
    sheet.at["2125"] = sheet.line("<!-- page 9, printed 2125 -->", FIGURE - 0.25, 0.3, "ours")
    sheet.cut(FIGURE - 0.1)
    sheet.line(
        "> | Factor | AR (mean rank) | Controllo (mean rank) | …"
        if layout is WIDE
        else "> | Factor | AR (mean rank) | Controllo (mean … |",
        FIGURE,
        fill="soft",
    )
    bars = [shape for shape in PINI["crops"]["chart"]["shapes"] if shape[1]][:6]
    tops = [bar_top(bar[0]) for bar in bars]
    for i, (name, *values, star) in list(enumerate(CHART))[-layout["bars"] :]:
        row = f"> | {name} | {values[0]} | {values[1]} | {star} |" if star else f"> | {name} | {values[0]} | {values[1]} |  |"
        at = FIGURE + 0.5 + 0.25 * (i - 3 + layout["bars"])
        y = sheet.line(row, at)
        for value, (a, b) in zip(values, tops[2 * i : 2 * i + 2]):
            sheet.carry("chart", value, row, y, at, (a, b - 7))


def bar_top(d):
    numbers = [float(n) for n in d.replace("M", " ").replace("L", " ").replace("Z", " ").split()]
    return (min(numbers[::2]) + max(numbers[::2])) / 2, min(numbers[1::2])


def estimates(layout, film):
    """The height of each bar, read off the axis."""
    x, y, scale = layout["cuts"]["chart"]
    left, top, *_ = PINI["crops"]["chart"]["box"]
    bars = [bar_top(shape[0]) for shape in PINI["crops"]["chart"]["shapes"] if shape[1]][:6]
    body, size = [], 13.5
    for i, (value, (a, b)) in enumerate(zip([v for _, one, two, _ in CHART for v in (one, two)], bars)):
        a, b, at = x + (a - left) * scale, y + (b - top) * scale, FIGURE - 0.2 + 0.08 * i
        if i > 3:
            axis = x + (231 - left) * scale
            body.append(
                f'<path class="a {film.only(at, ASK - 0.5)}" opacity="0" d="M{axis:.1f} {b:.1f}H{a - 20:.1f}" stroke="{PAPER["boxes"]}" '
                f'stroke-width="2" stroke-dasharray="6 4"/>'
            )
        width = len(value) * 0.6 * size
        body.append(
            group(
                f'<rect x="{a - width / 2 - 2:.1f}" y="{b - 18:.1f}" width="{width + 4:.1f}" height="16" fill="#fff"/>'
                + text(round(a - width / 2, 1), round(b - 5, 1), value, size, PAPER["boxes"], 700, MONO),
                film.show(at),
            )
        )
    return "".join(body)


def answer(sheet):
    """Question, answer, and the red pencil that follows the two pages back to where they are printed."""
    layout, colours, film, size = sheet.layout, sheet.colours, sheet.film, sheet.layout["sans"]
    lead, right = size * 1.42, layout["left"] + layout["width"]
    sheet.y += size * 0.5
    sheet.body.append(
        f'<path d="M{sheet.left} {sheet.y - lead * 0.55:.1f}H{right}" stroke="{colours["line"]}" stroke-width="1.5"/>'
    )
    sheet.y += lead * 0.75
    sheet.heading("What it can then tell you", ASK - 0.3)
    sheet.y += lead * 1.15
    fits = lambda words: wide(words, size) <= layout["width"]  # noqa: E731
    for i, line in enumerate(wrap(QUESTION, fits)):
        sheet.body.append(text(sheet.left, round(sheet.y, 1), line, size, colours["soft"]))
        sheet.patch(sheet.y, wide(line, size), lead, ASK + 0.35 * i, 0.35)
        sheet.y += lead
    sheet.y += lead * 0.25
    marks = []
    for i, line in enumerate(wrap(" ".join(ANSWER).replace(" = ", "\u00a0=\u00a0"), fits)):
        line = line.replace("\u00a0", " ")
        sheet.body.append(text(sheet.left, round(sheet.y, 1), line, size, colours["ink"]))
        sheet.patch(sheet.y, wide(line, size), lead, TELL + 0.22 * i, 0.3)
        for page in ("2124", "2125"):
            if f"p. {page}" in line:
                before = wide(line[: line.index(f"p. {page}")], size)
                marks.append((page, sheet.left + before + wide(f"p. {page}", size) / 2, sheet.y - size * 0.33))
        sheet.y += lead
    margin, foot = right + (26 if layout is WIDE else 20), max(y for _, _, y in marks) + size * 1.25
    pencil = [
        rings(x, y, wide("p. 2124", size) + 7, size * 1.75, colours["red"], film.stroke(MARK + 0.35 * i, 0.4))
        for i, (_, x, y) in enumerate(marks)
    ]
    path = "M{:.1f} {:.1f}C{:.1f} {:.1f} {:.1f} {:.1f} {:.1f} {:.1f}V{:.1f}".format(
        marks[-1][1] + 20, foot - 6, margin - 30, foot + 7, margin, foot + 2, margin, foot - 26, sheet.at["2124"] + 16
    )
    pencil.append(
        f'<path class="a s {film.stroke(MARK + 0.8, 0.6)}" d="{path}" pathLength="1" fill="none" stroke="{colours["red"]}" stroke-width="2.5" stroke-linecap="round"/>'
    )
    for i, page in enumerate(("2125", "2124")):
        y, start, end = (
            sheet.at[page],
            *(sheet.left + len(part) * sheet.step for part in ("<!-- page 8, ", "<!-- page 8, printed 2124")),
        )
        tip, level = end + 5.5 * sheet.step, y - layout["mono"] * 0.3
        for d in (
            f"M{margin} {level + 22:.1f}Q{margin} {level:.1f} {margin - 22} {level:.1f}L{tip:.1f} {level - 1:.1f}l9 -6m-9 6l10 5",
            f"M{start:.1f} {y + 6:.1f}Q{(start + end) / 2:.1f} {y + 4:.1f} {end:.1f} {y + 6.5:.1f}",
        ):
            pencil.append(
                f'<path class="a s {film.stroke(MARK + 1.1 + 0.25 * i, 0.4)}" d="{d}" pathLength="1" fill="none" stroke="{colours["red"]}" '
                'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
            )
        a, b, scale = layout["cuts"][page]
        pencil.append(
            rings(
                a + 28.5 * scale / 2,
                b + 7.5 * scale,
                31 * scale,
                17 * scale,
                PAPER["pencil"],
                film.stroke(MARK + 1.6 + 0.25 * i, 0.4),
            )
        )
    return "".join(pencil)


def hero(layout):
    for theme, colours in THEMES.items():
        film, (width, height) = Film(), layout["size"]
        sheet = Sheet(layout, colours, film)
        file_lines(sheet)
        pencil = answer(sheet)
        x, y = layout["sheet"]
        paper = (
            f'<g class="a {film.slide(LIFT + 0.1, 0.8, *layout["slide"])}"><rect x="{x}" y="{y}" width="{width - x}" height="{height - y}" fill="{colours["sheet"]}"/>'
            + "".join(sheet.behind + sheet.body)
            + "</g>"
        )
        a, b, size, fits = layout["credit"]
        credit = "".join(
            text(a, b + size * 1.35 * i, line, size, "#fff")
            for i, line in enumerate(wrap(CREDIT, lambda words: wide(words, size) <= fits))
        )
        over = text(*layout["over"], "The printed pages", layout["heading"], "#fff", 700)
        cuts = "".join(cutting(name, layout, film) for name in PINI["crops"])
        outlines = "".join(f'<path id="g{name}" d="{d}"/>' for name, d in PINI["outlines"].items())
        image = f'<image id="spread" href="data:image/png;base64,{SPREAD}" width="{PAGE_WIDTH * 2}" height="{PAGE_HEIGHT}" preserveAspectRatio="none"/>'
        drawn = (
            f'<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(TITLE)}">\n'
            f'<style>CSS</style><defs>{outlines}{image}</defs>\n<rect width="{width}" height="{height}" fill="{colours["field"]}"/>\n{pages(layout, film)}\n'
            f"{group(over + credit, film.show(LIFT + 0.8))}\n{cuts}\n{estimates(layout, film)}\n{paper}\n{''.join(sheet.chips)}\n{pencil}\n"
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" fill="none" stroke="{colours["line"]}"/>\n</svg>\n'
        )
        (HERE / f"{layout['name']}-{theme}.svg").write_text(drawn.replace("CSS", film.css(), 1), "utf-8")
        print(layout["name"], theme, "ends at", round(sheet.y), "of", height, len(film.names), "movements")


if __name__ == "__main__":
    for shape in (WIDE, PHONE):
        hero(shape)
