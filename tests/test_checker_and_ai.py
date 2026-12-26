"""The checker may doubt, but must not spoil what an AI read rightly. Each case comes from right answers that it refused or
changed in a library of 107 papers (24 Dec 2026)."""
from collections import Counter
from dataclasses import replace

import pytest
from conftest import FakeReader
from test_planted import printed, table

from paper2ai import check, pdf, tables, visuals


def word(text, x, y, size=10, wide=None, glued=False):
    return pdf.Word(text, (x, y, x + (wide or 5 * len(text) * size / 10), y + size), size, 0, False, False, glued)


def verify(by_ai, words):
    return check.verify(table(by_ai), words, Counter())


def shown(verdict):
    return [tables.plain(c.text) for c in verdict.table.cells]


GRID = [["Item", "Range", "n"], ["Alpha", "X", "10"], ["Beta", "0.31", "12"], ["Gamma", "0.22", "14"]]


def with_words(value, *words):
    """The grid with `value` for its X, printed as `words`: (text, x)."""
    page = printed(GRID)
    at = next(i for i, w in enumerate(page) if w.text == "X")
    page[at:at + 1] = [word(text, x, 14) for text, x in words]
    return verify([GRID[0], ["Alpha", value, "10"], *GRID[2:]], page)


@pytest.mark.parametrize(("value", "words"), [
    ("(100-500)", [("(100", 130), ("-500)", 150)]),                      # a range cut at its dash is no minus
    ("7.67 (3.19-16.08)", [("7.67", 130), ("(3.19", 153), ("-16.08)", 178)]),
    ("−0.47", [("−", 130), ("0.47", 137)]), ("-. 020", [("-", 130), (".", 136), ("020", 144)]),
    ("Modified", [("Modifed", 130)]), ("Different", [("Diferent", 130)]), ("Technique", [("Techniqe", 130)]),
    ("Wäger", [("Wager", 130), ("¨", 137)]),
    ("- controllable", [("-", 130), ("controllable", 138)]), ("say-hello-115767", [("say", 130), ("-hello", 145), ("-", 175.2), ("115767", 180.4)])])
def test_a_right_answer_stands_although_the_pdf_is_odd(value, words):
    verdict = with_words(value, *words)
    assert verdict.ok and shown(verdict)[4].replace(" ", "") == value.replace(" ", "")


@pytest.mark.parametrize(("value", "words"), [
    ("(100500)", [("(100", 130), ("-500)", 150)]), ("0.47", [("−", 130), ("0.47", 137)]), (". 020", [("-", 130), (".", 136), ("020", 144)]),
    ("Modest", [("Modifed", 130)])])
def test_the_same_places_read_wrongly_are_still_caught(value, words):
    verdict = with_words(value, *words)
    assert not verdict.ok or shown(verdict)[4] != value                  # refused, or the printed text put back


DOTS = [["Paper", "Shoes", "Toys", "Phone"], ["Kim", "●", "", "●"], ["Lee", "", "●", "●"], ["Rho", "●", "●", ""], ["Wolf", "", "", "●"]]


def test_a_sign_that_the_pdf_calls_by_another_name_is_the_ais_to_name():
    page = [word("C", *w.box[:2]) if w.text == "●" else w for w in printed(DOTS)]
    right = verify(DOTS, page)
    assert right.ok and right.renamed == (("C", "●"),) and shown(right) == [v for row in DOTS for v in row]
    moved = [[*row] for row in DOTS]
    moved[1][1], moved[1][2] = "", "●"
    assert not verify(moved, page).ok


WRAPPED = [["Construct", "Items", "Mean"], ["Perceived completeness", "broad", ".842"], ["", "detailed", ".805"], ["Trust", "honest", ".770"]]


def hanging():
    """A label on two lines: the second stands beside the next row."""
    page = [w for w in printed(WRAPPED) if w.text != "completeness"]
    return [*page, word("completeness", 0, 28)]


def html(grid):
    return {"html": "<table>" + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in grid) + "</table>", "notes": ""}


def test_what_is_only_likely_is_asked_once_and_then_the_ai_decides(picture):
    assert verify(WRAPPED, hanging()).hints and not verify(WRAPPED, hanging()).faults
    reader = FakeReader(html=[html(WRAPPED), html(WRAPPED)])
    reading = visuals.read_table(reader, picture, hanging(), Counter())
    assert reading.state == "verified" and "Doubtful" not in reading.markdown and "stands beside row 3" in reader.asked[1]


def test_what_the_words_prove_stays_a_doubt_however_often_the_ai_repeats_it(picture):
    wrong = [row[:] for row in WRAPPED]
    wrong[3][2] = ".790"
    reading = visuals.read_table(FakeReader(html=[html(wrong)] * 2), picture, hanging(), Counter())
    assert reading.state == "doubtful" and "'.790' has '.770'" in reading.markdown


def test_a_joined_letter_at_the_end_of_a_word_takes_none_of_the_next():
    grid = [["Who", "Does"], ["Jeff is off to work", "wifi on"], ["Ann", "rests"]]
    stored = {"Jeff": "Jef\ufffd", "off": "of\ufffd", "wifi": "wif\ufffd"}
    page = [replace(w, text=stored.get(w.text, w.text)) for w in printed(grid)]
    assert verify(grid, page).ok
    assert not verify([grid[0], ["Jet is off to work", "wifi on"], grid[2]], page).ok
