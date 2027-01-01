"""The computer's own windows, without opening one."""
import subprocess
from pathlib import Path

import pytest
from conftest import not_on_windows

from paper2ai import desktop


@pytest.fixture
def ran(monkeypatch):
    """What was run; the answer to it is set with `ran.answer`."""
    class Ran(list):
        answer = (0, b"", b"")

    calls = Ran()

    def run(command, **options):
        calls.append(command)
        return subprocess.CompletedProcess(command, *calls.answer)
    monkeypatch.setattr(desktop.subprocess, "run", run)
    return calls


@not_on_windows
@pytest.mark.parametrize(("platform", "answer", "expected"), [
    ("darwin", (0, "/a/Thesis ü/\n".encode(), b""), Path("/a/Thesis ü")), ("darwin", (1, b"", b"User canceled. (-128)"), None),
    ("linux", (0, b"/a/b\n", b""), Path("/a/b")), ("linux", (1, b"", b""), None)])
def test_a_folder_is_chosen_or_not(ran, monkeypatch, tmp_path, platform, answer, expected):
    monkeypatch.setattr(desktop.sys, "platform", platform)
    monkeypatch.setattr(desktop.shutil, "which", lambda name: name == "zenity")
    ran.answer = answer
    assert desktop.choose_folder(tmp_path) == expected
    assert ran[0][0] == ("osascript" if platform == "darwin" else "zenity")


@not_on_windows
def test_a_window_that_does_not_open_is_said(ran, monkeypatch):
    monkeypatch.setattr(desktop.sys, "platform", "darwin")
    ran.answer = (1, b"", b"not allowed")
    with pytest.raises(desktop.NoWindow):
        desktop.choose_folder()
    monkeypatch.setattr(desktop.sys, "platform", "linux")
    monkeypatch.setattr(desktop.shutil, "which", lambda name: None)
    with pytest.raises(desktop.NoWindow):
        desktop.choose_folder()


@not_on_windows
def test_a_file_is_shown_marked_in_its_folder(ran, monkeypatch, tmp_path):
    paper = tmp_path / "a.md"
    paper.touch()
    monkeypatch.setattr(desktop.sys, "platform", "darwin")
    assert desktop.show(paper) and desktop.show(tmp_path)
    assert ran == [["open", "-R", str(paper)], ["open", str(tmp_path)]]
    monkeypatch.setattr(desktop.sys, "platform", "linux")
    ran.answer = (3, b"", b"")
    assert not desktop.show(paper) and ran[-1] == ["xdg-open", str(tmp_path)]
