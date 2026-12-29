"""The folder of a way is copied, never written into, also when it is a link."""
import pytest

ask_library = pytest.importorskip("ask_library")


def test_the_kept_answers_and_logs_of_the_apps_are_closed_to_the_ai_that_is_asked():
    said = " ".join(ask_library.tools({}))
    assert "/.cache" in said and "/.claude/projects" in said and "/.codex" in said and "allowRead" in said
    assert len(said) < 20_000                         # with thousands of paths no shell starts any more


def test_a_link_to_the_papers_is_not_written_into(tmp_path, monkeypatch):
    (tmp_path / "pdf").mkdir()
    (tmp_path / "pdf/a.pdf").write_text("x")
    (tmp_path / "link").symlink_to(tmp_path / "pdf")
    seen = []
    monkeypatch.setattr(ask_library.other_apps, "app_of", lambda model: "codex")
    monkeypatch.setattr(ask_library.other_apps, "converse", lambda words, copy, *rest: seen.append((copy / ".work").is_dir()) or [{"rows": [], "tokens": 1, "written": 1, "dollars": 0, "steps": [], "seconds": 1}])
    monkeypatch.setitem(ask_library.SCHEMAS, "try", {"rows": {"type": "array"}})
    monkeypatch.setitem(ask_library.TASKS, "try", "{question}")
    ask_library.run({"task": "try", "question": "?"}, tmp_path / "link", "gpt")
    assert seen == [True] and [p.name for p in (tmp_path / "pdf").iterdir()] == ["a.pdf"]


@pytest.mark.parametrize("words, limit", [("529 Overloaded", True), ("You're out of extra usage", True), ("Connection error", False), ("Please run /login", False), ("OAuth token has expired", False)])
def test_a_broken_line_is_never_an_answer(words, limit):
    ask_long = pytest.importorskip("ask_long")
    with pytest.raises(ask_library.Limit if limit else RuntimeError):
        ask_long.noted({"result": words, "is_error": True}, [], 0)
