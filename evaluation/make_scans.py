"""Pretend scans of pages whose text is known: pages of converted papers become dirty pictures in a PDF without any text.

    python evaluation/make_scans.py OUT SEED PAGES_PER_LEVEL PAPERS=CONVERTED...      folders: the PDFs, our files of them

Writes OUT/<level>.pdf, to be converted by the app like any paper, and OUT/<level>.true.md with the text the pages really hold."""
import io
import random
import re
import sys
from pathlib import Path

import numpy as np
import scan_errors
from PIL import Image, ImageFilter

from paper2ai import pdf

ENOUGH = 250                 # words on a page
# dots per inch, degrees of tilt, blur, noise, darkness lost, JPEG quality (0: only black and white, as from an old copier)
LEVELS = {"light": (200, 0.5, 0.4, 6, 0.0, 80), "poor": (120, 1.0, 0.6, 16, 0.25, 40), "awful": (90, 1.5, 0.7, 24, 0.35, 25),
          "copy": (110, 1.0, 0.7, 22, 0.0, 0)}


def usable(papers, converted):
    """{paper: its pages with enough words and neither formula nor figure, those with a table first}"""
    found = {}
    for path in sorted(Path(papers).glob("*.pdf")):
        ours = Path(converted) / f"{path.stem}.md"
        if not ours.exists():
            continue
        pages = {n: text for n, text in scan_errors.pages(ours.read_text("utf-8")).items()
                 if "$" not in text and not re.search(r"^>", text, re.M) and len(scan_errors.words(text)) >= ENOUGH}
        if pages:
            found[path] = pages
    return found


def dirty(picture, level, rng):
    _, tilt, blur, noise, pale, quality = LEVELS[level]
    turned = picture.convert("L").rotate(rng.uniform(-tilt, tilt), Image.BICUBIC, fillcolor=255)
    grey = np.asarray(turned.filter(ImageFilter.GaussianBlur(blur)), float)
    grey = 255 - (255 - grey) * (1 - pale) - 12
    grey += np.random.default_rng(rng.randrange(2**32)).normal(0, noise, grey.shape)
    if not quality:
        return Image.fromarray(np.where(grey > 150, 255, 0).astype("uint8"))
    data = io.BytesIO()
    Image.fromarray(grey.clip(0, 255).astype("uint8")).save(data, "JPEG", quality=quality)
    return Image.open(data)


def draw(found, count, rng):
    """`count` pages of as many papers, every third one with a table where there is one."""
    papers = rng.sample(sorted(found), len(found))
    chosen = []
    for path in papers:
        tables = [n for n, text in found[path].items() if re.search(r"^\|", text, re.M)]
        if len(chosen) % 3 == 0 and not tables:
            continue
        chosen.append((path, rng.choice(tables if len(chosen) % 3 == 0 else sorted(found[path]))))
        if len(chosen) == count:
            break
    return chosen


def main(out, seed, count, *folders):
    rng, found = random.Random(int(seed)), {}
    for pair in folders:
        found |= usable(*pair.split("="))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    chosen = draw(found, int(count) * len(LEVELS), rng)
    for i, level in enumerate(LEVELS):          # every level gets its own papers
        pictures, truth = [], []
        for number, (path, page) in enumerate(chosen[i * int(count):(i + 1) * int(count)], 1):
            with pdf.Document(path) as document:
                pictures.append(dirty(document.picture(page, dpi=LEVELS[level][0]), level, rng))
            truth.append(f"<!-- page {number} -->\n<!-- {path.name} p. {page} -->\n{found[path][page]}")
        pictures[0].save(out / f"{level}.pdf", save_all=True, append_images=pictures[1:], resolution=LEVELS[level][0])
        (out / f"{level}.true.md").write_text("\n".join(truth), "utf-8")
        print(level, len(pictures), "pages", sum("|" in t for t in truth), "with a table")


if __name__ == "__main__":
    main(*sys.argv[1:])
