"""The AI had read these right, and the program took it away again (found in 60 new papers, 24 Dec 2026)."""
from collections import Counter
from dataclasses import replace

import pytest
from conftest import FakeReader
from PIL import Image
from test_checker_and_ai import verify, word
from test_planted import printed

from paper2ai import asdrawn, prompts, tables, visuals
from paper2ai.cutoff import whole_tables
from paper2ai.layout import Region
from paper2ai.text import line_text, lines

PICTURE = Image.new("RGB", (40, 30), "white")
ROWS = [["Model", "Value"], ["Net", "1.5"], ["Tiny", "2.5"]]


def text_of(verdict, row, col):
    return next(c.text for c in verdict.table.cells if (c.row, c.col) == (row, col))


def with_sign(size=6, top=12, glued=True):
    words = printed(ROWS)
    at = next(i for i, w in enumerate(words) if w.text == "Net")
    return [*words[:at + 1], word("−", words[at].box[2], top, size, 4, glued), *words[at + 1:]]


@pytest.mark.parametrize("seen", ["Net<sup>−</sup>", "Net"])
def test_a_raised_minus_behind_a_name_stays_and_comes_back(seen):
    verdict = verify([ROWS[0], [seen, "1.5"], ROWS[2]], with_sign())
    assert verdict.ok and text_of(verdict, 1, 0) == "Net<sup>−</sup>"


def test_a_minus_on_the_line_behind_a_name_is_not_taken_from_the_ai():
    verdict = verify([ROWS[0], ["Net−", "1.5"], ROWS[2]], with_sign(10, 14))
    assert verdict.ok and "−" in text_of(verdict, 1, 0)


def test_a_minus_that_is_nowhere_on_the_page_is_not_believed():
    assert "−" not in text_of(verify([ROWS[0], ["Net<sup>−</sup>", "1.5"], ROWS[2]], printed(ROWS)), 1, 0)


@pytest.mark.parametrize(("stored", "seen"), [("C", "C\u0305"), ("r", "r\u0304"), ("C", "𝒞\u0305"), ("H", "ℋ"), ("√ s/t", "√(s/t)"), ("√ 2/3", "√(2/3)"), ("5 6 x", "<sup>5</sup>⁄<sub>6</sub> x"), ("ln 1 2", "ln ½")])
def test_what_is_drawn_and_not_stored_is_left_as_the_ai_read_it_and_said(stored, seen):
    grid = [["Name", "Value"], [stored, "1.5"], ["Tiny", "2.5"]]
    words = printed(grid)
    verdict = verify([grid[0], [seen, "1.5"], grid[2]], words)
    assert verdict.ok and text_of(verdict, 1, 0) == seen
    if "<" in seen:
        return
    reading = visuals.read_table(FakeReader(html=[{"html": f"<table><tr><td>Name</td><td>Value</td></tr><tr><td>{seen}</td><td>1.5</td></tr>"
                                                  "<tr><td>Tiny</td><td>2.5</td></tr></table>", "notes": ""}]), PICTURE, words, Counter())
    assert reading.state == "verified" and reading.markdown.count(seen) == 2


def test_other_letters_and_brackets_are_still_compared():
    grid = [["Name", "Value"], ["C", "1.5"], ["Rene", "2.5"], ["√(x) y", "3.5"]]
    assert not verify([["Name", "Value"], ["C", "15⁄2"]], printed([["Name", "Value"], ["C", "14 2"]])).ok
    for row, wrong in ((1, "D\u0305"), (2, "Renc"), (3, "√x y")):
        assert not verify([[wrong, r[1]] if i == row else r for i, r in enumerate(grid)], printed(grid)).ok


def test_a_bar_stored_as_text_is_compared():
    grid = [["Group", "No"], ["4", "81"], ["1", "2"]]
    words = printed(grid)
    at = next(i for i, w in enumerate(words) if w.text == "4")
    words = [*words[:at], word("¯", words[at].box[0], words[at].box[1] - 2, 10, 5), word("4", *words[at].box[:2], 10, 5, True), *words[at + 1:]]
    assert verify([grid[0], ["4\u0305", "81"], grid[2]], words).ok
    assert not verify(grid, words).ok


def test_the_ai_is_told_how_to_write_a_root_only_where_there_is_one():
    asked = []
    for grid in (ROWS, [ROWS[0], ["√ s/t", "1.5"], ROWS[2]]):
        reader = FakeReader(html=[{"html": "<table><tr><td>x</td></tr></table>", "notes": ""}] * 2)
        visuals.read_table(reader, PICTURE, printed(grid), Counter())
        asked.append(prompts.ROOTS in reader.asked[0])
    assert asked == [False, True]


def row(y, *cells, left=10, step=60):
    return [word(value, left + step * i, y) for i, value in enumerate(cells)]


TABLE = Region("table", (8, 0, 250, 40), 0.9, 1)


def grown(loose, *others):
    return whole_tables([TABLE, *others], loose)[0].box


def test_rows_of_a_table_that_was_cut_too_short_are_taken_in():
    rows = [row(46, "Net", "1.5", "2.5", "3.5"), row(60, "Variants"), row(74, "Tiny", "1.1", "2.2", "3.3")]
    assert grown(rows) == (8, 0, 250, 84)


def test_text_and_headings_under_a_table_stay_outside():
    assert grown([row(46, "Variants"), row(60, "More", "words", step=26)]) == TABLE.box
    assert grown([row(90, "Net", "1.5", "2.5", "3.5")]) == TABLE.box
    assert grown([row(46, "Net", "1.5", "2.5", "3.5", left=200)]) == TABLE.box
    assert grown([row(60, "Net", "1.5", "2.5", "3.5")], Region("text", (0, 42, 250, 58), 0.9, 2)) == TABLE.box


def test_the_better_spelling_stays_where_both_say_the_same():
    grid = [["Name", "Value"], ["Rate", "0.5 K s−1"], ["Heat", "43.0 ◦C"]]
    verdict = verify([grid[0], ["Rate", "0.5 K s<sup>−1</sup>"], ["Heat", "43.0 °C"]], printed(grid))
    assert verdict.ok and text_of(verdict, 1, 1) == "0.5 K s<sup>−1</sup>" and text_of(verdict, 2, 1) == "43.0 °C"


OVER = '<span style="text-decoration:overline">'


@pytest.mark.parametrize(("html", "written"), [
    (f"{OVER}<i>r</i></span>", "r̄"),
    (f"min<sub>{OVER}Ω</span></sub> u", "min<sub>Ω̄</sub> u"),
    (f"√{OVER}<i>s</i>/<i>t</i></span> for", "√(s/t) for"),
    (f'F = {OVER.replace(":", ": ")}u′<sub>K</sub>ω′<sub>M</sub></span>', "F = overline(u′<sub>K</sub>ω′<sub>M</sub>)"),
    (f"{OVER}f(x) + 1</span>, y", "overline(f(x) + 1), y"),
    (f"a {OVER}bc", "a bc"),
    (f"{OVER}</span>7", "7"),
    ('<span style="color:red">[39]</span>', "[39]"),
])
def test_a_line_the_ai_draws_over_letters_is_kept(html, written):
    assert tables.parse(f"<table><tr><td>{html}</td><td>1</td></tr></table>")[0].cells[0].text == written


def test_a_line_over_several_letters_agrees_with_the_pdf_and_hides_nothing():
    assert asdrawn.as_stored("F = overline(u′ω′)", "F = u′ω′") == "F = u′ω′"
    assert asdrawn.as_stored("overline(f(x) + 1)", "f(x) + 1") == "f(x) + 1"
    assert asdrawn.as_stored("overline(x)", "write overline(x) here") == "overline(x)"


def test_a_point_from_another_font_stays_a_decimal_point():
    row = [replace(word("41", 0, 10, 10, 10), drop=2.2), replace(word(".", 10, 12.3, 7, 2, True), drop=1.5),
           replace(word("6", 12, 10, 10, 5, True), drop=2.2)]                 # smaller, but it stands on the same line
    assert line_text(row) == "41.6"
    power = [word("10", 0, 10, 10, 10), word("1", 10, 8, 7, 4, True), word(".", 14, 8, 7, 2, True), word("5", 16, 8, 7, 4, True)]
    assert line_text(power) == "10<sup>1.5</sup>"
    index = [word("x", 0, 10, 10, 5), word("s", 5, 17, 7, 4, True), word(",", 9, 17, 7, 2, True), word("t", 11, 17, 7, 4, True)]
    assert line_text(index) == "x<sub>s,t</sub>"


def test_the_minus_of_a_power_goes_with_its_digit():
    minus, digit = word("−", 10, 7, 7, 6, True), word("3", 16, 7, 7, 4, True)          # as `pdf._with_level_signs` delivers it
    assert line_text([word("10", 0, 10, 10, 10), minus, digit]) == "10<sup>−3</sup>"
    apart = replace(minus, box=(8.5, *minus.box[1:]), glued=False)
    assert line_text([word("K", 0, 10, 10, 6), apart, digit]) == "K <sup>−3</sup>"
    assert line_text([word("p", 0, 10, 10, 5), word("1", 5, 7, 7, 5, True), minus, replace(digit, text="σ")]) == "p<sup>1−σ</sup>"


def test_the_thin_gap_at_small_print_is_no_space():
    row = [word("e", 0, 10, 10, 5), word("x", 5.8, 7, 7, 4), word(",", 10.5, 10, 10, 2), word("as", 15, 10, 10, 9)]
    assert line_text(row) == "e<sup>x</sup>, as"


def test_a_root_stands_in_the_line_of_what_it_covers():
    above = [word("whose", 0, 106), word("scale", 30, 106), word("we", 60, 106)]
    below = [word("as", 0, 118), word("θ", 48, 118), word("grows", 58, 118)]
    root = word("√", 40, 109, 17, 8)                                  # hangs down from the line above
    assert [line_text(row) for row in lines([*above, root, *below])] == ["whose scale we", "as √θ grows"]
    assert "√" in " ".join(line_text(row) for row in lines([*above, root]))                    # nothing behind it: kept


@pytest.mark.parametrize(("pieces", "right"), [
    ([("−", 0, 10), ("1", 4, 7), ("/", 0, 10), ("2", -3, 7)], "(n) −<sup>1</sup>/<sub>2</sub>"),
    ([("−", 0, 10), ("1", 4, 7), ("H", 0, 10)], "(n) −<sup>1</sup>H"),
    ([("t", 0, 10), (".", -3, 7), ("025", -3, 7)], "(n) t<sub>.025</sub>"),
    ([("L", -3, 7), ("2", 0, 5)], "(n) <sub>L2</sub>"),               # the norm of L²: not "L, times 2"
])
def test_a_minus_before_small_print_is_not_always_its_sign(pieces, right):
    row, x = [word("(n)", 0, 10)], 18
    for i, (text, up, size) in enumerate(pieces):
        row.append(replace(word(text, x, 10 - up + (10 - size) / 2, size, None, i > 0), drop=0.23 * size))
        x = row[-1].box[2]
    row[0] = replace(row[0], drop=2.3)
    assert line_text(row) == right


def test_a_decimal_point_from_another_font_does_not_spoil_a_table():
    grid = [["Name", "Value"], ["Net", "41"], ["Tiny", "2.5"]]
    words = printed(grid)
    at = next(i for i, w in enumerate(words) if w.text == "41")
    x, y = words[at].box[2], words[at].box[1]
    words = [*words[:at + 1], word(".", x, y + 7, 7, 2, True), word("6", x + 2, y, 10, 5, True), *words[at + 1:]]
    verdict = verify([grid[0], ["Net", "41.6"], grid[2]], words)
    assert verdict.ok and text_of(verdict, 1, 1) == "41.6"


def with_cell(pieces):
    """A table whose middle value is printed as these (text, raised by, size) pieces, glued to one another."""
    words = printed([["Name", "Value"], ["Net", "XX"], ["Tiny", "2.5"]])
    at = next(i for i, w in enumerate(words) if w.text == "XX")
    x, y = words[at].box[:2]
    made = []
    for value, up, size in pieces:
        made.append(word(value, x, y - up + (10 - size) / 2, size, 5 * len(value), bool(made)))
        x += 5 * len(value)
    return [*words[:at], *made, *words[at + 1:]]


@pytest.mark.parametrize(("seen", "pieces"), [
    ("Δμ", [("∆µ", 0, 10)]),
    ("U(2′′, 20′′)", [("U", 0, 10), ("(2", -2, 7), ("′′,", 2, 7), ("20", -2, 7), ("′′", 2, 7), (")", -2, 7)]),
    ("Γ<sub>2</sub><sup>−</sup>", [("Γ", 0, 10), ("−", 4, 7), ("2", -3, 7)]),
    ("User k's", [("User", 0, 10), ("k’s", 0, 10)]),
    ("max_dd", [("max", 0, 10), ("dd", 0, 10)]),
    ("3d<sub>z<sup>2</sup></sub>", [("3d", 0, 10), ("z", -3, 7), ("2", 0, 5)]),
    ("τ<sub>e</sub> (min)", [("τe", -3, 7), (" ", 0, 10), ("(min)", 0, 10)]),
    ("ϕ<sub>2, prog</sub>", [("ϕ", 0, 10), ("2,", -3, 7), (" ", -3, 7), ("prog", -3, 7)]),
    ("r (″)", [("r", 0, 10), (" ", 0, 10), ("(", 0, 10), ("′′", 4, 7), (")", 0, 10)]),
    ("DRR − 1", [("DRR", 0, 10), (" ", 0, 10), ("−1", 0, 10)]),
    ("5 \u03a9", [("5", 0, 10), (" ", 0, 10), ("\u2126", 0, 10)]),
])
def test_what_the_ai_read_as_well_as_the_pdf_stays_as_the_ai_wrote_it(seen, pieces):
    verdict = verify([["Name", "Value"], ["Net", seen], ["Tiny", "2.5"]], with_cell(pieces))
    assert text_of(verdict, 1, 1) == seen


@pytest.mark.parametrize(("seen", "pieces", "right"), [
    ("3 mw", [("3 MW", 0, 10)], "3 MW"),
    ("5.10", [("5·10", 0, 10)], "5·10"),
    ("cm−2", [("cm", 0, 10), ("−2", 4, 7)], "cm<sup>−2</sup>"),
    ("105 m<sup>2</sup>", [("10", 0, 10), ("5", 4, 7), ("m", 0, 10), ("2", 4, 7)], "10<sup>5</sup>m<sup>2</sup>"),
    ("10-15", [("10–15", 0, 10)], "10-15"),
    ("maxdd", [("max_dd", 0, 10)], "max_dd"),
    ("0.48<sup>9</sup>", [("0.48", 0, 10), ("9", 0, 10)], "0.489"),
    ("1015", [("10–15", 0, 10)], "10–15"),
    # found by an agent told to break the rule that the AI's spelling stays
    ("105 e−", [("10", 0, 10), ("5", 4, 7), (" ", 0, 10), ("e", 0, 10), ("−", 4, 7)], "10<sup>5</sup> e<sup>−</sup>"),
    ("0.472*", [("0.47", 0, 10), ("2", 4, 7), ("*", 4, 7)], "0.47<sup>2*</sup>"),
    ("13C", [("13", 4, 7), ("C", 0, 10)], "<sup>13</sup>C"),
    ("OH radical", [("OH", 0, 10), ("−", 4, 7), (" ", 0, 10), ("radical", 0, 10)], "OH<sup>−</sup> radical"),
    ("m<sup>−2</sup>s<sup>1</sup>", [("m", 0, 10), ("2", 4, 7), ("s", 0, 10), ("−1", 4, 7)], "m<sup>2</sup>s<sup>−1</sup>"),
    ("5 Mm", [("5", 0, 10), (" ", 0, 10), ("mM", 0, 10)], "5 mM"),
    ("106", [("10^6", 0, 10)], "10^6"),
    ("Yildiz", [("Yıldız", 0, 10)], "Yıldız"),
    ("10n cm<sup>−3</sup>", [("10", 0, 10), ("n", 4, 7), ("cm", 0, 10), ("−3", 4, 7)], "10<sup>n</sup>cm<sup>−3</sup>"),
])
def test_what_the_pdf_knows_better_is_still_taken_from_it(seen, pieces, right):
    verdict = verify([["Name", "Value"], ["Net", seen], ["Tiny", "2.5"]], with_cell(pieces))
    assert text_of(verdict, 1, 1) == right


def test_a_bar_does_not_hide_a_wrong_letter_in_its_cell():
    def read_as(seen):
        return verify([["Name", "Value"], ["Net", seen], ["Tiny", "2.5"]], with_cell([("X", 0, 10), (" ", 0, 10), ("3", 0, 10), (" ", 0, 10), ("MW", 0, 10)]))
    assert read_as("X̄ 3 MW").ok and not read_as("X̄ 3 mw").ok
