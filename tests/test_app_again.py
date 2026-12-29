"""A second run of a paper: found by a review on 23 Dec 2026."""
import threading
import time

import pytest
from conftest import FakeLayout, pdf_bytes, put

from paper2ai import app, apps, cli, library, readers
from paper2ai.pdf import PdfError


def one_page(_):
    return FakeLayout(*[[("text", (0, 0, 600, 700))]] * 3)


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


def test_only_a_run_that_ended_badly_can_be_forgotten(jobs):
    key = jobs.add("a.pdf", b"%PDF", "none", "", False)
    jobs.forget(key)
    assert key in jobs.jobs
    jobs.cancel(key)
    jobs.forget(key)
    assert jobs.show() == []


def test_the_log_of_a_failed_run_does_not_send_the_next_run_elsewhere(tmp_path):
    files = tmp_path / "files/paper"
    files.mkdir(parents=True)
    (files / "log.md").touch()
    (files / "log.jsonl").touch()
    assert cli.is_free("paper", tmp_path, "paper.pdf")
    (files / "notes.txt").touch()
    assert not cli.is_free("paper", tmp_path, "paper.pdf")


def test_an_effort_can_never_be_an_option_of_the_app(tmp_path):
    with pytest.raises(readers.ReaderError, match="not an effort"):
        apps.Claude("sonnet:--dangerously-skip-permissions")._command(tmp_path, "x", {})


def test_signing_in_to_an_app_that_was_removed_says_so(monkeypatch):
    monkeypatch.setattr(apps.Claude, "find", classmethod(lambda cls: None))
    with pytest.raises(readers.ReaderError, match="not installed"):
        apps.Claude.sign_in()


def test_papers_behind_a_forgotten_one_are_still_read(tmp_path, monkeypatch):
    begun, go_on = threading.Event(), threading.Event()

    def convert(*_, **__):
        begun.set()
        go_on.wait(5)
        raise PdfError("cannot be read")
    monkeypatch.setattr(app, "convert", convert)
    monkeypatch.setattr(app, "Layout", lambda: None)
    jobs = app.Jobs(tmp_path)
    keys = [jobs.add(f"{name}.pdf", b"%PDF", "none", "", False) for name in "abc"]
    assert begun.wait(5)
    jobs.cancel(keys[1])
    jobs.forget(keys[1])
    go_on.set()
    for _ in range(200):
        if [job["state"] for job in jobs.show()] == ["failed", "failed"]:
            return
        time.sleep(0.02)
    raise AssertionError("the paper behind it was never read")


def test_apps_get_several_papers_at_once_and_a_key_one_after_the_other(jobs):
    by_app = [jobs.add(f"{n}.pdf", b"%PDF", "claude", "") for n in range(2)]
    by_key = [jobs.add(f"key {n}.pdf", b"%PDF", "google-key", "") for n in range(2)]
    begun = [jobs._next()["id"] for _ in range(3)]
    assert begun == [*by_app, by_key[0]] and jobs._next() is None
    jobs.jobs[by_key[0]]["state"] = "done"
    assert jobs._next()["id"] == by_key[1]


def test_papers_read_side_by_side_are_all_saved_in_one_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER2AI_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(app, "model_path", lambda: None)
    monkeypatch.setattr(app, "_quiet_layout", one_page)
    library.settle(tmp_path / "Papers")
    jobs = app.Jobs(tmp_path, 2)
    for name in "abc":
        jobs.add(f"{name}.pdf", pdf_bytes(put(f"Paper {name}.", 50, 100)), "none", "", log=name == "c")
    until = time.monotonic() + 30
    while any(job["state"] in ("waiting", "running") for job in jobs.show()) and time.monotonic() < until:
        time.sleep(0.05)
    assert [job["state"] for job in jobs.show()] == ["done"] * 3, [job["message"] for job in jobs.show()]
    assert {p.name for p in (tmp_path / "Papers").glob("?.md")} == {"a.md", "b.md", "c.md"}
    assert (tmp_path / "Papers/files/c/log.md").exists() and (tmp_path / "Papers/00-START-HERE.md").exists()
