"""For people who do not use a terminal: an icon to double-click, and a second double-click that brings the open page back.

The icon is made on this computer by the program itself. So no system warns about a file from the internet, and nothing has to be
signed. An app that is started by a double-click does not know where a terminal finds programs, so the icon keeps that."""
import http.client
import json
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
import webbrowser
from importlib.resources import files
from pathlib import Path

from PIL import Image

from . import __version__, library

BY_ICON = "PAPER2AI_BY_ICON"         # set by the icon: there is no terminal to read a message in
USUAL = ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin")
APPLICATIONS = Path("/Applications")           # of a Mac; who may not write there gets the icon in the one of their home
OURS = ("PAPER2AI_HOME", "PAPER2AI_CACHE")
WAIT = 3                             # seconds for an answer of the page that may be open
# In the start menu, in our folder, and on the desktop when asked for. Windows knows where its own two are
SHORTCUT = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; $ErrorActionPreference = 'Stop'; "
            "$shell = New-Object -ComObject WScript.Shell; "
            "$places = @([Environment]::GetFolderPath('Programs'), $env:PAPER2AI_OURS); "
            "if ($env:PAPER2AI_DESKTOP) { $places += [Environment]::GetFolderPath('Desktop') }; "
            "foreach ($folder in $places) { $place = Join-Path $folder 'paper2ai.lnk'; "
            "$link = $shell.CreateShortcut($place); $link.TargetPath = $env:PAPER2AI_PROGRAM; "
            "$link.Arguments = '-m paper2ai app'; "
            "$link.WorkingDirectory = $env:PAPER2AI_FOLDER; $link.IconLocation = $env:PAPER2AI_PICTURE; $link.Save(); $place }")


# ---- The page that is open ----

def _note():
    return library.home() / "running.json"


def remember(port, key):
    """Where the page is, for the next double-click. The key opens the page, so only you may read the file."""
    _note().parent.mkdir(parents=True, exist_ok=True)
    _note().unlink(missing_ok=True)
    with open(os.open(_note(), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as note:
        json.dump({"port": port, "key": key}, note)


def forget():
    _note().unlink(missing_ok=True)


def reopen():
    """Show the page of a program that runs already. False when there is none."""
    try:
        note = json.loads(_note().read_text("utf-8"))
        link = http.client.HTTPConnection("127.0.0.1", int(note["port"]), timeout=WAIT)
        link.request("POST", f"/{note['key']}/api/door", headers={"X-Paper2AI": "1"})
        reply = link.getresponse()
        first = json.loads(reply.read())["first"] if reply.status == http.client.OK else ""
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        return False
    return bool(first) and webbrowser.open(f"http://127.0.0.1:{note['port']}/{first}/")


# ---- The icon ----

def _script():
    """What a double-click runs on a Mac or on Linux. It ends at once, so that the next double-click is heard."""
    python, log = shlex.quote(sys.executable), shlex.quote(str(library.home() / "app.log"))
    known = [p for p in os.get_exec_path() if os.path.isabs(p)]
    path = os.pathsep.join(dict.fromkeys([*known, str(Path.home() / ".local/bin"), *USUAL]))
    kept = "".join(f"export {name}={shlex.quote(os.environ[name])}\n" for name in OURS if name in os.environ)
    gone = "paper2ai is not where it was. Please install it again."
    say = f"osascript -e 'display alert \"{gone}\"'"
    if sys.platform != "darwin":
        say = f"notify-send paper2ai '{gone}'"
    return (f"#!/bin/sh\n# Made by paper2ai {__version__}. Starts its page in your browser.\n"
            f"cd /\nexport PATH={shlex.quote(path)}\n{kept}"
            f"export {BY_ICON}=1\n[ -x {python} ] || {{ {say}; exit 1; }}\n{python} -m paper2ai app > {log} 2>&1 &\n")


def _write_program(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    path.chmod(0o755)


def _picture():
    return Image.open(files(__package__).joinpath("web", "icon.png").open("rb"))


def _on_a_mac():
    at_home = Path.home() / "Applications" / "paper2ai.app"
    app = APPLICATIONS / "paper2ai.app" if os.access(APPLICATIONS, os.W_OK) else at_home
    for old in filter(Path.exists, {app, at_home}):         # only ever our own: made anew, and never two of them
        if not (old / "Contents/MacOS/paper2ai").is_file():
            raise OSError(f"{old} is something else, so it was left alone")
        shutil.rmtree(old)
    _write_program(app / "Contents/MacOS/paper2ai", _script())
    (app / "Contents/Resources").mkdir()
    _picture().save(app / "Contents/Resources/icon.icns")
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps({
        "CFBundleName": "paper2ai", "CFBundleIdentifier": "io.github.mseymur.paper2ai", "CFBundleExecutable": "paper2ai",
        "CFBundleIconFile": "icon", "CFBundlePackageType": "APPL", "CFBundleShortVersionString": __version__,
        "LSUIElement": True, "LSRequiresNativeExecution": True}))        # no place in the Dock: it only opens the browser
    return app


def _on_linux():
    start, picture = library.home() / "start.sh", library.home() / "icon.png"
    _write_program(start, _script())
    _picture().save(picture)
    entry = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications/paper2ai.desktop"
    quoted = str(start).replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`").replace("%", "%%")
    _write_program(entry, f'[Desktop Entry]\nType=Application\nName=paper2ai\nComment=Papers your AI can read\nExec="{quoted}"\n'
                          f"Icon={picture}\nTerminal=false\nCategories=Office;Education;\n")
    return entry


def _on_windows(on_desktop):
    picture, python = library.home() / "icon.ico", Path(sys.executable).with_name("pythonw.exe")
    picture.parent.mkdir(parents=True, exist_ok=True)
    library.folder().mkdir(parents=True, exist_ok=True)
    _picture().save(picture)
    done = subprocess.run(["powershell", "-NoProfile", "-Command", SHORTCUT], capture_output=True, check=False, env={
        **os.environ, "PAPER2AI_PROGRAM": str(python), "PAPER2AI_FOLDER": str(Path.home()), "PAPER2AI_PICTURE": str(picture),
        "PAPER2AI_OURS": str(library.folder()), "PAPER2AI_DESKTOP": "1" * on_desktop})
    if done.returncode or not done.stdout.strip():
        raise OSError("The icon could not be made")
    return [Path(line) for line in done.stdout.decode("utf-8", "replace").splitlines() if line.strip()]


def make_icon(on_desktop=False):
    """Put an icon among the programs of this computer that starts the page, one in our folder beside the papers, and one on
    the desktop if wanted. Returns where they are. On Linux only the first: a desktop there does not trust such files."""
    library.home().mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        return _on_windows(on_desktop)
    if sys.platform != "darwin":
        return [_on_linux()]
    app, places = _on_a_mac(), [library.folder(), *[Path.home() / "Desktop"] * on_desktop]
    return [app, *(folder / "paper2ai" for folder in places if _lead_to(app, folder / "paper2ai"))]


def _lead_to(app, link):
    """An icon that leads to the app. False when that was not possible; the app works anyway."""
    try:
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() and link.readlink().name == app.name:         # an older one of ours
            link.unlink()
        link.symlink_to(app)
    except OSError:                                         # something else has that name, or the Mac does not allow it
        return False
    return True


def alert(message):
    """Say what went wrong to somebody who started the page with the icon and has no terminal."""
    if BY_ICON in os.environ and sys.platform == "darwin":
        script = ("on run argv", 'display alert "paper2ai" message (item 1 of argv)', "end run")
        lines = [part for line in script for part in ("-e", line)]
        subprocess.run(["osascript", *lines, message], capture_output=True, check=False)
