"""The judges' trial needs errors that are really there, and the true share must follow the formula of the plan."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
import judge_tables  # noqa: E402


def test_a_planted_error_changes_one_character_of_that_value_only():
    text = "| Age | 0.45 | 10.45 |"
    changed = judge_tables.planted(text, "0.45")
    assert sum(a != b for a, b in zip(text, changed, strict=True)) == 1 and changed.endswith("| 10.45 |")


@pytest.mark.parametrize(("text", "value"), [("| 5 | 5 |", "5"), ("| 7 |", "8"), ("| – |", "–")])
def test_nothing_is_planted_where_it_would_be_unclear(text, value):
    assert judge_tables.planted(text, value) is None


def test_the_true_share():
    assert judge_tables.true_share(90, 10, 0, 0) == pytest.approx(0.9)
    assert judge_tables.true_share(90, 10, 0.1, 0.5) == pytest.approx(0.9 * 0.9 + 0.1 * 0.5)
