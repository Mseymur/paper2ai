"""Several papers at the same time."""
import os
import threading
import time

import pytest
from conftest import FakeLayout, put

from paper2ai import cli, pdf, readers, together


def tools():
    return {"process": os.getpid()}


def work(made, name, number):
    if name == "bad":
        raise ValueError("bad paper")
    if name == "limit":
        raise readers.ReaderError("The usage limit is reached", stop=True)
    time.sleep(0.2)
    return number, made["process"]


def one_page():
    return FakeLayout([("text", (0, 0, 600, 700))], [("text", (0, 0, 600, 700))], [("text", (0, 0, 600, 700))])


def test_papers_are_worked_on_in_other_processes_and_a_bad_one_does_not_stop_them():
    done = dict(together.run(work, tools, [("a", 1), ("bad", 2), ("c", 3)], 2))
    assert done["a", 1][0] == 1 and done["c", 3][0] == 3 and isinstance(done["bad", 2], ValueError)
    assert os.getpid() not in (done["a", 1][1], done["c", 3][1])


def test_after_a_limit_no_paper_is_begun_but_those_at_work_are_finished():
    done, papers = [], [("a", 1), ("limit", 2), *((f"later {n}", n) for n in range(3, 30))]
    with pytest.raises(readers.ReaderError, match="usage limit"):
        for paper, _ in together.run(work, tools, papers, 2):
            done.append(paper)
    assert ("a", 1) in done and len(done) < 10


def test_a_folder_converted_together_gives_the_same_files(make_pdf, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "Layout", one_page)
    monkeypatch.setattr(cli, "is_model_here", lambda: True)
    (tmp_path / "in").mkdir()
    for name in "abc":
        make_pdf(put(f"Paper {name}.", 50, 100), name=f"in/{name}.pdf")
    for out, several in (("one", "1"), ("three", "3")):
        assert cli.main([str(tmp_path / "in"), "--reader", "none", "--unlisted", "-o", str(tmp_path / out), "--together", several]) == 0
    files = [p.relative_to(tmp_path / "one") for p in (tmp_path / "one").rglob("*") if p.is_file()]
    assert len(files) == 10 and all((tmp_path / "one" / f).read_bytes() == (tmp_path / "three" / f).read_bytes() for f in files)
    assert capsys.readouterr().out.count("(1 pages") == 6


def test_an_account_paid_by_key_and_an_own_server_get_one_paper_at_a_time():
    assert cli._at_once(None) == cli._at_once(readers.Claude()) == cli.PAPERS_AT_ONCE
    assert cli._at_once(readers.Server("http://localhost:1/v1", "m")) == 1


def test_a_page_is_drawn_once_for_all_that_is_cut_out_of_it(make_pdf):
    with pdf.Document(make_pdf(put("One.", 50, 100))) as document:
        whole = document.picture(1, dpi=72)
        first, whole_again = document._last[1], document.picture(1, (0, 0, 50, 60), 72)
        assert document._last[1] is first and whole_again.size == (50, 60)
        whole.paste((0, 0, 0), (0, 0, 50, 60))                       # what one caller draws on it, the next must not see
        assert document.picture(1, dpi=72).getpixel((1, 1)) == (255, 255, 255)


def job(made, cancel, tell, name):
    if name == "bad":
        raise readers.ReaderError("The usage limit is reached", stop=True)
    if name == "gone":
        os._exit(3)
    tell(1, 2, f"half of {name}")
    if name == "long" and cancel.wait(20):
        raise readers.Cancelled("Cancelled")
    return made["process"]


def test_a_process_beside_the_app_tells_how_far_it_is_and_outlives_bad_papers():
    aside, never, told = together.Aside(tools), threading.Event(), []
    first = aside.run(job, ("a",), never, lambda *words: told.append(words))
    assert first != os.getpid() and told == [(1, 2, "half of a")]
    assert aside.run(job, ("b",), never, lambda *_: None) == first             # the same process, with its model loaded
    with pytest.raises(readers.ReaderError, match="usage limit") as error:
        aside.run(job, ("bad",), never, lambda *_: None)
    assert error.value.stop
    with pytest.raises(RuntimeError, match="lack of memory"):
        aside.run(job, ("gone",), never, lambda *_: None)
    assert aside.run(job, ("c",), never, lambda *_: None) != first


def test_cancelling_reaches_the_process_and_not_the_next_paper():
    aside, cancel = together.Aside(tools), threading.Event()
    with pytest.raises(readers.Cancelled):
        aside.run(job, ("long",), cancel, lambda *_: cancel.set())
    assert aside.run(job, ("next",), threading.Event(), lambda *_: None)
