"""Wrong values that once passed as verified. Found by a review on 23 Dec 2026."""
from collections import Counter

import pytest

from paper2ai import check, pdf, symbols, tables, visuals

U = pdf.UNKNOWN
GRID = [["Group", "A", "B"], ["Trust", "4.10", "0.12"], ["Ease", "3.83", "0.35"], ["Use", "2.11", "0.77"], ["Total", "1.18", "0.93"]]


def printed(grid):
    out = []
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            x = 120 * c
            for part in value.split():
                out.append(pdf.Word(part, (x, 14 * r, x + 5 * len(part), 14 * r + 10), 10, 0, False, False, False))
                x += 5 * len(part) + 3
    return out


def read(grid):
    cells = (tables.Cell(r, c, 1, 1, v.replace("<", "&lt;"), r == 0) for r, row in enumerate(grid) for c, v in enumerate(row))
    return tables.Table(tuple(cells), len(grid), len(grid[0]))


def column(values):
    """The grid with these values in the rows of its second column."""
    return [[*row[:1], values[r - 1], *row[2:]] if 0 < r <= len(values) else row for r, row in enumerate(GRID)]


def verdict(in_pdf, by_ai):
    return check.verify(read(column(by_ai)), printed(column(in_pdf)), Counter())


@pytest.mark.parametrize(("in_pdf", "by_ai"), [
    (["12 12"], ["12 13"]), (["0.5 0.5"], ["0.5 0.6"]), (["110 10"], ["110 16"]),      # the printed value stands there once more
    (["+++", "++", "+"], ["", "++", "+"]), (["0.52 +++"], ["0.52"]),                      # grades are data, not drawn lines
    (["1 : 2", "1 : 4", "1 : 8"], ["12", "14", "18"]),
    (["=0.05"], ["≠0.05"]), (["कुल 1.5"], ["कुल 15"]), (["कुल increase"], ["कुल decrease"]),   # more than looks
    ([f"0.4{U}"], ["0.47"]), ([f"5{U}"], ["5123"]), ([f"{U}5"], ["15"])])                 # a symbol does not become a digit
def test_a_value_that_reads_differently_is_never_verified(in_pdf, by_ai):
    assert not verdict(in_pdf, by_ai).ok


@pytest.mark.parametrize("values", [["12 12"], ["110 10"], ["0.52 +++"], ["1 : 2", "1 : 4", "1 : 8"], ["≠0.05"], ["कुल 1.5"]])
def test_the_same_values_read_rightly_are_verified(values):
    assert verdict(values, values).ok


def test_every_wrong_value_is_named_in_the_file_when_the_printed_text_is_not():
    rows = [[f"r{i}x"] + [f"{(i * 4 + c) * 7.13 + 100:.2f}" for c in range(4)] for i in range(60)]
    wrong = {i * 2: rows[i * 2][2][:-1] + str((int(rows[i * 2][2][-1]) + 1) % 10) for i in range(20)}
    grid = [["Name", "A", "B", "C", "D"], *rows]
    answer = [grid[0], *([*row[:2], wrong.get(i, row[2]), *row[3:]] for i, row in enumerate(rows))]
    words = printed(grid)
    reading = visuals._table_reading(check.verify(read(answer), words, Counter()), "", words)
    assert reading.state == "doubtful" and all(f"'{value}' has" in reading.markdown for value in wrong.values())


def test_a_nameless_symbol_before_a_number_does_not_become_a_digit():
    text = f"the mean change of {U}5 units was found in the group"
    assert symbols.fill_unknown(text, text.replace(U, "1")) == symbols.fill_unknown(text, "")
