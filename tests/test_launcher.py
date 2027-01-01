"""Starting the page without a terminal, on a pretend computer: no icon is made on this one."""
import json
import os
import plistlib
import stat
import subprocess
import sys
import threading

import pytest
from conftest import not_on_windows

from paper2ai import app, cli, desktop, launcher, library


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher.Path, "home", classmethod(lambda cls: cls(tmp_path)))
    monkeypatch.setattr(launcher, "APPLICATIONS", tmp_path / "of all")          # never the folder of this computer
    monkeypatch.setattr(cli, "show", lambda path: True)
    return tmp_path


@pytest.fixture
def opened(monkeypatch):
    seen = []
    monkeypatch.setattr(launcher.webbrowser, "open", lambda address: seen.append(address) or True)
    return seen


@not_on_windows
def test_the_icon_of_a_mac_starts_the_page_and_finds_the_ai_apps(home, monkeypatch, capsys):
    monkeypatch.setattr(launcher.sys, "platform", "darwin")
    monkeypatch.setenv("PATH", f"/tools of mine{os.pathsep}relative")
    assert cli.main(["icon"]) == 0 and "Double-click" in capsys.readouterr().out
    icon = home / "Applications/paper2ai.app/Contents"
    script = (icon / "MacOS/paper2ai").read_text("utf-8")
    assert "'/tools of mine:" in script and "relative" not in script and "/opt/homebrew/bin" in script
    assert f"{sys.executable} -m paper2ai app" in script.replace("'", "") and script.rstrip().endswith("&")
    assert (icon / "MacOS/paper2ai").stat().st_mode & stat.S_IXUSR and (icon / "Resources/icon.icns").stat().st_size > 1000
    assert plistlib.loads((icon / "Info.plist").read_bytes())["CFBundleExecutable"] == "paper2ai"
    assert subprocess.run(["/bin/sh", "-n", icon / "MacOS/paper2ai"], check=False).returncode == 0
    (home / "of all").mkdir()
    assert cli.main(["icon"]) == 0                                 # once more: now where all apps are, and only there
    assert (home / "of all/paper2ai.app").exists() and not (home / "Applications/paper2ai.app").exists()
    assert cli.main(["icon"]) == 0


@not_on_windows
def test_an_app_of_somebody_else_is_left_alone(home, monkeypatch, capsys):
    monkeypatch.setattr(launcher.sys, "platform", "darwin")
    (home / "Applications/paper2ai.app").mkdir(parents=True)
    assert cli.main(["icon"]) == 2 and "left alone" in capsys.readouterr().err


@not_on_windows
def test_the_icon_on_linux(home, monkeypatch):
    monkeypatch.setattr(launcher.sys, "platform", "linux")
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    [entry] = launcher.make_icon()
    assert entry == home / ".local/share/applications/paper2ai.desktop" and "Terminal=false" in entry.read_text("utf-8")
    assert (library.home() / "start.sh").stat().st_mode & stat.S_IXUSR


def test_a_second_start_shows_the_open_page_with_an_address_that_works_once(tmp_path, opened, capsys):
    server, jobs, address = app.make_server(tmp_path, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    launcher.remember(server.server_port, address.split("/")[3])
    assert stat.S_IMODE(launcher._note().stat().st_mode) == 0o600 or os.name == "nt"
    app.serve(server.server_port)                                  # would raise if it tried to start another one
    assert "open already" in capsys.readouterr().out and address.split("/")[3] not in opened[0] and server.first in opened[0]
    jobs.stop()
    server.shutdown()
    server.server_close()
    assert not launcher.reopen()                                   # a program that ended leaves nothing that could be opened


@pytest.mark.parametrize("words", ["", "[]", '{"port": "x", "key": 1}', '{"port": 1, "key": "k"}'])
def test_a_damaged_note_is_like_none(words, opened):
    library.home().mkdir(parents=True, exist_ok=True)
    launcher._note().write_text(words)
    assert not launcher.reopen() and not opened


def test_quit_ends_the_program_and_removes_its_note(opened, monkeypatch):
    done = threading.Event()
    monkeypatch.setattr(app.signal, "signal", lambda *_: None)     # only the main thread may do this
    monkeypatch.setenv(launcher.BY_ICON, "1")
    threading.Thread(target=lambda: (app.serve(0), done.set()), daemon=True).start()
    for _ in range(100):
        if launcher._note().exists() and opened:
            break
        done.wait(0.05)
    note = json.loads(launcher._note().read_text())
    link = launcher.http.client.HTTPConnection("127.0.0.1", note["port"], timeout=5)
    link.request("POST", f"/{note['key']}/api/quit", headers={"X-Paper2AI": "1"})
    assert link.getresponse().status == 200 and done.wait(10) and not launcher._note().exists()


def test_an_app_is_shown_in_its_folder_and_not_started(tmp_path, monkeypatch):
    ran = []
    monkeypatch.setattr(launcher.sys, "platform", "darwin")
    monkeypatch.setattr(desktop.subprocess, "run", lambda command, **_: ran.append(command) or subprocess.CompletedProcess(command, 0))
    (tmp_path / "paper2ai.app").mkdir()
    assert desktop.show(tmp_path / "paper2ai.app") and desktop.show(tmp_path)
    assert ran == [["open", "-R", str(tmp_path / "paper2ai.app")], ["open", str(tmp_path)]]


@not_on_windows
def test_the_icon_lies_beside_the_papers_and_on_the_desktop_when_asked_for(home, monkeypatch, capsys):
    monkeypatch.setattr(launcher.sys, "platform", "darwin")
    (home / "Desktop").mkdir()
    link, ours = home / "Desktop/paper2ai", library.folder() / "paper2ai"
    assert cli.main(["icon"]) == 0 and not link.is_symlink()       # an update does not bring back what somebody removed
    assert (ours / "Contents/MacOS/paper2ai").is_file()
    assert cli.main(["icon", "desktop"]) == 0 and "  Desktop\n" in capsys.readouterr().out
    assert (link / "Contents/MacOS/paper2ai").is_file()
    (home / "of all").mkdir()
    assert cli.main(["icon", "desktop"]) == 0                      # the app moved: the icons follow
    assert link.readlink() == ours.readlink() == home / "of all/paper2ai.app"


@not_on_windows
def test_a_folder_of_that_name_on_the_desktop_is_left_alone(home, monkeypatch, capsys):
    monkeypatch.setattr(launcher.sys, "platform", "darwin")
    (home / "Desktop/paper2ai").mkdir(parents=True)
    (home / "Desktop/paper2ai/mine.md").write_text("mine")
    assert cli.main(["icon", "desktop"]) == 0 and "  Desktop\n" not in capsys.readouterr().out
    assert (home / "Desktop/paper2ai/mine.md").read_text() == "mine"
