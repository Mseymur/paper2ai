"""Lines drawn in a table show what the words alone cannot: whether two printed lines are one row or two."""
from collections import Counter

import pytest
from PIL import Image, ImageDraw
from test_check import table

from paper2ai import check, drawn, pdf

WIDTH, LINE, TOP, SCALE = 100, 14, 20, 2
ROWS = [["Trait", "Low group", "High group"], ["open", "calm", "tense"], ["shy", "quiet", "loud"], ["kind", "warm", "cold"], ["bold", "brave", "rash"]]


def page(lines, across=(), down=(), shade=()):
    """Words of a table printed line by line, and its picture with lines below some of them, between columns, and shaded lines."""
    words = [pdf.Word(part, (WIDTH * c + 30 * n + 10, TOP + LINE * r, WIDTH * c + 30 * n + 32, TOP + LINE * r + 10), 10, 0, False, False, False)
             for r, line in enumerate(lines) for c, value in enumerate(line) for n, part in enumerate(value.split())]
    box = (0, 0, WIDTH * len(lines[0]), TOP + LINE * len(lines) + 10)
    picture = Image.new("RGB", (SCALE * box[2], SCALE * box[3]), "white")
    draw = ImageDraw.Draw(picture)
    for r in shade:
        draw.rectangle([0, SCALE * (TOP + LINE * r - 2), SCALE * box[2], SCALE * (TOP + LINE * r + 12)], fill=(200, 200, 200))
    for word in words:                                       # letters: dark, with gaps
        for x in range(int(word.box[0]), int(word.box[2]), 5):
            draw.rectangle([SCALE * x, SCALE * word.box[1] + 4, SCALE * x + 5, SCALE * word.box[3]], fill="black")
    for r in across:
        draw.line([0, SCALE * (TOP + LINE * r + 12), SCALE * box[2], SCALE * (TOP + LINE * r + 12)], fill=(90, 90, 90))
    for x in down:
        draw.line([SCALE * x, 0, SCALE * x, SCALE * box[3]], fill="black")
    return words, drawn.Drawn(picture, box)


def merged_rows(rows, r):
    return [*rows[:r], [f"{a} {b}".strip() for a, b in zip(rows[r], rows[r + 1])], *rows[r + 2:]]


@pytest.mark.parametrize("shade", [(), (1, 3)])
def test_a_line_through_a_row_shows_two_rows(shade):
    words, lines = page(ROWS, across=range(5), shade=shade)
    assert check.verify(table(ROWS), words, Counter(), lines).ok
    verdict = check.verify(table(merged_rows(ROWS, 2)), words, Counter(), lines)
    assert "two printed rows" in verdict.feedback()


def test_a_line_under_words_is_no_border():
    words, _ = page(ROWS)
    picture = Image.new("L", (600, 200), 255)
    for word in words:
        ImageDraw.Draw(picture).line([2 * word.box[0], 2 * word.box[3] + 2, 2 * word.box[2], 2 * word.box[3] + 2], fill=0)
    lines = drawn.Drawn(picture, (0, 0, 300, 100))
    stacks = [[[words[4]], [words[7]]], [[words[5]], [words[8]]]]
    assert not check.merged._line_inside(lines, stacks)


def test_where_all_rows_are_ruled_text_that_breaks_early_is_one_row():
    """Authors break the lines of a cell by hand, so that a word would have had room on the line above."""
    rest = [["shy or not", "quiet or not", "loud"], *ROWS[3:]]
    broken = [ROWS[0], ["Has", "calm", "tense"], ["left", "slow", "too"], *rest]
    right = [ROWS[0], ["Has left", "calm slow", "tense too"], *rest]
    words, without = page(broken)
    assert "two printed rows" in check.verify(table(right), words, Counter(), without).feedback()
    words, ruled = page(broken, across=[0, 2, 3, 4, 5])
    assert check.verify(table(right), words, Counter(), ruled).ok


def test_a_line_down_a_column_shows_two_columns():
    words, lines = page(ROWS, down=[100, 200])
    wrong = [[a, f"{b} {c}"] for a, b, c in ROWS]
    assert check.verify(table(ROWS), words, Counter(), lines).ok
    assert "two printed columns" in check.verify(table(wrong), words, Counter(), lines).feedback()
