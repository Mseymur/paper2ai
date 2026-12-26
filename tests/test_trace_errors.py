"""The error trace must name the right step."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
import trace_errors  # noqa: E402

PAGE = {"tables": [{"answers": ["A1", "A2"], "chosen": "B", "kept": "C"}, {"answers": [], "chosen": "", "kept": "D"}], "file": "E"}


@pytest.mark.parametrize(("path", "words"), [("yyyy", "right all"), ("nnnn", "wrong from"), ("yynn", "ruined"), ("ynnn", "ruined"),
                                             ("nyyy", "repaired"), ("nnny", "whole page"), ("nyyn", "lost")])
def test_each_path_through_the_steps_has_its_meaning(path, words):
    assert words in trace_errors.meaning(path)


def test_the_text_after_each_step():
    assert [trace_errors.text_after(PAGE, step).split() for step in trace_errors.STEPS] == [["A1"], ["B"], ["C", "D"], ["E"]]
