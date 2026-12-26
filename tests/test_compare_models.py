"""The arithmetic of the model comparison."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
import compare_models  # noqa: E402
import olmocr_bench  # noqa: E402


def test_fresh_pages_were_in_no_earlier_sample_and_the_final_ones_stay_apart(tmp_path):
    for category, count in {"tables": 160, "multi_column": 130, "headers_footers": 100}.items():
        (tmp_path / "pdfs" / category).mkdir(parents=True)
        for number in range(count):
            (tmp_path / "pdfs" / category / f"{number}.pdf").touch()
    dev, held, final = (olmocr_bench.sample(tmp_path, split) for split in ("dev", "held-out", "final"))
    for category in final:
        assert final[category] and not set(final[category]) & {*dev[category], *held[category]}
    models = set(olmocr_bench.fresh(tmp_path, "tables")[:olmocr_bench.FOR_MODELS])
    assert not models & set(final["tables"]) and len(models | {*dev["tables"], *held["tables"], *final["tables"]}) == 160


def test_the_price_counts_what_went_in_and_what_came_out():
    used = [{"model": "claude-haiku-5-5-20261001", "input": 1_000_000, "output": 2_000_000}]
    assert compare_models.dollars(used) == pytest.approx(0.1 + 2 * 0.5)


def test_an_unknown_model_has_no_silent_price():
    with pytest.raises(StopIteration):
        compare_models.dollars([{"model": "new", "input": 1, "output": 1}])


def test_the_interval_is_zero_for_equals_and_below_zero_for_a_clear_loser():
    assert compare_models.interval([(3, 3, 4)] * 10) == (0, 0)
    low, high = compare_models.interval([(1, 4, 4), (2, 4, 4), (1, 3, 4)] * 5)
    assert low < high < 0
    low, high = compare_models.interval([(4, 0, 4), (0, 4, 4)] * 5)
    assert low < 0 < high


def test_facts_come_from_the_log():
    events = [{"item": "table 1", "step": "cut out", "words": "a b\nc"},
              {"item": "table 1", "step": "AI gave no usable answer", "error": "late"},
              {"item": "table 1", "step": "AI answered", "answer": {"html": "<table>", "_used": {"input": 5}}},
              {"item": "table 1", "step": "table compared with the PDF's words", "faults": 0, "words": 7, "table": "T"},
              {"item": "table 1", "step": "table: verified", "ours": "T", "why": ""}]
    found = compare_models.facts(events)
    assert found["words"] == 3 and found["requests"] == [{"input": 5}] and found["failures"] == ["late"]
    assert found["first"] == [{"faults": 0, "words": 7}]
    refused = compare_models.facts([{"item": "table 1", "step": "no table from this answer", "why": "declined"}, *events[3:]])
    assert refused["first"] == [None]                                        # not the faults of the second answer
    assert found["tables"][0]["state"] == "verified" and found["tables"][0]["answers"] == ["<table>"]


def test_a_request_without_a_price_counts_as_the_average():
    known = {"model": "claude-haiku-5-5", "input": 1_000_000, "output": 0}
    assert compare_models.dollars([known, {}]) == pytest.approx(2 * compare_models.dollars([known]))
