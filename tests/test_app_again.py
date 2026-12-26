"""A second run of a paper: found by a review on 23 Dec 2026."""
import threading

import pytest

from paper2ai import app, apps, cli, readers


@pytest.fixture
def jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(threading.Thread, "start", lambda self: None)            # the test takes the place of the worker
    return app.Jobs(tmp_path)


def test_a_failed_second_run_keeps_the_first_result(jobs, tmp_path):
    key = jobs.add("a.pdf", b"%PDF", "none", "", False)
    jobs.jobs[key].update(state="done", target=tmp_path / "a.md", finished=tmp_path / "a.md")
    jobs.again(key, has_log=True)
    jobs.cancel(key)
    assert jobs.jobs[key]["state"] == "done" and jobs.jobs[key]["target"] == tmp_path / "a.md"
    assert "Cancelled" in jobs.jobs[key]["message"] and "finished" not in jobs.show()[0]


def test_a_first_run_that_is_cancelled_is_cancelled(jobs):
    key = jobs.add("a.pdf", b"%PDF", "none", "", False)
    jobs.cancel(key)
    assert jobs.jobs[key]["state"] == "cancelled"


def test_the_log_of_a_failed_run_does_not_send_the_next_run_elsewhere(tmp_path):
    files = tmp_path / "files/paper"
    files.mkdir(parents=True)
    (files / "log.md").touch()
    (files / "log.jsonl").touch()
    assert cli._is_free("paper", tmp_path, "paper.pdf")
    (files / "notes.txt").touch()
    assert not cli._is_free("paper", tmp_path, "paper.pdf")


def test_an_effort_can_never_be_an_option_of_the_app(tmp_path):
    with pytest.raises(readers.ReaderError, match="not an effort"):
        apps.Claude("sonnet:--dangerously-skip-permissions")._command(tmp_path, "x", {})


def test_signing_in_to_an_app_that_was_removed_says_so(monkeypatch):
    monkeypatch.setattr(apps.Claude, "find", classmethod(lambda cls: None))
    with pytest.raises(readers.ReaderError, match="not installed"):
        apps.Claude.sign_in()
