from collections import Counter

import pytest
from test_checker_and_ai import word

from paper2ai.assemble import region_text


def lines(*rows, label="text"):
    words = [word(part, 40 * i, 14 * r) for r, row in enumerate(rows) for i, part in enumerate(row.split())]
    return region_text(label, words, Counter()).split("\n")


@pytest.mark.parametrize("marks", [("1.", "2.", "3."), ("(a)", "(b)", "(c)"), ("4)", "5)", "6)")])
def test_items_of_a_numbered_list_stand_on_lines_of_their_own(marks):
    a, b, c = marks
    assert lines("We ask:", f"{a} Who came", "and why", f"{b} When", f"{c} Where") == ["We ask:", f"{a} Who came and why", f"{b} When", f"{c} Where"]


@pytest.mark.parametrize("rows", [("as shown in Table", "2. The rest of", "the text"), ("in the years", "5. of May and", "9. of June"), ("see", "(1) and", "2. too")])
def test_a_number_that_opens_a_line_by_chance_is_no_item(rows):
    assert len(lines(*rows)) == 1


def test_references_stay_whole():
    assert len(lines("1. Lee, Tests.", "2. Kim, More.", label="reference_content")) == 1
