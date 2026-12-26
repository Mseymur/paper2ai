"""The interval of the comparison with other converters."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
from compare_tools import lead  # noqa: E402


def test_the_lead_counts_tests_and_the_interval_counts_pages():
    ours = {(page, test): True for page in "abcd" for test in range(5)}
    other = {(page, test): page != "a" for page, test in ours}
    points, low, high = lead(ours, other)
    assert points == 25 and low == 0 and high >= 75          # all of the lead comes from one page: it could be chance
    assert lead(ours, ours) == (0, 0, 0)
