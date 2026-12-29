"""Draws the film at the top of the README, for wide and phone screens: python docs/images/draw_film.py

One camera moves over two real pages of Pini et al. 2023 (CC BY 4.0), one idea a scene, each scene on its own colour. The wrong 27
is planted, and the film says so; the check of the program finds it: "Row 2, column 4: '27' has '22' in the PDF's own text".
The movement is only CSS. It plays twice and rests on the last scene, which is also how it is drawn. Readers who want no
motion get the pictures of draw_hero.py instead; the README chooses."""
from html import escape
from pathlib import Path

from draw import BLACK, BUTTER, GREEN, PINK, SKY, TOMATO, code, wide, with_letters, written
from draw_hero import ANSWER, CHART, PAGE_HEIGHT, PAGE_WIDTH, PINI, QUESTION, SENTENCE, SPREAD, bar_top, wrap

HERE = Path(__file__).parent
LONG, WHITE = 34.6, "#ffffff"
FLOW, SNAP = "cubic-bezier(.65,0,.2,1)", "cubic-bezier(.2,.9,.3,1.25)"
TEXT, TABLE, CHARTS, ASK, CITE, END = 3.4, 9.0, 16.2, 21.4, 25.8, 30.8      # when each scene begins
TITLE = ("A film in six scenes about two pages of a real paper: its text is copied, a wrong digit in a table is found, a chart becomes "
         "numbers, an AI answers a question from the file and names page 2124, and the camera goes to that page and the sentence.")
names = {}                                      # movements of the film that is being drawn

# Points of the paper (in points of the PDF) and where in the picture they stand: x, y, scale, to x, to y
WIDE = {
    "name": "film", "size": (1200, 675),
    "start": (595, 0, .80, 600, 400), "whole": (595, 0, .80, 600, 176), "close": (425.5, 370, 2.16, 300, 338), "cells": (361, 103, 2.9, 600, 176),
    "bars": (PAGE_WIDTH + 377, 168, 1.62, 300, 268), "page": (297.6, 0, .98, 900, 22), "cited": (425.5, 370, 2.16, 900, 338),
    "opening": (136, 104, 66, ["A PDF is made for printing."], ["Your AI needs to read it."]),
    "side": (600, 0, 600, 675), "side from": (600, 0), "under": (0, 352, 1200, 323), "under from": (0, 340),
    "title": (652, 104, 52), "code": (652, 244, 36, 500),
    "check": (48, 424, ["Every cell checked against the PDF."]), "row": (48, 530, 32), "says": (48, 616), "planted": (1152, 650),
    "values": (292, 74, 34), "columns": (652, 950, 1148), "estimate": (652, 616),
    "ask": (70, 118, 46, 33, 1060), "part": "translateX(-600px)", "gone": "translateX(-1200px)", "come": "translateX(1200px)",
    "back": (70, 250, 58, 440), "logo": (150, 170), "line": (494, 42, ["Papers your AI can read, search and cite."]), "credit": (618, 15, 1100),
}
PHONE = {
    "name": "film-phone", "size": (640, 800),
    "start": (595, 0, .5, 320, 420), "whole": (595, 0, .5, 320, 260), "close": (425.5, 370, 2.3, 320, 170), "cells": (417, 103, 2.6, 320, 170),
    "bars": (PAGE_WIDTH + 377, 168, 1.36, 343, 172), "page": (297.6, 0, 1, 320, 12), "cited": (425.5, 370, 2.3, 320, 190),
    "opening": (40, 104, 66, ["A PDF is made", "for printing."], ["Your AI needs", "to read it."]),
    "side": (0, 340, 640, 460), "side from": (0, 460), "under": (0, 340, 640, 460), "under from": (0, 460),
    "title": (40, 414, 50), "code": (40, 530, 34, 560),
    "check": (40, 414, ["Every cell checked", "against the PDF."]), "row": (40, 568, 23), "says": (40, 668), "planted": (600, 772),
    "values": (536, 58, 34), "columns": (40, 430, 600), "estimate": (40, 772),
    "ask": (40, 92, 42, 30, 560), "part": "translateY(400px)", "gone": "translateY(800px)", "come": "translateY(800px)",
    "back": (40, 486, 56, 670), "logo": (92, 210), "line": (462, 46, ["Papers your AI can", "read, search and cite."]), "credit": (706, 17, 540),
}


def move(*frames, ease=FLOW):
    """(second, style) pairs over the whole film; the first and last style also hold before and after."""
    frames = [(0, frames[0][1]), *frames, (LONG, frames[-1][1])]
    body = "".join(f"{at / LONG * 100:.3f}%{{{style}}}" for at, style in frames)
    return names.setdefault((body, ease), f"f{len(names)}")


def g(inner, *moves, origin=None, hidden=True):
    """Each move gets a group of its own, so that they add up."""
    for i, name in enumerate(moves):
        style = f' style="transform-box:fill-box;transform-origin:{origin}"' if origin else ""
        inner = f'<g class="a {name}"{" opacity=\"0\"" if hidden and not i else ""}{style}>{inner}</g>'
    return inner


def seen(start, end=None, rise=14, takes=.45):
    """Comes up from below, and leaves at `end`. Whatever stays until the end of the film leaves with its last breath."""
    end = end or LONG - .5
    return move((start, f"opacity:0;transform:translateY({rise}px)"), (start + takes, "opacity:1;transform:none"),
                (end, "opacity:1;transform:none"), (end + .3, "opacity:0;transform:none"))


def pop(start, end):
    return move((start, "opacity:0;transform:scale(.4)"), (start + .35, "opacity:1;transform:none"), (end, "opacity:1;transform:none"),
                (end + .25, "opacity:0;transform:none"), ease=SNAP)


def rect(x, y, width, height, fill, more=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" fill="{fill}" {more}/>'


# ---- The paper: a picture of both pages, and over it the pieces the film goes close to, with every letter as a sharp outline ----

def piece(name):
    crop = PINI["crops"][name]
    left, top, right, bottom = crop["box"]
    left = 300 if name == "text" else left
    letters = "".join(f'<use href="#g{letter}" x="{a}" y="{b}"/>' for letter, a, b in crop["letters"] if a >= left)
    shapes = "".join(f'<path d="{d}" fill="{fill or "none"}"' + (f' stroke="{line}" stroke-width="{max(thick, .6)}"' if line else "") + "/>"
                     for d, fill, line, thick in crop["shapes"])
    return rect(left, top, right - left, bottom - top, WHITE), shapes + letters


def box(word, near=1.4):
    x, y, right, bottom = word[1:]
    return x - near, y - near, right - x + 2 * near, bottom - y + 2 * near


def paper(at):
    text, table = (PINI["crops"][n]["words"] for n in ("text", "table"))
    veil = move((TEXT + .3, "opacity:0"), (TEXT + 1.2, "opacity:.78"), (ASK + .9, "opacity:.78"), (ASK + .95, "opacity:0"), (CITE + 2.0, "opacity:0"), (CITE + 2.9, "opacity:.78"), (END + .8, "opacity:.78"), (END + .85, "opacity:0"))
    ground, letters = piece("text")
    column = [w for w in text if w[1] > 300]
    rows = {}
    for w in column:
        rows.setdefault(round(w[4] / 12), []).append(w)
    swept = ""
    for i, line in enumerate(sorted(rows.values(), key=lambda r: r[0][2])):
        x, y, right = min(w[1] for w in line), min(w[2] for w in line), max(w[3] for w in line)
        swept += g(rect(x - 1.5, y - 1.8, right - x + 3, 11.4, BUTTER, 'fill-opacity=".75"'),
                   move((TEXT + 1.4 + .42 * i, "opacity:1;transform:scaleX(0)"), (TEXT + 1.85 + .42 * i, "opacity:1;transform:none"),
                        (TABLE - .2, "opacity:1;transform:none"), (TABLE + .2, "opacity:0;transform:none")), origin="0 50%")
    cited = [w for w in column if any(v in w[0] for v in ("202.5", "29.90", "21.10"))]
    named = "".join(g(rect(*box(w), BUTTER), pop(CITE + 1.9 + .2 * i, END + .6), origin="50% 50%") for i, w in enumerate(cited))
    first = f'{ground}{swept}{named}{letters}'

    ground, letters = piece("table")
    body = [w for w in table if w[2] > 95]
    stored = "".join(g(rect(*box(w), "none", f'stroke="{GREEN}" stroke-width=".7"'), pop(TABLE + 1.1 + .05 * i, CHARTS), origin="50% 50%") for i, w in enumerate(body))
    wrong = next(w for w in body if w[0] == "22")
    x, y, width, height = box(wrong, 3)
    alarm = g(rect(x, y, width, height, TOMATO), pop(TABLE + 3.5, TABLE + 5.1), origin="50% 50%") + g(rect(x, y, width, height, BUTTER), pop(TABLE + 5.1, CHARTS), origin="50% 50%")
    second = f"{ground}{alarm}{stored}{letters}"

    ground, letters = piece("chart")
    bars = [bar_top(shape[0]) for shape in PINI["crops"]["chart"]["shapes"] if shape[1]][:6]
    tops = ""
    for i, (value, (a, b)) in enumerate(zip([v for _, one, two, _ in CHART for v in (one, two)], bars)):
        half, size = wide(value, 11.5, 800) / 2, 11.5
        tops += g(rect(a - half - 3, b - 17, 2 * half + 6, 15, PINK) + written(a - half, b - 5.6, value, size, BLACK, 800), pop(CHARTS + 1.3 + .16 * i, END), origin="50% 100%")
    third = f'<g transform="translate({PAGE_WIDTH} 0)">{ground}{letters}{tops}</g>'

    # the printed number of the page, for the last look
    crop = PINI["crops"]["2124"]
    left, top, right, bottom = crop["box"]
    number = g(rect(left, top, right - left, bottom - top, BUTTER), pop(CITE + 1.0, END + .6), origin="50% 50%") + "".join(f'<use href="#g{n}" x="{a}" y="{b}"/>' for n, a, b in crop["letters"])
    sheet = (f'<use href="#spread"/><path d="M{PAGE_WIDTH} 0v{PAGE_HEIGHT:.1f}" stroke="#c9c9c9"/>' + g(rect(0, 0, PAGE_WIDTH * 2, PAGE_HEIGHT, WHITE), veil))

    def look(at_x, at_y, scale, to_x, to_y):
        """The point of the paper that shall stand at a point of the picture."""
        return f"transform:translate({to_x - at_x * scale:.1f}px,{to_y - at_y * scale:.1f}px) scale({scale})"

    start, whole, close, cells, bars_at, back, cited_at = (look(*at[n]) for n in ("start", "whole", "close", "cells", "bars", "page", "cited"))
    camera = move((0, start), (.05, start), (1.2, whole), (TEXT, whole), (TEXT + 1.3, close), (TABLE - .1, close), (TABLE + 1.0, cells),
                  (CHARTS - .1, cells), (CHARTS + 1.2, bars_at), (ASK + .95, bars_at), (ASK + 1, back), (CITE + 2.0, back),
                  (CITE + 3.1, cited_at), (END, cited_at))
    return g(sheet + number + first + second + third, camera, hidden=False)


# ---- The fields that slide in beside it, one for each scene ----

def slab(x, y, width, height, fill, start, end, come, go):
    """A field of colour with what stands on it, sliding in at `start` and out at `end`."""
    away, gone = (f"transform:translate({a}px,{b}px)" for a, b in (come, go))
    return lambda inner: g(rect(x, y, width, height, fill) + inner,
                           move((start, away), (start + .9, "transform:none"), (end, "transform:none"), (end + .8, gone)), hidden=False)


def title(x, y, lines, start, end, size=52, fill=BLACK):
    return "".join(g(written(x, y + size * 1.04 * i, line, size, fill, 800), seen(start + .12 * i, end, 26, .5)) for i, line in enumerate(lines))


def opening(at):
    x, y, size, first, second = at["opening"]
    return title(x, y, first, .05, TEXT - 1.35, size, WHITE) + title(x, y, second, TEXT - 1.15, TEXT + .3, size, WHITE)


def words(at):
    x, y, big = at["title"]
    body = title(x, y, ["Every word copied,", "not retyped."], TEXT + .8, TABLE, big, WHITE)
    x, y, lead, fits = at["code"]
    size, step = 22, 13.2
    for i, line in enumerate(wrap(SENTENCE.replace(", …)", ")").replace(" …", ""), lambda w: len(w) * step <= fits)):
        body += g(code(x, y + lead * i, line, size, WHITE), seen(TEXT + 1.5 + .33 * i, TABLE))
    return slab(*at["side"], GREEN, TEXT + .2, TABLE, at["side from"], at["side from"])(body)


def cells(at):
    x, y, lines = at["check"]
    shown = title(x, y, lines, TABLE + .7, CHARTS, at["title"][2])
    x, y, size = at["row"]
    row, high = "", size * 2
    for cell in ("Granola bars", "High", "Experimental group"):
        width = wide(cell, size) + size * 1.25
        row += rect(x, y - size * 1.38, width, high, WHITE) + written(x + size * .62, y, cell, size, BLACK)
        x += width + size * .19
    shown += g(row, seen(TABLE + 1.9, CHARTS))
    for value, fill, ink, start, end in (("27", TOMATO, BLACK, TABLE + 2.4, TABLE + 5.1), ("22", GREEN, WHITE, TABLE + 5.1, CHARTS)):
        shown += g(rect(x, y - size * 1.38, size * 3, high, fill) + written(x + size * 1.5, y + size * .1, value, size * 1.25, ink, 800, "middle"),
                   pop(start, end), origin="50% 50%")
    x, y = at["says"]
    says = ((TABLE + 2.4, TABLE + 3.4, "The AI reads 27."), (TABLE + 3.6, TABLE + 5.0, "The PDF says 22. Read again."), (TABLE + 5.3, CHARTS, "22. Verified."))
    shown += "".join(g(written(x, y, line, 34, BLACK, 800), seen(start, end, 10, .3)) for start, end, line in says)
    shown += g(written(*at["planted"], "Wrong digit planted for this film", 16, BLACK, 400, "end"), seen(TABLE + 2.4, CHARTS))
    return slab(*at["under"], BUTTER, TABLE + .1, CHARTS, at["under from"], at["under from"])(shown)


def values(at):
    x, y, big = at["title"]
    shown = title(x, y, ["Charts become", "numbers."], CHARTS + .8, ASK + .5, big)
    y, lead, size = at["values"]
    for i, row in enumerate([("", "AR", "Control"), *((a, b, c) for a, b, c, _ in CHART)]):
        line = "".join(written(x, y + lead * i, cell, size, BLACK, 800 if i and j else 400, "end" if j else "start")
                       for j, (x, cell) in enumerate(zip(at["columns"], row)) if cell)
        shown += g(line, seen(CHARTS + 1.5 + .4 * i, ASK + .5))
    shown += g(written(*at["estimate"], "~ marks an estimate, read off the axis", 22, BLACK), seen(CHARTS + 3.4, ASK + .5))
    return slab(*at["side"], PINK, CHARTS + .1, ASK + .6, at["side from"], at["side from"])(shown)


def named(x, y):
    return rect(x, y - 45, wide("p. 2124", 40, 800) + 36, 62, BUTTER) + written(x + 18, y, "p. 2124", 40, BLACK, 800)


def asking(at):
    x, y, big, size, fits = at["ask"]
    shown = ""
    for i, line in enumerate(wrap(QUESTION, lambda w: wide(w, big, 800) <= fits)):
        shown += g(written(x, y, line, big, BLACK, 800), seen(ASK + .7 + .15 * i, CITE - .1, 20))
        y += big * 1.09
    y += big * .95
    short = ANSWER.split(" Cite")[0].replace(" = ", "\u00a0=\u00a0")
    for i, line in enumerate(wrap(short, lambda w: wide(w.replace("\u00a0", " "), size) <= fits)):
        shown += g(written(x, y, line.replace("\u00a0", " "), size, BLACK), seen(ASK + 1.6 + .2 * i, CITE - .1))
        y += size * 1.42
    shown += g(named(x, y + 45), pop(ASK + 3.1, CITE - .1), origin="0 50%")
    x, y, size, page = at["back"]
    led = title(x, y, ["Answers that", "lead back to the", "printed page."], CITE + .4, END, size)
    led += g(named(x, page + 45), pop(CITE + 1.2, END), origin="0 50%")
    come, part, gone = (f"transform:{at[n]}" for n in ("come", "part", "gone"))
    slide = move((ASK, come), (ASK + .9, "transform:none"), (CITE, "transform:none"), (CITE + 1, part), (END, part), (END + .8, gone))
    return g(rect(0, 0, *at["size"], SKY), slide, hidden=False) + shown + led


def ending(at):
    """The last state is how the picture is drawn, and where it rests."""
    (width, height), (size, y) = at["size"], at["logo"]
    parts = (("paper", GREEN, WHITE), ("2", BUTTER, BLACK), ("ai", PINK, BLACK))
    widths, gap = [wide(part, size, 800) + .64 * size for part, *_ in parts], size * .12
    x, logo = (width - sum(widths) - 2 * gap) / 2, ""
    for i, ((part, ground, ink), broad) in enumerate(zip(parts, widths)):
        up = f"translateY(-{y + size * 1.7:.0f}px)"
        drop = move((0, f"opacity:0;transform:{up}"), (END + .5 + .16 * i, f"opacity:0;transform:{up}"), (END + .52 + .16 * i, f"opacity:1;transform:{up}"),
                    (END + 1.0 + .16 * i, "opacity:1;transform:none"), ease="cubic-bezier(.3,0,.2,1.12)")
        logo += g(rect(x, y, broad, size * 1.6, ground) + written(x + .32 * size, y + size * 1.12, part, size, ink, 800), drop, hidden=False)
        x += broad + gap
    below = f"transform:translateY({height}px)"
    rise = move((0, below), (END, below), (END + .7, "transform:none"))
    late = [move((0, "opacity:0;transform:translateY(16px)"), (END + at_, "opacity:0;transform:translateY(16px)"), (END + at_ + .5, "opacity:1;transform:none"))
            for at_ in (1.5, 1.8)]
    y, size, lines = at["line"]
    said = "".join(written(width / 2, y + size * 1.1 * i, line, size, "currentColor", 800, "middle") for i, line in enumerate(lines))
    y, size, fits = at["credit"]
    credit = "Pages shown: Pini et al. 2023, Virtual Reality 27, CC BY 4.0, cropped. Answer by Claude Haiku 5.5, shortened."
    small = "".join(written(width / 2, y + size * 1.4 * i, line, size, "currentColor", 400, "middle") for i, line in enumerate(wrap(credit, lambda w: wide(w, size) <= fits)))
    return g(f'<rect class="ground" width="{width}" height="{height}"/>{logo}<g class="ink">{g(said, late[0], hidden=False)}</g>'
             f'<g class="soft">{g(small, late[1], hidden=False)}</g>', rise, hidden=False)


def film(at):
    names.clear()
    width, height = at["size"]
    body = "\n".join(scene(at) for scene in (opening, paper, words, cells, values, asking, ending))
    outlines = "".join(f'<path id="g{n}" d="{d}"/>' for n, d in PINI["outlines"].items())
    image = f'<image id="spread" href="data:image/png;base64,{SPREAD}" width="{PAGE_WIDTH * 2}" height="{PAGE_HEIGHT}" preserveAspectRatio="none"/>'
    css = "".join(f"@keyframes {n}{{{frames}}}.{n}{{animation-name:{n};animation-timing-function:{ease}}}" for (frames, ease), n in names.items())
    css = (".ground{fill:#fff}.ink{color:#121212}.soft{color:#5c5c5c}"
           "@media (prefers-color-scheme:dark){.ground{fill:#1f1f1f}.ink{color:#fafafa}.soft{color:#b0b0b0}}"
           f"@media (prefers-reduced-motion:no-preference){{.a{{animation-duration:{LONG:g}s;animation-iteration-count:2}}{css}svg:target .a{{animation:none}}}}")
    drawn = with_letters(f'<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(TITLE)}">'
                         f"<style>{css}</style><defs>{outlines}{image}</defs>{rect(0, 0, width, height, GREEN)}{body}</svg>\n")
    (HERE / f"{at['name']}.svg").write_text(drawn, "utf-8")
    print(at["name"], len(drawn) // 1024, "KB,", len(names), "movements")


if __name__ == "__main__":
    for shape in (WIDE, PHONE):
        film(shape)
