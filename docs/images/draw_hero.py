"""Draws the picture that stands at the top of the README for readers who want no motion (the others get the film of draw_film.py), and
the first figure of the paper: python docs/images/draw_hero.py

Everything in it is real: two pages of Pini et al. 2023 (CC BY 4.0, taken out by take_pages.py), lines of the converted file, and the
question to Claude Haiku 5.5 with its answer. The pictures are drawn in their last state, which tells the whole story; the
movement is only CSS on top. So a viewer that does not animate, or a reader who wants no motion, sees that last state."""

import base64
import json
from html import escape
from pathlib import Path

from draw import BLACK, BUTTER, GREEN, PINK, SKY, code, wide, with_letters, written

HERE = Path(__file__).parent
PINI = json.loads((HERE / "pini-spread.json").read_text("utf-8"))
SPREAD = base64.b64encode((HERE / "pini-spread.png").read_bytes()).decode()
PAGE_WIDTH, PAGE_HEIGHT = 595.276, 790.866 * 0.91
THEMES = {
    "light": {"sheet": "#ffffff", "ink": BLACK, "soft": "#6a6a6a"},
    "dark": {"sheet": "#1f1f1f", "ink": "#fafafa", "soft": "#a8a8a8"},
}
PAGES = {"2124": BUTTER, "2125": PINK}  # each page has its colour: on the paper, in the file and in the answer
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
ANSWER = (
    "The attribute was the quantity of the product in the package: the control group rated it more important (mean rank 29.90) than the "
    "AR group (mean rank 21.10), by a Mann–Whitney U test (U = 202.5, p = 0.03). Cite … p. 2124 … Fig. 3 is on p. 2125."
)
QUESTION = "For which product attribute did the AR group and the control group differ in importance?"
CREDIT = (
    "Pini et al. 2023, CC BY 4.0, cropped. Question to Claude Haiku 5.5 and its answer from the converted file, both shortened."
)

CYCLE, TIMES, OUT = 20, 2, 0.5  # seconds; how often it plays; how long the last state takes to clear
WORDS_FROM, LIFT, TABLE, TEXT, FIGURE, ASK, TELL, MARK = 1.8, 4.3, 5.6, 6.9, 8.5, 10.6, 11.6, 13.4

WIDE = {
    "name": "hero",
    "size": (1200, 760),
    "sheet": (560, 0),
    "slide": (640, 0),
    "headline": (148, 78, 46),
    "places": {"2124": (150, 116, 0.756), "2125": (600, 116, 0.756)},
    "cuts": {"table": (32, 88, 1.3122), "text": (32, 230, 1.976), "chart": (32, 400, 1.16)},
    "tags": {"2124": (448, 32), "2125": (448, 400)},
    "over": (32, 63, 36),
    "credit": (32, 706, 14.5, 500),
    "left": 596,
    "width": 568,
    "top": 63,
    "mono": 16,
    "lead": 23.4,
    "rows": 4,
    "bars": 3,
    "sans": 19,
    "ask": 543,
}
PHONE = {
    "name": "hero-phone",
    "size": (640, 1546),
    "sheet": (0, 700),
    "slide": (0, 850),
    "headline": (40, 70, 29),
    "places": {"2124": (80, 110, 0.806), "2125": (80, 740, 0.806)},
    "cuts": {"table": (24, 88, 1.566), "text": (24, 212, 2.3585), "chart": (24, 409, 1.1)},
    "tags": {"2124": (536, 32), "2125": (420, 409)},
    "over": (24, 63, 38),
    "credit": (420, 474, 16.5, 200),
    "left": 24,
    "width": 592,
    "top": 758,
    "mono": 19.6,
    "lead": 29,
    "rows": 2,
    "bars": 1,
    "sans": 23.5,
    "ask": 1240,
}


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

    def pulse(self, at):
        """Look here: the tag grows for a moment."""
        return self.play((0, "transform:none"), (at, "transform:none"), (at + 0.25, "transform:scale(1.35)"), (at + 0.75, "transform:none"),
                         (CYCLE, "transform:none"))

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
            f"animation-timing-function:cubic-bezier(.4,0,.2,1)}}.p{{transform-box:fill-box;transform-origin:100% 50%}}.m{{transform-box:fill-box;transform-origin:50% 50%}}{frames}"
            "svg:target .a{animation:none}}"
        )  # hero-light.svg#still does not move


def group(inner, *classes):
    return f'<g class="a {" ".join(classes)}">{inner}</g>'


def tag(x, y, page, size, *moves):
    """The number of a page on its colour."""
    width = wide(page, size, 800) + size * 0.8
    return group(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{size * 1.6:.1f}" fill="{PAGES[page]}"/>'
                 + written(x + size * 0.4, y + size * 1.17, page, size, BLACK, 800), "m", *moves)


def marks(words, colour, opacity=1):
    d = "".join(f"M{x - 1:.1f} {y - 1:.1f}h{right - x + 2:.1f}v{bottom - y + 2:.1f}H{x - 1:.1f}z" for x, y, right, bottom in words)
    return f'<path d="{d}" fill="{colour}" fill-opacity="{opacity}"/>'


def cutting(name, layout, film):
    """A piece of a page at its place in the last picture. In the film it comes from its place on the page."""
    crop, (x, y, scale) = PINI["crops"][name], layout["cuts"][name]
    left, top, right, bottom = crop["box"]
    if name == "table" and layout["rows"] == 2:
        bottom = 125
    if name == "text":
        left = 300  # the right column alone
    inner = [f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}" fill="#fff"/>']
    inner += [
        f'<path d="{d}" fill="{fill or "none"}"'
        + (f' stroke="{stroke}" stroke-width="{max(width, 0.6)}"' if stroke else "")
        + "/>"
        for d, fill, stroke, width in crop["shapes"]
    ]
    inner += [f'<use href="#g{letter}" x="{a}" y="{b}"/>' for letter, a, b in crop["letters"]]
    if name == "text":  # the three values of the answer, under the letters
        found = [word[1:] for word in crop["words"] if any(value in word[0] for value in ("202.5", "29.90", "21.10"))]
        inner.insert(1, group(marks(found, BUTTER), film.show(TEXT)))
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
    body = []
    for i, (name, (x, y, scale)) in enumerate(layout["places"].items()):
        page = [
            f'<svg x="{x}" y="{y}" width="{PAGE_WIDTH * scale:.1f}" height="{PAGE_HEIGHT * scale:.1f}" '
            f'viewBox="{PAGE_WIDTH * i} 0 {PAGE_WIDTH} {PAGE_HEIGHT}"><use href="#spread"/></svg>'
        ]
        words, step = PINI["words"][name], 12
        for start in range(0, len(words), step):
            at = WORDS_FROM + (1.7 * start / len(words) if not i else 0.4 + 1.3 * start / len(words))
            page.append(
                f'<g transform="translate({x} {y}) scale({scale})">{group(marks(words[start : start + step], BUTTER, 0.5), film.show(at, 0.12))}</g>'
            )
        body.append("".join(page))
    if layout is WIDE:
        x, y, scale = layout["places"]["2125"]
        body.append(f'<path d="M{x} {y}v{PAGE_HEIGHT * scale:.1f}" stroke="#c9c9c9"/>')
    x, y, size = layout["headline"]
    first, second = "A PDF is made for printing.", "paper2ai makes it readable for your AI."
    return (
        f'<g class="a {film.only(0.15, LIFT)}" opacity="0">{"".join(body)}</g>'
        f'<g class="a {film.only(0.3, WORDS_FROM, 0.25)}" opacity="0">{written(x, y, first, size, "#ffffff", 800)}</g>'
        f'<g class="a {film.only(WORDS_FROM + 0.2, LIFT, 0.25)}" opacity="0">{written(x, y, second, size, "#ffffff", 800)}</g>'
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

    def page(self, words, page, at):
        """The mark of a page in the file, its printed number on the colour of that page."""
        size, y = self.layout["mono"], self.y
        x = self.left + words.index(page) * self.step
        mark = group(f'<rect x="{x - 5:.1f}" y="{y - size * 1.05:.1f}" width="{4 * self.step + 10:.1f}" height="{size * 1.45:.1f}" '
                                 f'fill="{PAGES[page]}"/>{code(x, y, page, size, BLACK, 700)}', "m", self.film.pulse(MARK + 0.9 + 0.35 * (page == "2125")))
        self.behind.append(group(mark, self.film.show(at)))
        self.line(words.replace(page, "    "), at, 0.3, "soft")

    def line(self, words, at, takes=0.4, fill="ink"):
        size = self.layout["mono"]
        self.body.append(code(self.left, self.y, words, size, self.colours[fill]))
        self.patch(self.y, len(words) * self.step, self.layout["lead"], at, takes)
        self.y += self.layout["lead"]
        return self.y - self.layout["lead"]

    def cut(self, at):
        """Lines of the file are left out here."""
        size = self.layout["mono"]
        dots = code(self.left, round(self.y - size * 0.42, 1), "…", size, self.colours["soft"])
        self.body.append(group(dots, self.film.show(at)))
        self.y += self.layout["lead"] * 0.72

    def carry(self, crop, word, line, y, at):
        """A value that flies from the cutting to its place in the line."""
        x, top, scale = self.layout["cuts"][crop]
        box, size = PINI["crops"][crop]["box"], self.layout["mono"]
        left = PINI["crops"][crop]["box"][0]
        left = 300 if crop == "text" else left
        spot = next(w for w in PINI["crops"][crop]["words"] if word in w[0])
        a, b = (spot[1] + spot[3]) / 2, (spot[2] + spot[4]) / 2
        from_x, from_y = x + (a - left) * scale, top + (b - box[1]) * scale
        width, to_x = len(word) * self.step, self.left + line.index(word) * self.step
        move = self.film.fly(at, 0.6, from_x - to_x - width / 2, from_y - y + size * 0.3)
        self.chips.append(
            f'<g class="a {move}" opacity="0"><rect x="{to_x - 5:.1f}" y="{y - size:.1f}" width="{width + 10:.1f}" height="{size * 1.35:.1f}" fill="{BUTTER}"/>'
            f'{code(round(to_x, 1), y, word, size, BLACK, 700)}</g>'
        )


def file_lines(sheet):
    layout, lead = sheet.layout, sheet.layout["lead"]
    sheet.body.append(written(sheet.left, sheet.y, "The file your AI reads", layout["over"][2], sheet.colours["ink"], 800))
    sheet.y += lead * 1.75
    sheet.page("<!-- page 8, printed 2124 -->", "2124", TABLE - 0.25)
    sheet.cut(TABLE - 0.1)
    for i, row in enumerate(ROWS[: layout["rows"]]):
        sheet.line(row, TABLE + 0.22 * i)
    sheet.cut(TEXT - 0.1)
    lines = wrap(SENTENCE, lambda words: len(words) * sheet.step <= layout["width"] + 1)
    for i, line in enumerate(lines):
        at = TEXT + 0.17 * i
        y = sheet.line(line, at, 0.3)
        for value in ("202.5", "29.90", "21.10"):
            if value in line:
                sheet.carry("text", value, line, y, at)
    sheet.y += lead * 0.5
    sheet.page("<!-- page 9, printed 2125 -->", "2125", FIGURE - 0.25)
    sheet.cut(FIGURE - 0.1)
    sheet.line(
        "> | Factor | AR (mean rank) | Controllo (mean rank) | …"
        if layout is WIDE
        else "> | Factor | AR (mean rank) | Controllo (mean … |",
        FIGURE,
        fill="soft",
    )
    for i, (name, one, two, star) in list(enumerate(CHART))[-layout["bars"] :]:
        sheet.line(f"> | {name} | {one} | {two} | {star or ''} |", FIGURE + 0.5 + 0.25 * (i - 3 + layout["bars"]))


def bar_top(d):
    numbers = [float(n) for n in d.replace("M", " ").replace("L", " ").replace("Z", " ").split()]
    return (min(numbers[::2]) + max(numbers[::2])) / 2, min(numbers[1::2])


def estimates(layout, film):
    """The height of each bar, read off the axis."""
    x, y, scale = layout["cuts"]["chart"]
    left, top, *_ = PINI["crops"]["chart"]["box"]
    bars = [bar_top(shape[0]) for shape in PINI["crops"]["chart"]["shapes"] if shape[1]][:6]
    body, size = [], 14
    for i, (value, (a, b)) in enumerate(zip([v for _, one, two, _ in CHART for v in (one, two)], bars)):
        a, b, half = x + (a - left) * scale, y + (b - top) * scale, len(value) * 0.3 * size
        body.append(group(f'<rect x="{a - half - 3:.1f}" y="{b - 19:.1f}" width="{2 * half + 6:.1f}" height="17" fill="#fff"/>'
                          + code(round(a - half, 1), round(b - 5.5, 1), value, size, BLACK, 700), film.show(FIGURE - 0.2 + 0.08 * i)))
    return "".join(body)


def answer(sheet):
    """Question and answer on their own field. Each page the answer names has the colour of that page."""
    layout, film, size = sheet.layout, sheet.film, sheet.layout["sans"]
    lead, x, (width, height) = size * 1.36, layout["left"], layout["size"]
    left, body, y = layout["sheet"][0], [], layout["ask"] + size * 2.1
    for line in wrap(QUESTION, lambda words: wide(words, size * 1.12, 800) <= layout["width"]):
        body.append(written(x, y, line, size * 1.12, BLACK, 800))
        y += lead * 1.04
    body, y = [group("".join(body), film.show(ASK + 0.4))], y + lead * 0.28
    for i, line in enumerate(wrap(ANSWER.replace(" = ", "\u00a0=\u00a0"), lambda words: wide(words.replace("\u00a0", " "), size) <= layout["width"])):
        line, drawn = line.replace("\u00a0", " "), ""
        for page, colour in PAGES.items():
            if (named := f"p. {page}") in line:
                at = x + wide(line[: line.index(named)], size)
                box = f'<rect x="{at - 3:.1f}" y="{y - size:.1f}" width="{wide(named, size) + 6:.1f}" height="{size * 1.36:.1f}" fill="{colour}"/>'
                drawn += group(box, "m", film.pulse(MARK + 0.35 * (page == "2125")))
        body.append(group(drawn + written(x, y, line, size, BLACK), film.show(TELL + 0.3 * i)))
        y += lead
    print("  the answer ends at", round(y - lead), "of", height)
    ground = f'<rect x="{left}" y="{layout["ask"]}" width="{width - left}" height="{height - layout["ask"]}" fill="{SKY}"/>'
    return group(ground, film.show(ASK, 0.35)) + "".join(body)


def hero(layout):
    for theme, colours in THEMES.items():
        film, (width, height) = Film(), layout["size"]
        sheet = Sheet(layout, colours, film)
        file_lines(sheet)
        told = answer(sheet)
        x, y = layout["sheet"]
        paper = (
            f'<g class="a {film.slide(LIFT + 0.1, 0.8, *layout["slide"])}"><rect x="{x}" y="{y}" width="{width - x}" height="{height - y}" fill="{colours["sheet"]}"/>'
            + "".join(sheet.behind + sheet.body)
            + "</g>"
        )
        a, b, size, fits = layout["credit"]
        credit = "".join(
            written(a, b + size * 1.35 * i, line, size, "#ffffff")
            for i, line in enumerate(wrap(CREDIT, lambda words: wide(words, size) <= fits))
        )
        over = written(*layout["over"][:2], "The printed pages", layout["over"][2], "#ffffff", 800)
        tags = "".join(tag(*at, page, 24, film.pulse(MARK + 1.8 + 0.35 * i)) for i, (page, at) in enumerate(layout["tags"].items()))
        cuts = "".join(cutting(name, layout, film) for name in layout["cuts"])
        outlines = "".join(f'<path id="g{name}" d="{d}"/>' for name, d in PINI["outlines"].items())
        image = f'<image id="spread" href="data:image/png;base64,{SPREAD}" width="{PAGE_WIDTH * 2}" height="{PAGE_HEIGHT}" preserveAspectRatio="none"/>'
        drawn = (
            f'<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(TITLE)}">\n'
            f'<style>CSS</style><defs>{outlines}{image}</defs>\n<rect width="{width}" height="{height}" fill="{GREEN}"/>\n{pages(layout, film)}\n'
            f"{group(over + credit + tags, film.show(LIFT + 0.8))}\n{cuts}\n{estimates(layout, film)}\n{paper}\n{''.join(sheet.chips)}\n{told}\n</svg>\n"
        )
        (HERE / f"{layout['name']}-{theme}.svg").write_text(with_letters(drawn.replace("CSS", film.css(), 1)), "utf-8")
        print(layout["name"], theme, "ends at", round(sheet.y), "of", height, len(film.names), "movements")


if __name__ == "__main__":
    for shape in (WIDE, PHONE):
        hero(shape)
