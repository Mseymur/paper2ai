"""A made-up table that shows whether an AI is ready and good enough, before a real paper is sent to it."""
import random
import time
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

from . import pdf, visuals

ROWS, SCORES = 14, 4
SIZE, LINE, COLUMN, EDGE = 20, 34, 118, 20       # pixels


def table(seed=None):
    """(picture, words with their places, number of values): two headings over four columns each, then rows of numbers.
    New numbers every time, so no kept answer can pass the test."""
    rng = random.Random(seed)
    placed = [("Group", 0, 0), ("Before", 1, 0), ("After", 1 + SCORES, 0)]
    placed += [(f"T{c % SCORES + 1}", c + 1, 1) for c in range(2 * SCORES)]
    for row in range(ROWS):
        placed.append((f"G{row + 1}", 0, row + 2))
        placed += [(f"{'-' * (rng.random() < 0.2)}{rng.uniform(0, 99):.2f}", c + 1, row + 2) for c in range(2 * SCORES)]
    font = ImageFont.load_default(SIZE)
    picture = Image.new("RGB", (2 * EDGE + (2 * SCORES + 1) * COLUMN, 2 * EDGE + (ROWS + 2) * LINE), "white")
    draw, words = ImageDraw.Draw(picture), []
    for value, column, row in placed:
        x, y = EDGE + column * COLUMN, EDGE + row * LINE
        draw.text((x, y), value, fill="black", font=font)
        words.append(pdf.Word(value, draw.textbbox((x, y), value, font=font), SIZE, 0, False, False, False))
    return picture, words, 2 * SCORES * ROWS


def run(reader):
    """{"state", "message"}: whether this AI can read a table, in words for people."""
    picture, words, values = table()
    start = time.monotonic()
    reading = visuals.read_table(reader, picture, words, Counter())
    seconds = f"{time.monotonic() - start:.0f} s"
    if reading.state == "verified":
        return {"state": "good", "message": f"It works. All {values} numbers of a made-up test table were read correctly "
                                            f"in {seconds}."}
    if reading.state == "doubtful":
        return {"state": "weak", "message": f"It answers, but made {len(reading.detail.splitlines())} mistakes in a made-up "
                                            f"test table ({seconds}). A larger model will do better."}
    return {"state": "failed", "message": f"It could not read the test table: {reading.detail}."}
