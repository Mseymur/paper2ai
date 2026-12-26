"""Takes pages 2124 and 2125 out of the article by Pini et al. 2023 (CC BY 4.0) for the opening picture: once, needs pdftocairo.
python docs/images/take_pages.py PAPER.pdf  writes pini-spread.png (both pages) and pini-spread.json (letters, lines and word boxes of three crops)."""

import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pypdfium2
from PIL import Image

HERE = Path(__file__).parent
PAGES = {"2124": 8, "2125": 9}
CROPS = {
    "table": ("2124", 172, 55, 550, 151),
    "text": ("2124", 232, 331.5, 551, 409),
    "chart": ("2125", 204, 49, 551, 288),
    "2124": ("2124", 47.5, 28.5, 76, 43.5),
    "2125": ("2125", 520, 28.5, 548.5, 43.5),
}  # left, top, right, bottom in points
PAGE_PIXELS = 800
SHOWN = 0.91  # of the height: without the foot of the page, which holds the publisher's sign
SVG, LINK = "{http://www.w3.org/2000/svg}", "{http://www.w3.org/1999/xlink}href"


def colour(value):
    return "#" + "".join(f"{round(float(part) * 2.55):02x}" for part in re.findall(r"([\d.]+)%", value))


def moved(d, matrix):
    """A path with its transform worked in, to two decimals."""
    a, b, c, e, x, y = matrix
    out = []
    for step, points in re.findall(r"([MLCZ])([^MLCZ]*)", d):
        numbers = [float(n) for n in points.split()]
        pairs = zip(numbers[::2], numbers[1::2])
        out.append(step + " ".join(f"{round(a * p + c * q + x, 2):g} {round(b * p + e * q + y, 2):g}" for p, q in pairs))
    return re.sub(r"ZM[-\d. ]+$", "Z", "".join(out))


def drawn(pdf, number):
    """Letters [id, x, y], other shapes [path, fill, stroke, width] and the outlines of the letters."""
    root = ET.fromstring(
        subprocess.run(
            ["pdftocairo", "-svg", "-f", str(number), "-l", str(number), pdf, "-"], check=True, capture_output=True
        ).stdout
    )
    outlines = {
        f"{number}{g.get('id')[5:]}": moved(g[0].get("d", ""), (1, 0, 0, 1, 0, 0))
        for g in root.iter(f"{SVG}g")
        if (g.get("id") or "").startswith("glyph-") and len(g)
    }
    letters = [
        [f"{number}{use.get(LINK)[6:]}", round(float(use.get("x")), 2), round(float(use.get("y")), 2)]
        for use in root.iter(f"{SVG}use")
        if use.get(LINK, "").startswith("#glyph-")
    ]
    inside = {id(p) for defs in root.iter(f"{SVG}defs") for p in defs.iter(f"{SVG}path")}
    shapes = []
    for path in root.iter(f"{SVG}path"):
        if id(path) in inside:
            continue
        matrix = [float(n) for n in re.findall(r"-?[\d.]+", path.get("transform", ""))] or [1, 0, 0, 1, 0, 0]
        fill, stroke = (None if path.get(k, "none") == "none" else colour(path.get(k)) for k in ("fill", "stroke"))
        if {fill, stroke} - {None, "#ffffff"}:
            shapes.append([moved(path.get("d"), matrix), fill, stroke, round(float(path.get("stroke-width", 0)), 2)])
    return letters, shapes, outlines


def words(page):
    """Every word with the box its letters fill: [word, left, top, right, bottom]."""
    text, height, found, letters = page.get_textpage(), page.get_height(), [], []
    for i in range(text.count_chars() + 1):
        letter = text.get_text_range(i, 1) if i < text.count_chars() else " "
        box = text.get_charbox(i) if letter.strip() else None
        if box and letters and (abs(box[1] - letters[-1][2]) > 6 or not letters[-1][1] - 6 < box[0] < letters[-1][3] + 8):
            found, letters = found + [letters], []  # a new line without a space
        if box:
            letters = letters + [(letter, *box)]
        elif letters:
            found, letters = found + [letters], []
    return [
        [
            "".join(c[0] for c in w).replace("\ufffe", "-"),
            min(c[1] for c in w),
            height - max(c[4] for c in w),
            max(c[3] for c in w),
            height - min(c[2] for c in w),
        ]
        for w in found
    ]


def main(pdf):
    paper = pypdfium2.PdfDocument(pdf)
    pages = {name: (drawn(pdf, number), words(paper[number - 1])) for name, number in PAGES.items()}
    crops, used = {}, set()
    for name, (page, left, top, right, bottom) in CROPS.items():
        (letters, shapes, _), boxes = pages[page]
        inside = lambda x, y: left - 6 < x < right and top < y < bottom + 3  # noqa: E731
        kept = [letter for letter in letters if inside(*letter[1:])]
        used |= {letter[0] for letter in kept}
        starts = [[float(n) for n in re.findall(r"-?[\d.]+", shape[0])[:2]] for shape in shapes]
        crops[name] = {
            "page": page,
            "box": [left, top, right, bottom],
            "letters": kept,
            "shapes": [s for s, at in zip(shapes, starts) if inside(*at)],
            "words": [
                [w[0], *(round(n, 1) for n in w[1:])]
                for w in boxes
                if left < w[1] and w[3] < right and top < w[2] and w[4] < bottom
            ],
        }
    outlines = {k: v for (_, _, all_outlines), _ in pages.values() for k, v in all_outlines.items() if k in used}
    everywhere = {name: [[round(n, 1) for n in w[1:]] for w in boxes if w[4] < SHOWN * 790] for name, (_, boxes) in pages.items()}
    (HERE / "pini-spread.json").write_text(
        json.dumps({"outlines": outlines, "crops": crops, "words": everywhere}, ensure_ascii=False, separators=(",", ":")),
        "utf-8",
    )
    pictures = [
        paper[number - 1].render(scale=PAGE_PIXELS / paper[number - 1].get_width()).to_pil().convert("RGB")
        for number in PAGES.values()
    ]
    spread = Image.new("RGB", (PAGE_PIXELS * 2, pictures[0].height), "white")
    for i, picture in enumerate(pictures):
        spread.paste(picture, (PAGE_PIXELS * i, 0))
    packed = io.BytesIO()
    spread.crop((0, 0, spread.width, round(spread.height * SHOWN))).quantize(24, dither=Image.Dither.NONE).save(
        packed, "PNG", optimize=True
    )
    (HERE / "pini-spread.png").write_bytes(packed.getvalue())


if __name__ == "__main__":
    main(sys.argv[1])
