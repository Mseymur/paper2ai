"""The papers made so far: found in their folders, moved without loss, taken off the page without touching a file."""
import json
import os
import subprocess
import sys

import pytest
from conftest import not_on_windows

from paper2ai import library

FOLDER = library.folder               # the real one, which the other tests never see


def paper(folder, name="One", sha256="a", **about):
    """A converted paper as `convert.save` leaves it."""
    files = folder / "files" / name
    files.mkdir(parents=True)
    (files / "page-001-table-1.png").write_bytes(b"picture")
    (files / "report.json").write_text(json.dumps({
        "source": f"{name}.pdf", "sha256": sha256, "pages": 3, "reader": "none", "counts": {"table verified": 2}, "about": about,
        "attention": [{"page": 2, "what": "Table 1", "state": "doubtful", "why": "a digit differs\nmore"},
                      {"page": 3, "what": "formula", "state": "unchecked", "why": "nothing to compare"}]}))
    (folder / f"{name}.md").write_text(f"# {name}\n![t](<files/{library._address(name)}/page-001-table-1.png>)", "utf-8")
    return folder


def shown():
    return {group["name"]: [p["title"] for p in group["papers"]] for group in library.groups()}


def test_papers_are_read_from_their_folder(tmp_path):
    library.note(paper(tmp_path / "Thesis", title="A title", **{"below the title": "Ada"}))
    (group,) = library.groups()
    (one,) = group["papers"]
    assert (one["title"], one["by"], one["pages"], one["counts"]) == ("A title", "Ada", 3, {"table verified": 2})
    assert one["checks"] == ["page 2: Table 1 doubtful, a digit differs"]
    assert library.paper_of(one["id"]) == (tmp_path / "Thesis", "One") and library.folder_of(group["id"]) == tmp_path / "Thesis"


def test_choosing_a_folder_moves_the_papers_that_waited(tmp_path):
    paper(library.unsaved(), "One"), paper(library.unsaved(), "Two", "b")
    assert shown() == {"": ["Two", "One"]} or shown() == {"": ["One", "Two"]}
    assert library.settle(tmp_path / "new" / "Thesis") == 2
    assert set(shown()["Thesis"]) == {"One", "Two"} and "" not in shown()
    assert library.place() == tmp_path / "new" / "Thesis"
    assert (tmp_path / "new/Thesis/00-START-HERE.md").exists() and (tmp_path / "new/Thesis/files/One/page-001-table-1.png").exists()
    assert not list(library.unsaved().glob("*.md"))


def test_another_paper_of_the_same_name_is_never_overwritten(tmp_path):
    paper(tmp_path, "50% off#", "old")
    paper(library.unsaved(), "50% off#", "new")
    library.settle(tmp_path)
    assert "(<files/50%25 off%23/" in (tmp_path / "50% off#.md").read_text()
    assert "(<files/50%25 off%23 (2)/" in (tmp_path / "50% off# (2).md").read_text()


def test_the_same_paper_takes_the_place_of_its_older_version(tmp_path):
    paper(tmp_path), paper(library.unsaved())
    library.settle(tmp_path)
    assert shown() == {tmp_path.name: ["One"]}


def test_taking_a_paper_off_the_page_leaves_its_files(tmp_path):
    library.note(paper(tmp_path))
    library.hide(tmp_path, "One")
    assert shown() == {} and (tmp_path / "One.md").exists()
    library.tidy()
    assert (tmp_path / "One.md").exists()
    library.hide(tmp_path, "One", False)
    assert shown() == {tmp_path.name: ["One"]}


def test_a_paper_converted_again_comes_back(tmp_path):
    library.note(paper(tmp_path))
    library.hide(tmp_path, "One")
    library.note(tmp_path, ["One"])
    assert shown() == {tmp_path.name: ["One"]}


def test_an_unsaved_paper_is_thrown_away_only_at_the_next_start():
    paper(library.unsaved())
    library.hide(library.unsaved(), "One")
    assert (library.unsaved() / "One.md").exists()
    library.tidy()
    assert not (library.unsaved() / "One.md").exists() and not (library.unsaved() / "files/One").exists()


def test_a_folder_moved_by_hand_is_noticed_and_found_again(tmp_path):
    library.settle(paper(tmp_path / "Old"))
    library.hide(tmp_path / "Old", "Gone")
    (tmp_path / "Old").rename(tmp_path / "New")
    (group,) = library.groups()
    assert group["is_lost"] and group["papers"] == [] and library.place() is None
    library.found_again(tmp_path / "Old", tmp_path / "New")
    assert shown() == {"New": ["One"]} and library.place() == tmp_path / "New"
    library.forget(tmp_path / "New")
    assert library.groups() == [] and library.place() is None and (tmp_path / "New/One.md").exists()


@pytest.mark.parametrize("kept", ["", "{", "[]", '{"place": 1, "folders": [2], "hidden": [["a"], 3]}'])
def test_a_damaged_list_does_not_stop_the_program(kept, tmp_path):
    library.home().mkdir(parents=True)
    (library.home() / "library.json").write_text(kept)
    assert library.groups() == [] and library.place() is None
    library.note(paper(tmp_path))
    assert shown() == {tmp_path.name: ["One"]}


def test_a_damaged_report_hides_only_its_own_paper(tmp_path):
    paper(tmp_path, "One"), paper(tmp_path, "Two")
    (tmp_path / "files/One/report.json").write_text("{")
    library.note(tmp_path)
    assert shown() == {tmp_path.name: ["Two"]}


def test_folders_are_named_as_people_see_them(monkeypatch, tmp_path):
    monkeypatch.setattr(library.Path, "home", classmethod(lambda cls: tmp_path))
    assert library.label(tmp_path / "Documents" / "Thesis") == "Documents / Thesis"
    assert FOLDER() == tmp_path / "paper2ai"
    (tmp_path / "Documents").mkdir()
    assert FOLDER() == tmp_path / "Documents" / "paper2ai"


def test_papers_never_wait_in_a_hidden_folder_when_ours_can_be_made(tmp_path):
    paper(library.unsaved(), "One")
    library.settle_first()
    assert library.place() == library.suggested() and (library.suggested() / "One.md").exists()
    library.settle(tmp_path / "Mine")
    library.settle_first()                                         # what somebody chose stays
    assert library.place() == tmp_path / "Mine"


def test_where_our_folder_cannot_be_made_the_page_asks(tmp_path):
    library.folder().parent.write_text("a file, where the folder should be")
    library.settle_first()
    assert library.place() is None


def test_a_move_that_stops_halfway_loses_no_paper_from_the_page(tmp_path, monkeypatch):
    for name in ("One", "Two", "Three"):
        paper(library.unsaved(), name, name)
    move, calls = library.move, []

    def full(name, source, target):
        calls.append(name)
        if len(calls) == 3:
            raise OSError("disk full")
        return move(name, source, target)
    monkeypatch.setattr(library, "move", full)
    with pytest.raises(OSError):
        library.settle(tmp_path / "Thesis")
    assert sorted(title for titles in shown().values() for title in titles) == ["One", "Three", "Two"]


def test_one_folder_written_in_two_ways_is_listed_once(tmp_path):
    paper(tmp_path / "Thesis")
    library.note(tmp_path / "Thesis")
    library.note(tmp_path / "gone" / ".." / "Thesis")
    assert [group["name"] for group in library.groups()] == ["Thesis"]


def test_a_folder_without_papers_is_not_taken_for_the_one_that_moved(tmp_path):
    library.note(tmp_path / "Old", ["One"])
    (tmp_path / "Wrong").mkdir()
    assert not library.found_again(tmp_path / "Old", tmp_path / "Wrong")
    assert [(group["name"], group["is_lost"]) for group in library.groups()] == [("Old", True)]


@not_on_windows
def test_a_folder_inside_a_closed_one_counts_as_lost(tmp_path):
    paper(tmp_path / "closed" / "Thesis")
    library.settle(tmp_path / "closed" / "Thesis")
    (tmp_path / "closed").chmod(0)
    try:
        assert [group["is_lost"] for group in library.groups()] == [True] and library.place() is None
    finally:
        (tmp_path / "closed").chmod(0o700)


def test_two_programs_do_not_undo_what_the_other_wrote(tmp_path):
    write = "import sys; from paper2ai import library\nfor i in range(15): library.note(f'{sys.argv[1]}/{sys.argv[2]}{i}')"
    running = [subprocess.Popen([sys.executable, "-c", write, str(tmp_path), name]) for name in "abc"]
    assert [program.wait(30) for program in running] == [0, 0, 0]
    assert len(library.groups()) == 45


def test_a_lock_left_by_a_killed_program_does_not_block_for_long(tmp_path):
    library.home().mkdir(parents=True)
    left = library.home() / "library.lock"
    left.write_text("")
    os.utime(left, (1, 1))
    library.note(paper(tmp_path / "Thesis"))
    assert shown() == {"Thesis": ["One"]} and not left.exists()
