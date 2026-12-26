"""The checker decides what may be called verified, so these tests try to fool it. They compare results with plain string
operations of their own, never with the checker's own idea of "the same"."""
import re
from collections import Counter
from dataclasses import replace

import pytest

from paper2ai import check, pdf, tables

GRID = [["Construct", "Mean", "SE", "p"], ["Trust", "-0.47", "0.12", "<0.001"], ["Ease of use", "3.83**", "0.35", "0.020"],
        ["Outliers", "11", "2.10", "0.350"], ["Total", "118", "4 - 8", "0.351"]]


def printed(grid, change=None):
    """The words of a printed table: columns 90 points apart, rows 14."""
    words = []
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            x = 90 * c
            for part in value.split():
                text = (change or {}).get(part, part)
                words.append(pdf.Word(text, (x, 14 * r, x + 5 * len(part), 14 * r + 10), 10, 0, False, False, False))
                x += 5 * len(part) + 3
    return words


def table(grid):
    cells = [tables.Cell(r, c, 1, 1, re.sub("<(?!/?sup>)", "&lt;", v), r == 0) for r, row in enumerate(grid) for c, v in enumerate(row)]
    return tables.Table(tuple(cells), len(grid), len(grid[0]))


def edited(*changes):
    grid = [list(row) for row in GRID]
    for r, c, value in changes:
        grid[r][c] = value
    return grid


def texts(verdict):
    return [tables.plain(c.text) for c in verdict.table.cells]


def test_a_correct_table_passes():
    verdict = check.verify(table(GRID), printed(GRID), Counter())
    assert verdict.ok and texts(verdict) == [v for row in GRID for v in row] and verdict.words == 23


@pytest.mark.parametrize("grid", [
    edited((1, 1, "0.12"), (1, 2, "-0.47")),                           # two cells of a row swapped
    edited((2, 2, "2.10"), (3, 2, "0.35")),                            # two cells of a column swapped
    edited((1, 0, "Total"), (2, 0, "Trust"), (3, 0, "Ease of use"), (4, 0, "Outliers")),   # labels moved down by one
    edited((2, 1, "**")),                                              # the stars ate the number
    edited((3, 1, "")),                                                # a value lost
    edited((3, 1, "11 12")),                                           # a value invented
    edited((3, 0, "Total Outliers"), (4, 0, "")),                      # one row taken into another
    edited((3, 0, "Outliers Total"), (3, 1, "11 118"), (3, 2, "2.10 4 - 8"), (3, 3, "0.350 0.351"),
           (4, 0, ""), (4, 1, ""), (4, 2, ""), (4, 3, ""))])
def test_wrong_tables_are_caught(grid):
    verdict = check.verify(table(grid), printed(GRID), Counter())
    assert not verdict.ok and (verdict.faults or verdict.hints) and verdict.feedback()


@pytest.mark.parametrize("wrong", [(1, 1, "0.47"), (1, 1, "+0.47"), (1, 1, "-0.41"), (2, 1, "3.83"), (4, 2, "4 - 9"), (3, 3, "0.356")])
def test_a_misread_character_is_caught_or_replaced_by_the_printed_one(wrong):
    verdict = check.verify(table(edited(wrong)), printed(GRID), Counter())
    assert not verdict.ok or texts(verdict) == [v for row in GRID for v in row]


def test_a_minus_that_is_not_printed_is_never_verified():
    verdict = check.verify(table(edited((4, 1, "-118"))), printed(GRID), Counter())
    assert not verdict.ok or "118" in texts(verdict)


@pytest.mark.parametrize("gap", [0, 3])
def test_a_minus_printed_as_a_word_of_its_own_counts(gap):
    words = printed(GRID)
    at = next(i for i, w in enumerate(words) if w.text == "-0.47")
    x0, y0, x1, y1 = words[at].box
    words[at:at + 1] = [replace(words[at], text="–", box=(x0, y0, x0 + 4, y1)),
                        replace(words[at], text="0.47", box=(x0 + 4 + gap, y0, x1 + gap, y1), glued=not gap)]
    assert check.verify(table(GRID), words, Counter()).ok
    dropped = check.verify(table(edited((1, 1, "0.47"))), words, Counter())
    assert not dropped.ok or texts(dropped)[5] in ("–0.47", "– 0.47")


def test_symbols_the_pdf_does_not_know_come_from_the_ai_and_are_named():
    unknown = printed([["a", "b"], ["0.19 # 0.07", "#0.16 # 0.10"], ["1", "2"]], {"#": pdf.UNKNOWN, "#0.16": pdf.UNKNOWN + "0.16"})
    read = check.verify(table([["a", "b"], ["0.19 ± 0.07", "−0.16 ± 0.10"], ["1", "2"]]), unknown, Counter())
    assert read.ok and read.trusted == ("0.19 ± 0.07", "−0.16 ± 0.10")
    for lazy in ("0.19 ? 0.07", "0.19 0.07"):
        assert not check.verify(table([["a", "b"], [lazy, "−0.16 ± 0.10"], ["1", "2"]]), unknown, Counter()).ok


def test_captions_and_notes_around_the_table_are_kept_apart():
    words = printed([["Note text"], *GRID])[:2] + [replace(w, box=(w.box[0], w.box[1] + 30, w.box[2], w.box[3] + 30)) for w in printed(GRID)]
    verdict = check.verify(table(GRID), words, Counter())
    assert verdict.ok and verdict.above == ("Note text",)


def test_a_picture_without_words_cannot_be_verified():
    verdict = check.verify(table(GRID), [], Counter())
    assert not verdict.ok and verdict.words == 0


@pytest.mark.parametrize(("value", "key"), [("−0.5", "~0.5"), ("- 0.5", "~0.5"), ("(−0.5)", "(~0.5)"), ("5-6", "56"), ("4 - 8", "48"),
                                            ("self-report", "selfreport"), ("P < .05", "p<.05")])
def test_only_a_minus_before_a_number_counts_as_a_sign(value, key):
    assert check.normal(value) == key


SIGN = pdf.UNKNOWN
BROKEN = [["Model", "Estimate"], ["Age class", f"{SIGN}0.164 {SIGN} 0.105"], ["Season", f"0.130 {SIGN} 0.103"]]


def test_a_symbol_the_pdf_cannot_name_is_filled_in_by_the_ai():
    seen = [["Model", "Estimate"], ["Age class", "−0.164 ± 0.105"], ["Season", "0.130 ± 0.103"]]
    verdict = check.verify(table(seen), printed(BROKEN), Counter())
    assert verdict.ok and texts(verdict)[-1] == "0.130 ± 0.103" and verdict.trusted


@pytest.mark.parametrize("estimates", [
    ("0.164 ± 0.105", "0.130 ± 0.103"),                                # a sign lost
    ("−0.164 ± 0.105", "−0.130 ± 0.103"),                              # a sign added beside the unknown symbol
    ("−0.164 ± 0.105", "0.130 ± 0.10<sup>3</sup>"),                    # its last digit raised
    ("−0.164 ± 0.105", "0.130 ± 0.106")])                              # a digit misread beside the unknown symbol
def test_an_unknown_symbol_excuses_no_other_error_in_its_cell(estimates):
    seen = [["Model", "Estimate"], ["Age class", estimates[0]], ["Season", estimates[1]]]
    assert not check.verify(table(seen), printed(BROKEN), Counter()).ok


@pytest.mark.parametrize(("claimed", "is_right"), [
    ("(0,0.01) 0.01", True), ("(0,0.02) 0.01", False), ("(0,0.01) 0.02", False), ("(0,0.01)", False), ("0.01 0.01", False),
    ("(0,0.01) 0.01 0.01", False), ("(0,−0.01) 0.01", False)])
def test_a_number_that_also_stands_inside_brackets_without_a_name_keeps_its_place(claimed, is_right):
    """The PDF cannot name its brackets, and the value below is printed once more inside them."""
    shown = edited((1, 1, f"{pdf.UNKNOWN}0,0.01{pdf.UNKNOWN} 0.01"))
    assert check.verify(table(edited((1, 1, claimed))), printed(shown), Counter()).ok is is_right


@pytest.mark.parametrize(("shown", "right", "wrong"), [
    ("[�0.52, �0.31]", "[−0.52, −0.31]", "[−0.52, 0.31]"), ("�12.52 �3.31", "−12.52 −3.31", "−12.52 3.31"),
    ("�0,0.01� �0.01", "(0,0.01) −0.01", "(0,0.01) 0.01"), ("1.2� 1.3�", "1.2* 1.3*", "1.2* 1.3"),
    ("��0.04,�0.01� 0.04", "(−0.04,−0.01) 0.04", "(0.04,−0.01) 0.04"), ("�0.130 � 0.103", "−0.130 ± 0.103", "−0.130 0.103")])
def test_a_lost_sign_that_the_pdf_cannot_name_is_caught(shown, right, wrong):
    def intervals(first):
        return [["Model", "95% CI"], ["Age", first], ["Season", "[10.11, 10.25]"], ["Weight", "[20.10, 20.22]"]]

    assert check.verify(table(intervals(right)), printed(intervals(shown)), Counter()).ok
    assert not check.verify(table(intervals(wrong)), printed(intervals(shown)), Counter()).ok


def test_two_rows_with_unknown_signs_written_as_one_are_caught():
    seen = [["Model", "Estimate"], ["Age class Season", "−0.164 ± 0.105 0.130 ± 0.103"], ["", ""]]
    assert not check.verify(table(seen), printed(BROKEN), Counter()).ok


@pytest.mark.parametrize(("shown", "claimed"), [
    ("18-29 (4) 30-49 (6)", "1829 (4)<br>30-49 (6)"), ("1.0E-5", "1.0E5"), ("12–15", "1215"), ("4 – 8", "48"), ("12 34", "1234"), ("p-0.5", "p0.5"), ("10-5", "105")])
def test_a_lost_dash_or_gap_between_digits_is_mended(shown, claimed):
    verdict = check.verify(table(edited((1, 1, claimed))), printed(edited((1, 1, shown))), Counter())
    assert texts(verdict)[5].replace("–", "-") == shown.replace("–", "-") or not verdict.ok


def test_an_exponent_keeps_its_minus():
    words = [w for w in printed(edited((1, 1, "10"))) if w.text != "10"]
    power = [pdf.Word("10", (90, 14, 100, 24), 10, 0, False, False, False), pdf.Word("−5", (100, 12, 108, 18), 6, 0, False, False, True)]
    verdict = check.verify(table(edited((1, 1, "10<sup>5</sup>"))), [*words[:5], *power, *words[5:]], Counter())
    assert "−5" in verdict.table.cells[5].text or not verdict.ok


@pytest.mark.parametrize("claimed", ["(0.3)", "(-0.3)"])
def test_a_minus_in_a_font_of_its_own_after_a_bracket_counts(claimed):
    words = [w for w in printed(edited((1, 1, "X"))) if w.text != "X"]
    split = [pdf.Word("(", (90, 14, 93, 24), 10, 0, False, False, False), pdf.Word("−", (93, 14, 99, 28), 14, 0, False, False, True),
             pdf.Word("0.3)", (99, 14, 115, 24), 10, 0, False, False, True)]
    verdict = check.verify(table(edited((1, 1, claimed))), [*words[:5], *split, *words[5:]], Counter())
    assert not verdict.ok or texts(verdict)[5].replace("−", "-") == "(-0.3)"
    assert verdict.ok or claimed == "(0.3)"


@pytest.mark.parametrize("claimed", ["[0.12, 0.99]", "-0.47 [p = 0.001]"])
def test_numbers_in_brackets_are_not_taken_for_a_description(claimed):
    shown = edited((1, 1, "" if claimed.startswith("[") else "-0.47"))
    assert not check.verify(table(edited((1, 1, claimed))), printed(shown), Counter()).ok


@pytest.mark.parametrize(("shown", "seen"), [
    ([["MobileNet", "82.67%", "[14]"]], [["82.67%", "MobileNet", "[14]"]]),                             # one row only
    ([["Study", "Authors", "n"], ["1", "Trust", "18"]], [["Study", "Authors", "n"], ["1", "18", "Trust"]]),
    ([["Strengths"], ["Weaknesses"]], [["Weaknesses"], ["Strengths"]]),                                 # one column only
    ([["", "Strengths", "Threats"], ["Costs", "", ""], ["Staff", "", ""]],                              # nothing below the headings
     [["", "Threats", "Strengths"], ["Costs", "", ""], ["Staff", "", ""]])])
def test_swapped_cells_are_caught_where_no_neighbours_show_the_place(shown, seen):
    assert check.verify(table(shown), printed(shown), Counter()).ok
    assert not check.verify(table(seen), printed(shown), Counter()).ok


def test_a_table_printed_in_two_halves_side_by_side_may_be_written_as_one():
    halves = [["a", "1.1", "d", "4.4"], ["b", "2.2", "e", "5.5"], ["c", "3.3", "f", "6.6"]]
    whole = [["a", "1.1"], ["b", "2.2"], ["c", "3.3"], ["d", "4.4"], ["e", "5.5"], ["f", "6.6"]]
    assert check.verify(table(whole), printed(halves), Counter()).ok


def test_a_heading_over_the_wrong_columns_is_caught():
    body = [["Item", "M", "SD", "M2", "SD2"], ["a", "1.1", "2.1", "3.1", "4.1"], ["b", "1.2", "2.2", "3.2", "4.2"]]
    words = [pdf.Word("Second", (300, -14, 330, -4), 10, 0, False, False, False), *printed(body)]

    def headed(col, span):
        cells = [replace(c, row=c.row + 1) for c in table(body).cells]
        rest = [tables.Cell(0, c, 1, 1, "", True) for c in range(5) if not col <= c < col + span]
        return tables.Table((*sorted([tables.Cell(0, col, 1, span, "Second", True), *rest], key=lambda c: c.col), *cells), 4, 5)

    assert check.verify(headed(3, 2), words, Counter()).ok
    assert not check.verify(headed(1, 3), words, Counter()).ok


def test_a_number_stored_in_two_pieces_stays_one_number():
    words = [w for w in printed(edited((2, 2, "1.00"))) if w.text != "1.00"]
    first, line, rest = (pdf.Word(t, (x, 28, x + 5 * len(t), 38), 10, 0, False, False, False) for t, x in (("1.00", 180), ("_", 400), ("0", 200)))
    at = next(i for i, w in enumerate(words) if w.text == "3.83**") + 1
    verdict = check.verify(table(edited((2, 2, "1.000"))), [*words[:at], first, line, rest, *words[at:]], Counter())
    assert texts(verdict)[10] == "1.000"


def test_the_end_of_a_number_is_not_taken_for_a_raised_note():
    verdict = check.verify(table(edited((1, 1, "0.47<sup>2</sup>"))), printed(edited((1, 1, "0.472"))), Counter())
    assert verdict.table.cells[5].text == "0.472"


def test_lines_drawn_with_characters_are_not_missing_words():
    grid = [[*row[:1], "|", *row[1:]] for row in GRID]
    grid.insert(1, ["+=====+", "|", "", "", ""])
    assert check.verify(table(GRID), printed(grid), Counter()).ok
    assert not check.verify(table(edited((3, 1, ""))), printed(grid), Counter()).ok


def test_dots_that_lead_to_the_next_column_are_no_text():
    dotted = [[f"{row[0]}........", *row[1:]] for row in GRID]
    verdict = check.verify(table(GRID), printed(dotted), Counter())
    assert verdict.ok and texts(verdict) == [v for row in GRID for v in row]
    assert not check.verify(table(edited((3, 1, ""))), printed(edited((3, 1, "..."))), Counter()).ok      # "..." can mean "no value"


def test_a_single_colon_that_got_lost_still_counts():
    assert check.verify(table(GRID), printed([*GRID[:4], ["Total", "118", ": 8", "0.351"]]), Counter()).missing


@pytest.mark.parametrize(("seen", "stored"), [("Żabka", "Zabkȧ"), ("Lyme's", "Lymeís"), ("19.2%", "19.2%:"), ("भुज", "भजु"), ("मार्च", "मार्चच")])
def test_the_ai_is_trusted_where_the_text_in_the_pdf_is_damaged(seen, stored):
    verdict = check.verify(table(edited((1, 0, seen))), printed(edited((1, 0, stored))), Counter())
    assert verdict.ok and seen in texts(verdict) and (seen in verdict.trusted or stored.endswith(":"))


@pytest.mark.parametrize(("seen", "stored"), [("Oberkorb 22", "Oberkorb 12"), ("Smyth", "Smith"), ("5 m", "5 μm"), ("0.05", "≤0.05")])
def test_digits_signs_and_plain_letters_come_from_the_pdf(seen, stored):
    verdict = check.verify(table(edited((1, 0, seen))), printed(edited((1, 0, stored))), Counter())
    assert stored in texts(verdict) or not verdict.ok


PLAIN = [["Method", "Effort", "Privacy"], ["Prompt", "Low", "Moderate"], ["Agent", "Moderate", "Low"], ["Training of a model", "Moderate to high", "Moderate"],
         ["Rules", "Low", "High"]]


def test_two_rows_of_words_written_as_one_are_caught():
    assert check.verify(table(PLAIN), printed(PLAIN), Counter()).ok
    merged = [PLAIN[0], ["Prompt Agent", "Low Moderate", "Moderate Low"], ["", "", ""], *PLAIN[3:]]
    assert not check.verify(table(merged), printed(PLAIN), Counter()).ok


def test_a_wrapped_label_and_a_remark_below_a_value_are_no_second_row():
    """The first word of the second line had no room above, and the deviation in brackets belongs to its value."""
    words = [w for w in printed(PLAIN) if w.text not in ("Agent", "Prompt")]
    label = [pdf.Word(t, (x, y, x + 5 * len(t), y + 10), 10, 0, False, False, False) for t, x, y in (("Prompting", 0, 14), ("alone", 0, 25))]
    remark = pdf.Word("(2.1)", (90, 25, 115, 35), 10, 0, False, False, False)
    lower = [replace(w, box=(w.box[0], w.box[1] + 11, w.box[2], w.box[3] + 11)) if w.box[1] >= 28 else w for w in words]
    agent = pdf.Word("Agent", (0, 39, 25, 49), 10, 0, False, False, False)
    seen = [PLAIN[0], ["Prompting alone", "Low (2.1)", "Moderate"], *PLAIN[2:]]
    assert check.verify(table(seen), [*lower, *label, remark, agent], Counter()).ok


def test_two_columns_of_wrapped_words_written_as_one_are_caught():
    grid = [["Part", "What", "How"], *([f"P{n}", "speaks aloud", "small phone"] for n in "abcdef")]
    assert check.verify(table(grid), printed(grid), Counter()).ok
    assert not check.verify(table([[a, f"{b} {c}", ""] for a, b, c in grid]), printed(grid), Counter()).ok
