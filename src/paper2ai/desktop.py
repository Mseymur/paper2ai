"""The computer's own windows: choosing a folder, and showing a file in it. A page in the browser can do neither."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)       # else Windows shows a black one for each program we start
PROMPT = "Save your papers in"
CANCELLED = "-128"            # what a Mac says when somebody presses Cancel
WINDOWS_CHOOSE = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Add-Type -AssemblyName System.Windows.Forms; "
                  "$owner = New-Object System.Windows.Forms.Form -Property @{TopMost = $true}; "
                  "$window = New-Object System.Windows.Forms.FolderBrowserDialog -Property @{Description = $env:PAPER2AI_PROMPT; "
                  "SelectedPath = $env:PAPER2AI_START}; "
                  "if ($window.ShowDialog($owner) -eq 'OK') { $window.SelectedPath }")


class NoWindow(RuntimeError):
    """This computer has no window for it that we know; the page asks for the path instead."""


def _choosing(start):
    """The command that opens the window, and the settings it reads. Names are never put into a script."""
    settings = {**os.environ, "PAPER2AI_PROMPT": PROMPT, "PAPER2AI_START": str(start)}
    if sys.platform == "darwin":
        script = ("on run argv", "activate", "POSIX path of (choose folder with prompt (item 1 of argv) "
                  "default location (POSIX file (item 2 of argv)))", "end run")
        return ["osascript", *(part for line in script for part in ("-e", line)), PROMPT, str(start)], settings
    if os.name == "nt":
        return ["powershell", "-NoProfile", "-STA", "-Command", WINDOWS_CHOOSE], settings
    if shutil.which("zenity"):
        return ["zenity", "--file-selection", "--directory", f"--title={PROMPT}", f"--filename={start}/"], settings
    if shutil.which("kdialog"):
        return ["kdialog", "--title", PROMPT, "--getexistingdirectory", str(start)], settings
    raise NoWindow("No window for choosing a folder was found")


def choose_folder(start=None):
    """The folder somebody picks, or None when they cancel. Waits for them."""
    start = next(folder for folder in (start, Path.home() / "Documents", Path.home()) if folder and Path(folder).is_dir())
    command, settings = _choosing(start)
    try:
        done = subprocess.run(command, env=settings, capture_output=True, check=False, creationflags=NO_WINDOW)
    except OSError as error:
        raise NoWindow("The window for choosing a folder could not be opened") from error
    path = done.stdout.decode("utf-8", "replace").strip()
    if path:
        return Path(path)
    # zenity and kdialog end with 1 for Cancel, a Mac names it, Windows prints nothing
    if done.returncode in (0, 1) and (sys.platform != "darwin" or CANCELLED in done.stderr.decode("utf-8", "replace")):
        return None
    raise NoWindow("The window for choosing a folder could not be opened")


def show(path):
    """Open the folder of a file with the file marked, or a folder. True when the computer took the request."""
    path = Path(path)
    if sys.platform == "darwin":
        marked = path.is_file() or path.suffix == ".app"   # an app is a folder, and opening it would start it
        command = ["open", "-R", str(path)] if marked else ["open", str(path)]
    elif os.name == "nt":                                  # explorer ends with 1 even when it worked
        command = ["explorer", f"/select,{path}"] if path.is_file() else ["explorer", str(path)]
    else:
        command = ["xdg-open", str(path.parent if path.is_file() else path)]
    try:
        done = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return done.returncode == 0 or os.name == "nt"
    except OSError:
        return False
