"""Fractions inside a sentence: two small numbers with a drawn line between them."""
from collections import Counter

import pytest
from conftest import put
from test_checker_and_ai import word

from paper2ai import fractions, pdf
from paper2ai.assemble import region_text

LINE = [word("so", 0, 100), word("w", 20, 100), word("=", 30, 100), word("(a", 50, 100), word("+", 65, 100), word("b)", 75, 100)]


def written(words, *bars):
    return region_text("text", fractions.written_out(words, bars), Counter())


@pytest.mark.parametrize(("parts", "bar", "right"), [
    ([word("1", 40, 96, 7), word("2", 40, 105, 7)], (40, 104.8, 43.5, 105.2), "so w = 1/2 (a + b)"),
    ([word("ℓ", 40, 96, 7), word("8", 40, 105, 7)], (40, 104.8, 43.5, 105.2), "so w = ℓ/8 (a + b)"),
    ([word("n", 38, 96, 7), word("+", 42, 96, 7), word("1", 46, 96, 7), word("2", 42, 105, 7)], (38, 104.8, 49.5, 105.2), "so w = (n + 1)/2 (a + b)"),
])
def test_a_fraction_with_a_drawn_line_is_written_out(parts, bar, right):
    assert written([*LINE, *parts], bar) == right


def test_an_uncertainty_keeps_both_its_parts():
    line = [word("M", 0, 100), word("=", 10, 100), word("10.4", 20, 100), word("+0.12", 40, 96.5, 6, None, True), word("−0.15", 40, 103.4, 6),
            word("for", 60, 100)]
    below = [word("all", 0, 111), word("of", 20, 111), word("these", 40, 111), word("cases", 65, 111)]
    assert written([*line, *below]) == "M = 10.4<sup>+0.12</sup> <sub>−0.15</sub> for all of these cases"


def test_a_fraction_in_a_power_stays_raised():
    parts = [word("−", 36, 98, 7, None, True), word("1", 40, 96, 5, None, True), word("2", 40, 102, 5)]
    line = [word("C", 20, 100), word("h", 31, 100)]
    assert written([*line, *parts], (40, 101.3, 42.5, 101.6)) == "C h<sup>−1/2</sup>"


def test_what_is_not_clear_stays_as_it_is():
    line = [word("a", 20, 100), word("=", 30, 100)]
    prime = [word("1", 40, 96, 7), word("2", 40, 105, 7), word("′", 42, 92, 5)]
    assert "1/2" not in written([*line, *prime], (40, 104.8, 43.5, 105.2))                   # the prime would be lost


def test_what_follows_a_fraction_does_not_run_into_it():
    parts = [word("1", 40, 96, 7), word("2", 40, 105, 7), word("σ", 60, 96, 7), word("μ", 58, 105, 7), word("s", 62, 108, 5, None, True)]
    line = [word("p", 20, 100), word("X", 44, 100, 10, None, True), word("+", 50, 100)]
    assert written([*line, *parts], (40, 104.8, 43.5, 105.2), (58, 104.8, 64.5, 105.2)) == "p 1/2 X + σ/μ<sub>s</sub>"


def test_small_print_without_a_fraction_stays_small_print():
    up, down = word("1", 40, 96, 7), word("2", 40, 105, 7)
    assert "1/2" not in written([*LINE, up, down])                                          # no line: raised and lowered
    assert "1/2" not in written([*LINE, up, down], (30, 104.8, 60, 105.2))                  # a longer line: something else
    assert "1/2" not in written([*LINE, up], (40, 104.8, 43.5, 105.2))                      # nothing below
    assert "1/2" not in written([*LINE, up, word("2", 40, 105)], (40, 104.8, 43.5, 105.2))  # a bar over a letter of the text


def test_the_drawn_line_of_a_fraction_is_found_in_the_pdf(make_pdf):
    path = make_pdf(" ".join([put("half", 50, 100), "100 698 3.9 0.4 re f 50 600 400 0.4 re f 80 500 5 30 re f"]))
    with pdf.Document(path) as document:
        assert [tuple(round(v) for v in bar) for bar in document.page(1).bars] == [(100, 102, 104, 102)]
