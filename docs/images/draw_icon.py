"""Draws the icon of the app, a page on which "ai" is marked, for places that need a small square: python docs/images/draw_icon.py
Everywhere else the logo is the boxed name (`wordmark` in draw.py).

- src/paper2ai/web/icon.png: the app's icon, with the margin that icons have on a Mac; `launcher.py` makes the other kinds from it
- the picture in the browser tab, written into src/paper2ai/web/page.html: for 16 pixels, so without margin and lines
- docs/images/social.png: for GitHub (Settings, Social preview), shown when somebody shares a link to the project; with the boxed name
Needs Google Chrome, which turns the drawings into pictures; its path is in CHROME."""
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

from draw import BLACK, BUTTER, GREEN, PINK, wide, with_letters, written
from PIL import Image

HERE = Path(__file__).parent
WEB = HERE.parents[1] / "src/paper2ai/web"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
WHITE, LINE = "#ffffff", "#b9cbc3"


def rect(x, y, width, height, fill, more=""):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"{more}/>'


def sheet(x, y, width, height, fold):
    return (f'<path d="M{x} {y}h{width - fold}l{fold} {fold}v{height - fold}h{-width}z" fill="{WHITE}"/>'
            f'<path d="M{x + width - fold} {y}v{fold}h{fold}z" fill="{PINK}"/>')


def icon():
    return (rect(100, 100, 824, 824, GREEN, ' rx="186"') + sheet(232, 176, 560, 672, 150) + rect(300, 262, 250, 44, LINE)
            + rect(300, 344, 424, 44, LINE) + rect(172, 432, 680, 336, BUTTER) + written(517, 730, "ai", 410, BLACK, 800, "middle"))


def tab():
    return (rect(0, 0, 1024, 1024, GREEN, ' rx="200"') + sheet(150, 64, 724, 896, 210) + rect(44, 340, 936, 500, BUTTER)
            + written(519, 786, "ai", 610, BLACK, 800, "middle"))


def social():
    """The boxed logo, not the icon: that one is only for places that need a small square."""
    size, gap = 160, 22
    parts = (("paper", GREEN, WHITE), ("2", BUTTER, BLACK), ("ai", PINK, BLACK))
    widths = [wide(part, size, 800) + .64 * size for part, *_ in parts]
    x, body = (1280 - sum(widths) - 2 * gap) / 2, []
    for (part, ground, ink), width in zip(parts, widths):
        body.append(rect(round(x), 162, round(width), 256, ground) + written(x + .33 * size, 340, part, size, ink, 800))
        x += width + gap
    body.append(written(640, 508, "Papers your AI can read, search and cite.", 50, BLACK, 800, "middle"))
    return rect(0, 0, 1280, 640, WHITE) + "".join(body)


def svg(body, width=1024, height=1024):
    return with_letters(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">{body}</svg>')


def png(drawing, width, height, target):
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "page.html").write_text(f'<style>body{{margin:0}}svg{{display:block;width:{width}px;height:{height}px}}</style>{drawing}', "utf-8")
        subprocess.run([CHROME, "--headless=new", f"--user-data-dir={folder}/chrome", "--hide-scrollbars", "--default-background-color=00000000",
                        f"--window-size={width},{height}", f"--screenshot={target}", f"file://{folder}/page.html"], check=True, capture_output=True)
    Image.open(target).save(target, optimize=True)


if __name__ == "__main__":
    png(svg(icon()), 1024, 1024, WEB / "icon.png")
    png(svg(social(), 1280, 640), 1280, 640, HERE / "social.png")
    page = WEB / "page.html"
    link = f'<link rel="icon" href="data:image/svg+xml,{quote(svg(tab()), safe=" =:/,;()-.")}">'
    text, found = re.subn(r'<link rel="icon" href="[^"]*">', lambda _: link, page.read_text("utf-8"))
    assert found == 1, "the tab picture has no place in page.html"
    page.write_text(text, "utf-8")
