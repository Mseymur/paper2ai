"""What a review of 24 Dec 2026 could get past the program, or saw it doubt although it was right. One test per finding."""
import re
from collections import Counter

import pytest
from conftest import FakeReader, put
from PIL import Image
from test_checker_and_ai import verify, word
from test_furniture import texts
from test_planted import printed

from paper2ai import check, pdf, tables, text, visuals
from paper2ai.assemble import Block, region_text

PICTURE = Image.new("RGB", (40, 30), "white")


def answer(grid):
    rows = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in grid)
    return {"html": f"<table>{rows}</table>", "notes": ""}


def read(grid, words):
    return visuals.read_table(FakeReader(html=[answer(grid)] * 2), PICTURE, words, Counter())


def test_text_on_top_of_a_page_stays_unless_it_repeats_as_a_running_head():
    end = [Block("text", 2, "it (r = .42).", place=0.05), *(Block("text", n, f"Body {n}") for n in (1, 2, 3))]
    below = [b for n in (1, 2, 3) for b in (Block("header", n, f"Tests ’19, {n}", place=0.03), Block("text", n, "Example violations:", place=0.1))]
    assert texts(end)[1] == [] and "Example violations:" not in texts(below)[1]
    assert texts([Block("text", n, f"{n} of 16", place=0.95) for n in (3, 4, 5)])[1] == ["4 of 16", "5 of 16"]


@pytest.mark.parametrize(("stored", "seen"), ["≤<", "≤≥", "<>", "±+", "†*", "0○"])
def test_a_sign_misread_all_through_a_table_is_a_fault(stored, seen):
    grid = [["Item", "p"], ["Alpha", f"{stored} .05"], ["Beta", f"{stored} .01"], ["Gamma", f"{stored} .10"], ["Delta", "= .77"]]
    assert not verify([[v.replace(stored, seen, 1) for v in row] for row in grid], printed(grid)).ok


def test_signs_read_otherwise_than_stored_are_named_under_the_table():
    grid = [["Item", "Has"], ["Alpha", "Y"], ["Beta", "Y"], ["Gamma", "Y"], ["Delta", "7"]]
    reading = read([[v.replace("Y", "✗") for v in row] for row in grid], printed(grid))
    assert reading.state == "verified" and "'Y'" in reading.markdown and "'✗'" in reading.markdown


GRID = [["Item", "Before", "After"], ["Alpha", "0.11", "0.21"], ["Beta", "0.12", ""], ["Gamma", "0.13", "0.23"], ["Delta", "0.14", "0.24"]]


def test_a_number_beside_the_empty_cell_of_another_row_stays_doubtful():
    wrong = [GRID[0], ["Alpha", "0.11", "0.21 0.23"], GRID[2], ["Gamma", "0.13", ""], GRID[4]]
    assert read(wrong, printed(GRID)).state == "doubtful"


def test_what_the_ai_keeps_after_a_second_look_is_said_under_the_table():
    full = [GRID[0], GRID[1], ["Beta", "0.12", "0.22"], *GRID[3:]]
    reading = read([full[0], full[1], ["Beta Gamma", "0.12 0.13", "0.22 0.23"], full[4]], printed(full))
    assert reading.state == "verified" and "Looked at twice" in reading.markdown and "two printed rows" in reading.markdown


def test_one_question_about_many_cells_is_written_once():
    verdict = check.Verdict(tables.parse("<table><tr><td>a</td></tr></table>")[0], *[()] * 9, words=1)
    said = visuals._table_reading(verdict, "", [], [(3, 4, "5", "covers 2 rows"), (3, 5, "6", "covers 2 rows"), (7, 4, "7", "holds two values")]).markdown
    assert "> - covers 2 rows: row 4, column 5; row 4, column 6\n> - holds two values: row 8, column 5" in said


@pytest.mark.parametrize("value", ["[.12 – .34]", "(.05 – .29)", ".71 – .89"])
def test_ranges_without_zeros_are_right(value):
    grid = [["Item", "Range", "n"], ["Alpha", value, "10"], ["Beta", "0.31", "12"], ["Gamma", "0.22", "14"]]
    assert verify(grid, printed(grid)).ok


def test_many_questions_about_a_table_are_all_asked_and_all_answered():
    names = [["Study", "Device"], *([f"Wolf{n} in{n}", f"Glasses{n} handheld{n}"] for n in range(18)), ["Markov-Vetter and others", "Head-mounted displays"]]
    words, y = [word("Study", 0, 0), word("Device", 130, 0)], 16
    for a, b in ((row[0].split(), row[1].split()) for row in names[1:-1]):
        words += [word(a[0], 0, y), word(a[1], 0, y + 12), word(b[0], 130, y), word(b[1], 130, y + 12)]
        y += 26
    words += [word("Markov-Vetter", 0, y), word("and", 68, y), word("others", 86, y), word("Head-mounted", 130, y), word("displays", 193, y)]
    assert len(verify(names, words).hints) == 18 and read(names, words).state == "verified"


@pytest.mark.parametrize(("latex", "kept"), [
    (r"\$100 \times q", r"\$100 \times q"), (r"$q = 5\$$", r"q = 5\$"), (r"1 & \text{if $x>0$}", r"1 & \text{if }x>0\text{}"),
    (r"a$ and text $b", "")])
def test_dollars_in_a_formula(latex, kept):
    assert visuals._safe_latex(latex) == kept


def test_coloured_letters_on_a_ground_as_bright_as_they_are_seen(make_pdf):
    ground = "0 0.51 0 rg 50 580 300 30 re f 1 0 0 rg " + put("Significant", 60, 205, 14)
    with pdf.Document(make_pdf(f"{put('Black text on the page', 60, 300)} {ground}")) as paper:
        assert "Significant" in [w.text for w in paper.page(1).words]


@pytest.mark.parametrize("pitch", [11, 12, 14])
def test_a_dash_one_row_too_low_is_seen_in_tight_tables(pitch):
    right = [["Sample", "Test", "n"], ["S1", "–", "10"], ["S2", "", "12"], ["S3", "0.4", "14"], ["S4", "0.6", "15"]]
    page = [word(p, 130 * c + 30 * k, pitch * r) for r, row in enumerate(right) for c, v in enumerate(row) for k, p in enumerate(v.split())]
    assert verify(right, page).ok
    assert not verify([right[0], ["S1", "", "10"], ["S2", "–", "12"], *right[3:]], page).ok


@pytest.mark.parametrize(("stored", "seen"), [("37 ˚ C", "37 C"), ("¯ 0.32", "0.32"), ("inflection", "infection"), ("flat", "fat")])
def test_what_an_ai_leaves_out_is_a_fault(stored, seen):
    grid = [["Item", "Kind"], ["Alpha", stored], ["Beta", "mild"], ["Gamma", "hard"]]
    assert not verify([[seen if v == stored else v for v in row] for row in grid], printed(grid)).ok


def test_a_minus_that_the_page_does_not_have_is_not_shown():
    grid = [["Item", "coef"], ["Alpha", "β0.32"], ["Beta", "β0.11"], ["Gamma", "0.2"]]
    verdict = verify([[v.replace("β0.32", "β−0.32") for v in row] for row in grid], printed(grid))
    assert not verdict.ok or "β−0.32" not in [c.text for c in verdict.table.cells]


def test_a_list_number_stays_with_its_sentence():
    assert text.sentences("1. Who came? They left. 2. When?") == "1. Who came?\nThey left. 2. When?"


def test_a_list_inside_a_list_does_not_hide_the_outer_one():
    lines = ["Steps:", "1. Prepare", "(a) wash", "(b) dry", "2. Cook"]
    words = [word(p, 60 + 40 * k, 14 * i) for i, line in enumerate(lines) for k, p in enumerate(line.split())]
    assert region_text("text", words, Counter()).split("\n") == lines


def stacked(sign_apart=True):
    """0.268 with +0.084 above and −0.071 below it, in one row of a small table; LaTeX often prints that sign as a word of its own."""
    grid = [["Item", "Value"], ["Alpha", "0.311"], ["Beta", "0.268"], ["Gamma", "0.422"]]
    words = printed(grid)
    at = next(i for i, w in enumerate(words) if w.text == "0.268")
    x, y = words[at].box[2], words[at].box[1]
    low = [word("−", x, y + 5, 10, 4), word("0.071", x + 4, y + 5, 6, 18, True)] if sign_apart else [word("−0.071", x, y + 5, 6, 22, True)]
    return grid, [*words[:at + 1], word("+0.084", x, y - 2, 6, 22, True), *low, *words[at + 1:]]


@pytest.mark.parametrize("sign_apart", [True, False])
@pytest.mark.parametrize("value", ["0.268<sup>+0.084</sup><sub>−0.071</sub>", "0.268<sub>−0.071</sub><sup>+0.084</sup>"])
def test_the_minus_of_a_lower_bound_under_an_upper_one_is_a_sign(value, sign_apart):
    grid, words = stacked(sign_apart)
    full = [[value if v == "0.268" else v for v in row] for row in grid]
    reading = read(full, words)
    assert reading.state == "verified" and re.search(r"[−-]0\.071", reading.markdown)
    assert not verify([[v.replace("−", "") for v in row] for row in full], words).ok


def test_the_ring_of_latex_is_a_degree_sign_and_invisible_marks_say_nothing():
    grid = [["Item", "Value"], ["Alpha", "43.0 ◦C"], ["Beta", "√\ufe01 2"], ["Gamma", "0.42"]]
    assert verify([[v.replace("◦", "°").replace("\ufe01 ", "") for v in row] for row in grid], printed(grid)).ok
    assert not verify([[v.replace(" ◦C", "0 C").replace("\ufe01 ", "") for v in row] for row in grid], printed(grid)).ok


def test_a_dash_as_high_as_its_stroke_belongs_to_the_unit_before_it():
    grid = [["Item", "Flux"], ["Alpha", "8.1"], ["Beta", "8.2"]]
    words = [word("Item", 0, 0), word("Flux", 130, 0), word("Alpha", 0, 14), word("8.1", 130, 14), word("cm", 150, 14, 12, 15),
             word("−", 165, 16.4, 2.2, 7, True), word("2", 172, 13, 7, 4, True), word("Beta", 0, 28), word("8.2", 130, 28)]
    full = [grid[0], ["Alpha", "8.1 cm<sup>−2</sup>"], grid[2]]
    assert verify(full, words).ok
    alone = [word("Item", 0, 0), word("Flux", 130, 0), word("Alpha", 0, 14), word("−", 130, 18, 2.2, 7), word("8.1", 137, 14, 10, 15, True),
             word("Beta", 0, 28), word("8.2", 130, 28)]
    assert not verify(grid, alone).ok and verify([grid[0], ["Alpha", "−8.1"], grid[2]], alone).ok
