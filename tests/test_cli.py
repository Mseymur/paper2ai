
import pytest
from conftest import FakeLayout, put

from paper2ai import cli, layout, readers


@pytest.fixture(autouse=True)
def told_layout(monkeypatch):
    monkeypatch.setattr(cli, "Layout", lambda: FakeLayout(*[[("text", (0, 0, 600, 700))]] * 9))
    monkeypatch.setattr(cli, "is_model_here", lambda: True)


def test_a_folder_is_converted_and_a_bad_file_does_not_stop_it(make_pdf, tmp_path, capsys):
    make_pdf(put("One.", 50, 100), name="a.pdf")
    make_pdf(put("Two.", 50, 100), name="b.PDF")
    (tmp_path / "bad.pdf").write_text("x")
    assert cli.main([str(tmp_path), "--reader", "none", "-o", str(tmp_path / "out")]) == 1
    assert "One." in (tmp_path / "out/a.md").read_text() and "Two." in (tmp_path / "out/b.md").read_text()
    said = capsys.readouterr()
    assert "Cannot open bad.pdf" in said.err and "a.md  (1 pages" in said.out


def test_papers_in_folders_inside_a_folder_are_found_but_not_hidden_ones(make_pdf, tmp_path):
    for name in ("storage/AB12", "storage/.trash"):
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / "p.pdf").write_bytes(b"x")
    assert cli.find_papers([tmp_path]) == [tmp_path / "storage/AB12/p.pdf"]


def test_wrong_use_is_explained(tmp_path, capsys):
    assert cli.main([str(tmp_path / "none.pdf")]) == 2 and "There is no file" in capsys.readouterr().err
    assert cli.main([str(tmp_path)]) == 2 and "No PDF files" in capsys.readouterr().err


def test_the_first_run_announces_the_download(make_pdf, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "is_model_here", layout.is_model_here)
    assert cli.main([str(make_pdf(put("One.", 50, 100))), "--reader", "none", "-o", str(tmp_path / "o")]) == 0
    assert "137 MB" in capsys.readouterr().err


def test_a_name_that_acts_in_markdown_becomes_plain(tmp_path):
    assert cli.names_for([tmp_path / "a|b  <x> ![c].pdf"], "out") == ["a_b _x_ _[c]"]


def test_papers_with_the_same_name_get_names_of_their_own(tmp_path):
    assert cli.names_for([tmp_path / "x/p.pdf", tmp_path / "y/P.pdf", tmp_path / "z/p.pdf"], "out") == ["p", "P (2)", "p (3)"]
    assert cli.names_for([tmp_path / "00-start-here.pdf"], "out") == ["00-start-here (2)"]          # the list has this name


def test_the_summary_names_what_to_check():
    item = {"what": "Table 2", "kind": "table", "page": 4, "state": "doubtful", "why": "Row 1\nmore"}
    report = {"reader": "fake", "counts": {"table doubtful": 1, "table verified": 2}, "attention": [item]}
    assert cli.summary(report) == ["3 tables (1 doubtful, 2 verified)", "  check page 4: Table 2 doubtful, Row 1"]
    assert "lined up" in cli.summary({**report, "reader": "none"})[0]


def test_a_strange_name_stays_inside_the_output_folder(tmp_path):
    assert cli.names_for([tmp_path / "...pdf", tmp_path / "..pdf"], "out") == ["paper", "paper (2)"]


def test_an_unexpected_failure_stops_one_paper_only(make_pdf, tmp_path, capsys, monkeypatch):
    real = cli.convert
    monkeypatch.setattr(cli, "convert", lambda paper, *a, **k: 1 / 0 if paper.name == "a.pdf" else real(paper, *a, **k))
    papers = [str(make_pdf(put("Hello", 50, 100), name=n)) for n in ("a.pdf", "b.pdf")]
    assert cli.main([*papers, "--reader", "none", "-o", str(tmp_path / "out")]) == 1
    assert (tmp_path / "out/b.md").exists() and "ZeroDivisionError" in capsys.readouterr().err


def test_another_paper_with_the_same_name_does_not_replace_the_first(make_pdf, tmp_path):
    out = str(tmp_path / "out")
    for text in ("One.", "Two.", "Two."):
        assert cli.main([str(make_pdf(put(text, 50, 100))), "--reader", "none", "-o", out]) == 0
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["00-START-HERE.md", "files", "paper (2).md", "paper.md"]
    assert "One." in (tmp_path / "out/paper.md").read_text()


def test_a_file_of_the_users_own_is_left_alone(make_pdf, tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out/paper.md").write_text("mine")
    assert cli.names_for([make_pdf(put("One.", 50, 100))], tmp_path / "out") == ["paper (2)"]


def test_mistakes_are_named_before_anything_is_converted(make_pdf, tmp_path, capsys):
    paper = str(make_pdf(put("One.", 50, 100)))
    for arguments, message in ((["app", paper], "takes no files"), ([paper, "-o", paper], "needs a folder"),
                               ([paper, "--server", "http://127.0.0.1:9/v1", "--model", "m"], "Nothing answers")):
        assert cli.main(arguments) == 2 and message in capsys.readouterr().err


def test_the_list_of_models_names_the_next_step(monkeypatch, capsys):
    base = {"page": "https://get.example", "command": "x login", "recommended": "m1", "models": []}
    monkeypatch.setattr(readers, "offers", lambda: [
        {**base, "id": "a", "name": "A", "state": "ready", "models": [{"id": "m1", "name": "M"}, {"id": "", "name": "own"}]},
        {**base, "id": "b", "name": "B", "state": "signed out"}, {**base, "id": "c", "name": "C", "state": "not installed"}])
    assert cli.main(["models"]) == 0
    said = capsys.readouterr().out
    for part in ("--reader a --model m1  (recommended)", "Sign in with: x login", "Get it at https://get.example", "ollama pull"):
        assert part in said
