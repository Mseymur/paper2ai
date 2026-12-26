"""The scripts that count mistakes on scanned pages must count planted ones, and nothing that only looks different."""
import random

import make_scans
import pytest
import scan_errors as se
import score_scans
from PIL import Image

TRUE = "The mean was 0.154 in 12 groups and −0.31 in the other. All of them agreed by 95%."


@pytest.mark.parametrize("read", [
    "The mean was **0.154** in 12 groups and $-0.31$ in the other. All of them agreed by 95\\%.",
    "All of them agreed by 95%. The mean was 0.154 in 12 groups and −0.31 in the other.",
    "The mean was <u>0.154</u> in 12 gr-\noups, and -0.31 in the other; all of them agreed by 95%"])
def test_what_only_looks_different_is_no_difference(read):
    assert se.differences(se.words(read), se.words(TRUE)) == []


@pytest.mark.parametrize(("old", "new", "count"), [
    ("0.154", "0.134", {"wrong": 1, "missing": 1, "wrong numbers": 1, "missing numbers": 1}),
    ("−0.31", "0.31", {"wrong": 1, "missing": 1, "wrong numbers": 1, "missing numbers": 1}),
    ("95%", "95", {"wrong": 1, "missing": 1, "wrong numbers": 1, "missing numbers": 1}),
    ("groups", "", {"wrong": 0, "missing": 1, "wrong numbers": 0, "missing numbers": 0}),
    ("groups", "large groups", {"wrong": 1, "missing": 0, "wrong numbers": 0, "missing numbers": 0})])
def test_a_planted_mistake_is_counted_once(old, new, count):
    assert se.counted(se.differences(se.words(TRUE.replace(old, new)), se.words(TRUE))) == count


def test_a_marked_mistake_is_told_from_a_silent_one():
    marked, _ = score_scans.page_score(TRUE.replace("0.154", "0.134[?]"), TRUE)
    silent, wrong = score_scans.page_score(TRUE.replace("0.154", "0.134"), TRUE)
    careful, _ = score_scans.page_score(TRUE.replace("12", "12[?]"), TRUE)
    assert marked["numbers: wrong and marked"] == 1 and marked["pages warned"] == 1
    assert silent["numbers: wrong"] == silent["numbers: wrong, page without any mark"] == 1 and wrong == [("0.134", False)]
    assert careful["numbers: right but marked"] == 1 and careful["numbers: wrong"] == 0


def test_unreadable_is_a_gap_and_no_mistake():
    found, _ = score_scans.page_score(TRUE.replace("0.154", "[unreadable]"), TRUE)
    assert found["numbers: wrong"] == found["names and words: wrong"] == 0 and found["missing"] == found["pages warned"] == 1


def test_pages_are_found_by_their_marks():
    assert se.pages("head\n<!-- page 2, printed 823 -->\nTwo\n<!-- page 3 -->\nThree")[2].strip() == "Two"
    assert se.pages("a <!-- page 3 --> end\n<!-- page 2 -->\nTwo\n<!-- page 3 -->\nThree")[3].split() == ["end", "Three"]


@pytest.mark.parametrize("level", make_scans.LEVELS)
def test_a_pretend_scan_keeps_its_size_and_is_the_same_each_time(level):
    page = Image.new("RGB", (120, 160), "white")
    first, again = (make_scans.dirty(page, level, random.Random(1)) for _ in range(2))
    assert first.size == page.size and first.tobytes() == again.tobytes()


def test_every_third_drawn_page_has_a_table():
    found = {f"p{i}": {1: "text", 2: "| a |\n"} if i % 2 else {1: "text"} for i in range(40)}
    chosen = make_scans.draw(found, 9, random.Random(3))
    assert len({p for p, _ in chosen}) == 9 and all(n == 2 for _, n in chosen[::3])
