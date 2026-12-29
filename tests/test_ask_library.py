import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
import ask_library
import library_questions


def test_chance_of_an_uneven_split():
    assert ask_library.by_chance(0, 0) == 1
    assert ask_library.by_chance(5, 5) == 1
    assert ask_library.by_chance(10, 1) == pytest.approx(0.01171875)


def test_the_share_and_its_interval():
    assert ask_library.share([(10, 5)] * 4, "abcd") == (0.5, 0.5, 0.5)
    middle, low, high = ask_library.share([(10, 1), (10, 9), (10, 5)], "abc")
    assert low < middle == 0.5 < high


def test_questions_are_drawn_the_same_way_each_time_and_not_too_many_of_a_paper():
    items = [{"file": f"paper {n % 3}", "id": n} for n in range(30)]
    drawn = list(library_questions.draw(items, lambda i: str(i["id"]), 2))
    assert len(drawn) == 6 and drawn == list(library_questions.draw(items[::-1], lambda i: str(i["id"]), 2))


def test_a_caption_is_not_a_mention():
    assert library_questions.CAPTION.findall("  Table 2. Means\nas Table 3 shows\nFig. 4: Ranks") == [("Table", "2"), ("Fig.", "4")]


def test_a_look_at_the_paper_overrules_the_key_for_all_arms_or_for_one_answer():
    grades = [{"id": i, "arm": arm, "model": "m", "verdict": v} for i, arm, v in (
        ("a", "pdf", "wrong"), ("a", "ours", "none"), ("b", "pdf", "wrong"), ("c", "ours", "wrong"), ("d", "pdf", "wrong"), ("d", "ours", "wrong"))]
    seen = ask_library.checked(grades, {"right": {"a": "why", "d pdf m": "why"}, "drop": {"b": "why"}})
    assert [(g["id"], g["verdict"]) for g in seen] == [("a", "right"), ("a", "none"), ("c", "wrong"), ("d", "right"), ("d", "wrong")]


def test_holm_never_lowers_and_keeps_the_order():
    assert ask_library.corrected({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.005}) == pytest.approx({"d": 0.02, "a": 0.03, "c": 0.06, "b": 0.06})


def test_each_cell_of_a_table_is_judged_and_a_missing_row_is_not_found():
    question = {"task": "compare", "studies": {"Paper A": {"design": "within"}, "Paper B": {"design": "between"}}}
    record = {"rows": [{"study": " paper a", "design": "within subjects"}]}
    assert [(name, given) for name, _, _, given in ask_library.pieces(question, record)] == [
        ("Paper A: design", "within subjects"), ("Paper B: design", "not found")]


def test_a_question_without_an_answer_is_asked_again_and_only_after_five_starts_kept_as_not_found(tmp_path, monkeypatch):
    asked = []

    def run(question, folder, model):
        asked.append(folder.name)
        raise RuntimeError("too long")

    monkeypatch.setattr(ask_library, "run", run)
    question = [{"id": "1", "task": "find"}]
    with pytest.raises(SystemExit, match="broke 3 times at once"):                              # the network is gone: that says nothing about the question
        ask_library.ask(tmp_path, tmp_path / "out", question, ["pdf"], "haiku:low", 1)
    monkeypatch.setattr(ask_library, "AT_ONCE_BROKEN", -1)
    for _ in range(4):
        with pytest.raises(SystemExit, match="got no answer, run again"):
            ask_library.ask(tmp_path, tmp_path / "out", question, ["pdf"], "haiku:low", 1)
        assert not ask_library.records(tmp_path / "out")
    ask_library.ask(tmp_path, tmp_path / "out", question, ["pdf"], "haiku:low", 1)
    record, = ask_library.records(tmp_path / "out")
    assert len(asked) == 6 * ask_library.TRIES and len(record["failures"]) == ask_library.TRIES and record["answer"] == "not found"


def test_a_usage_limit_stops_and_is_not_scored(tmp_path, monkeypatch):
    def run(question, folder, model):
        raise ask_library.Limit("You have hit your limit")

    monkeypatch.setattr(ask_library, "run", run)
    with pytest.raises(SystemExit):
        ask_library.ask(tmp_path, tmp_path / "out", [{"id": "1", "task": "find"}], ["pdf"], "haiku:low", 1)
    assert not ask_library.records(tmp_path / "out")
