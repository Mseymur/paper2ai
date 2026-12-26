"""Holes that a review found in the repairs of test_cage.py: a wrong value must not pass because its neighbour or its other marks look right."""
import pytest
from test_cage import TABLE, grown, row
from test_checker_and_ai import verify, word
from test_planted import printed

from paper2ai.cutoff import whole_tables
from paper2ai.layout import Region
from paper2ai.text import line_text


def grid(value, beside="0.42"):
    return [["Item", "Value", "Other"], ["Alpha", value, beside], ["Beta", "0.31", "0.77"], ["Gamma", "0.22", "0.55"]]


def with_cell(*parts):
    """The printed table with the words `parts` where the value stands."""
    words = printed(grid("X"))
    at = next(i for i, w in enumerate(words) if w.text == "X")
    return [*words[:at], *parts, *words[at + 1:]]


def passes(value, words, beside="0.42"):
    """Whether the table is accepted with this value still in it."""
    verdict = verify(grid(value, beside), words)
    return verdict.ok and value in [c.text for c in verdict.table.cells]


@pytest.mark.parametrize("seen, stored, beside", [
    ("12-15", "1215", "−0.5"), ("10-5", "105", "−0.11"), ("β−0.32", "β0.32", "−0.11"),      # the minus belongs to the next cell
    ("𝒞 1215", "C 12-15", "0.42"), ("x̄ 1215", "x 12-15", "0.42"), ("x̄−0.32", "x0.32", "0.42"),
    ("x̄ 1234", "x 12 34", "0.42"),
    ("½", "12", "0.42"), ("<sup>5</sup>⁄<sub>6</sub>", "56", "0.42"), ("1⁄4.5", "14.5", "0.42")])
def test_a_wrong_value_does_not_hide_behind_its_neighbour_or_its_marks(seen, stored, beside):
    assert not passes(seen, printed(grid(stored, beside)), beside)


def test_a_lost_power_is_not_hidden_by_a_script_letter():
    words = with_cell(word("C", 118, 14), word("10", 130, 14), word("5", 140, 12, 6, 4, True))
    assert not passes("𝒞 105", words)


X, Y = 130, 14
FIVE, H = word("5", X, Y), word("h", X + 8, Y)
RAISED, LOWERED = word("−1", X + 13, Y - 1, 6, 7, True), word("70", X + 13, Y + 5, 6, 6, True)


@pytest.mark.parametrize("small", [(RAISED, LOWERED), (LOWERED, RAISED)])
@pytest.mark.parametrize("seen", ["5 h<sub>70</sub><sup>−1</sup>", "5 h<sup>−1</sup><sub>70</sub>"])
def test_raised_and_lowered_print_is_compared_in_any_order(seen, small):
    assert verify(grid(seen), with_cell(FIVE, H, *small)).ok


def test_a_minus_lost_from_raised_print_is_noticed():
    assert not passes("5 h<sub>70</sub><sup>1</sup>", with_cell(FIVE, H, LOWERED, RAISED))


def test_a_ring_is_a_degree_sign():
    verdict = verify(grid("43.0 °C"), printed(grid("43.0 ∘C")))
    assert verdict.ok and "43.0 °C" in [c.text for c in verdict.table.cells]


def test_a_note_number_behind_capitals_is_no_power():
    assert line_text([word("HIV−", 0, 10), word("3", 20, 8, 6, 3, True), word("patients", 26, 10)]) == "HIV−<sup>3</sup> patients"


TEXT = [word("A line of running text that goes on over most of the width", 10, 46, wide=200)]
ROW = row(60, "Net", "1.5", "2.5", "3.5")


def test_a_table_does_not_grow_over_text():
    assert grown([TEXT, ROW]) == TABLE.box


def test_a_heading_that_touches_the_table_still_stops_it():
    assert grown([row(46, "Net", "1.5", "2.5", "3.5")], Region("table title", (0, 39, 250, 58), 0.9, 2)) == TABLE.box


def test_rows_between_two_tables_go_into_one():
    below = Region("table", (8, 60, 250, 100), 0.9, 2)
    first, second = whole_tables([TABLE, below], [row(46, "Net", "1.5", "2.5", "3.5")])
    assert (first.box, second.box) == ((8, 0, 250, 56), below.box)


def test_the_last_row_keeps_the_lines_that_go_on_in_its_columns():
    rows = [row(46, "Other", "Poushneh", "Brito", "Fan"), row(58, "Choi", "Huynh", left=130), row(70, "Hilken", left=130)]
    assert grown(rows) == (8, 0, 250, 80)
    assert grown([*rows[:1], row(58, "Choi", left=40)]) == (8, 0, 250, 56)


@pytest.mark.parametrize("seen, stored", [("Δ ln 𝒵", "∆ ln Z"), ("min\u03a9\u0305 u", "min\u2126 u")])
def test_two_codes_of_one_letter_are_no_reason_to_doubt(seen, stored):
    assert passes(seen, printed(grid(stored)))


# rules that no real table of 142 papers seemed to need, until a review showed what slips through without them
def test_a_flat_power_beside_a_note_is_not_accepted():
    printed_power = [word("10", X, Y), word("5", X + 10, Y - 2, 6, 4, True), word("(a)", X + 14, Y - 2, 6, 9, True)]
    assert not passes("105 (a)", with_cell(*printed_power))


@pytest.mark.parametrize("seen, stored", [("123 45", "12 345"), ("1.2 34", "1.23 4")])
def test_a_gap_moved_inside_a_number_is_not_accepted(seen, stored):
    assert not passes(seen, printed(grid(stored)))


def test_the_colons_in_a_column_of_ratios_are_no_ruled_line():
    seen = [["Item", "Ratio"], ["Alpha", "1 4"], ["Beta", "2 : 5"], ["Gamma", "3 : 7"]]
    labels = printed([[name, ""] for name, _ in seen])
    ratios = [word(text, X + dx, 14 * (i + 1)) for i, (a, b) in enumerate(["14", "25", "37"]) for text, dx in ((a, 0), (":", 8), (b, 14))]
    assert not verify(seen, [*labels, word("Ratio", X, 0), *ratios]).ok


def test_two_rows_under_one_label_are_asked_about():
    rows = [["Group", "A", "B", "n"], ["Old", "11.0", "12.0", "19"], ["Young", "12.1", "13.4", "20"], ["", "11.8", "14.0", "21"], ["All", "11.6", "13.1", "60"]]
    joined = [*rows[:2], ["Young", "12.1 11.8", "13.4 14.0", "20 21"], ["", "", "", ""], rows[4]]
    assert verify(rows, printed(rows)).ok and verify(joined, printed(rows)).hints


def test_a_dash_that_the_page_does_not_hold_as_text_is_named():
    assert "–" in verify(grid("–"), printed(grid(""))).trusted


@pytest.mark.parametrize("seen, stored", [("10%–20%", "10% – 20%"), ("10% – 20%", "10%–20%")])
def test_the_spaces_around_the_dash_of_a_range_do_not_matter(seen, stored):
    assert verify(grid(seen), printed(grid(stored))).ok
