"""The detailed log: off unless asked for, complete when something fails, and the same run again from kept answers."""
import json

import pytest
from conftest import FakeLayout, FakeReader, put
from test_convert import FLIPPED, GOOD, TABLE_PAGE, TABLE_REGIONS, table_answer

from paper2ai import cli, convert, log, readers


def logged(path, reader, regions):
    history = log.Log()
    return convert.convert(path, reader, FakeLayout(regions), history=history), history


def test_one_table_can_be_followed_from_the_question_to_the_file(make_pdf, tmp_path):
    reader = FakeReader(html=[table_answer(FLIPPED), table_answer(GOOD)])
    _, history = logged(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS)
    table = [e for e in history.events if e.get("item") == "table 1"]
    assert [e["step"] for e in table] == ["cut out", "AI answered", "table compared with the PDF's words", "AI answered",
                                          "table compared with the PDF's words", "table: verified"]
    assert "stands beside row" in table[2]["wrong"] and table[2]["code"].startswith("visuals.py:") and table[4]["faults"] == 0
    history.save(tmp_path / "out")
    assert "## Page 1, table 1" in (tmp_path / "out/log.md").read_text("utf-8")
    assert len((tmp_path / "out/log.jsonl").read_text("utf-8").splitlines()) == len(history.events)


def test_the_same_run_comes_back_from_kept_answers(make_pdf):
    reader, path = FakeReader(html=[table_answer(FLIPPED)] * 2), make_pdf(TABLE_PAGE)
    first = convert.convert(path, reader, FakeLayout(TABLE_REGIONS))
    again, history = logged(path, reader, TABLE_REGIONS)
    assert again.markdown == first.markdown and len(reader.asked) == 2
    assert [e["step"] for e in history.events].count("AI answered before, kept answer used") == 2


def test_a_conversion_that_fails_leaves_its_log(make_pdf, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "Layout", lambda: FakeLayout(TABLE_REGIONS))
    monkeypatch.setattr(cli, "is_model_here", lambda: True)
    monkeypatch.setattr(readers, "choose", lambda *_: FakeReader(html=[readers.ReaderError("usage limit", stop=True)]))
    assert cli.main([str(make_pdf(TABLE_PAGE)), "--log", "-o", str(tmp_path / "out")]) == 2
    events = [json.loads(line) for line in (tmp_path / "out/files/paper/log.jsonl").read_text("utf-8").splitlines()]
    assert events[-1]["step"] == "stopped" and "usage limit" in events[-1]["error"]


def test_nothing_is_kept_when_no_log_is_asked_for(make_pdf, tmp_path):
    log.note("lost", x=1)
    result = convert.convert(make_pdf(put("Hello", 50, 100)), None, FakeLayout([("text", (45, 88, 400, 104))]))
    convert.save(result, tmp_path / "out")
    assert not list((tmp_path / "out").glob("log.*"))


@pytest.mark.parametrize("fact", ["short", "x" * 100, "two\nlines", "```\nfence"])
def test_the_readable_log_shows_facts_letter_by_letter(fact):
    history = log.Log()
    with log.kept(history), log.about(page=2, item="table 1"):
        log.note("looked", fact=fact)
    assert fact in history.readable() and "Page 2, table 1" in history.readable()
