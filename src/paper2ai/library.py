"""The papers made so far, wherever they were saved. Only the folders are remembered, in one small file that outlives the program;
the papers are read from the folders themselves. So those converted in the terminal or by an AI agent are listed too, and nothing
is claimed that is not there. Papers without a folder yet wait in one of ours, and survive a closed program."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from . import index, overview
from .convert import files_of

LINK_SIGNS = re.compile(r"[<>%#?\\\n\r]")          # these would end a link; `convert.save` writes them the same way
LOCK_WAIT, LOCK_STALE = 5, 10       # seconds: to wait for another program, and until its lock counts as left behind
lock = threading.RLock()


def home():
    return Path(os.environ.get("PAPER2AI_HOME") or Path.home() / ".paper2ai")


def unsaved():
    """Where finished papers wait until a folder is chosen."""
    return home() / "unsaved"


def folder():
    """The one folder people look into: the icon lies there, and their papers."""
    documents = Path.home() / "Documents"
    return (documents if documents.is_dir() else Path.home()) / "paper2ai"


def suggested():
    return folder() / "My papers"


def label(path):
    """/Users/me/Documents/Thesis reads better as Documents / Thesis."""
    path = Path(path)
    parts = path.relative_to(Path.home()).parts if path.is_relative_to(Path.home()) else path.parts[1:]
    return " / ".join(parts) or str(path)


def name_id(*parts):
    """A short name for a folder or a paper in an address of the page, which so never holds a path."""
    return hashlib.sha256("\0".join(map(str, parts)).encode("utf-8", "surrogatepass")).hexdigest()[:16]


# ---- What is remembered ----

def _read():
    """{"place": where new papers go, "folders": all used, "hidden": [folder, name] of papers taken off the page}"""
    try:
        kept = json.loads((home() / "library.json").read_text("utf-8"))
        folders = [f for f in kept["folders"] if isinstance(f, str)]
        hidden = [h for h in kept["hidden"] if isinstance(h, list) and list(map(type, h)) == [str, str]]
        place = kept["place"] if isinstance(kept["place"], str) else ""
        return {"place": place, "folders": folders, "hidden": hidden, "search": kept.get("search") is not False}
    except (OSError, ValueError, KeyError, TypeError):      # none yet, or damaged: the papers are safe in their folders
        return {"place": "", "folders": [], "hidden": [], "search": True}


@contextmanager
def _alone():
    """Nobody else changes the list meanwhile: not the page while the terminal writes, nor the other way round."""
    home().mkdir(parents=True, exist_ok=True)
    held, end = home() / "library.lock", time.monotonic() + LOCK_WAIT
    with lock:
        while True:
            try:
                os.close(os.open(held, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except (FileExistsError, PermissionError):           # the second is how Windows says that it is just being deleted
                if not _is_left_behind(held) and time.monotonic() > end:
                    raise
                time.sleep(0.01)
        try:
            yield
        finally:
            held.unlink(missing_ok=True)


def _is_left_behind(held):
    """Remove the lock of a program that was killed while it wrote, which takes others far less than a second."""
    try:
        if time.time() - held.stat().st_mtime < LOCK_STALE:
            return False
        held.unlink()
    except OSError:                                              # gone by itself, or not ours to remove
        return False
    return True


def _change(new):
    """`new` takes what is remembered and gives what replaces it."""
    with _alone():
        changed = new(_read())
        with tempfile.NamedTemporaryFile("w", dir=home(), delete=False, encoding="utf-8") as part:
            json.dump(changed, part, ensure_ascii=False, indent=1)
        os.replace(part.name, home() / "library.json")


def note(folder, names=()):
    """Papers were converted into `folder`: list it, also those of them that had been taken off the page before."""
    folder = os.path.abspath(folder)
    again = [[folder, name] for name in names]
    _change(lambda kept: {**kept, "folders": list(dict.fromkeys([*kept["folders"], folder])),
                          "hidden": [h for h in kept["hidden"] if h not in again]})


def place():
    """The folder for new papers, or None while none was chosen or the chosen one is gone."""
    kept = _read()["place"]
    return Path(kept) if kept and os.path.isdir(kept) else None      # unlike Path.is_dir, no error inside a closed folder


def hide(folder, name, is_hidden=True):
    """Take a paper off the page, or put it back. Its files stay."""
    entry = [str(folder), name]
    _change(lambda kept: {**kept, "hidden": [*(h for h in kept["hidden"] if h != entry), *[entry] * is_hidden]})


def forget(folder):
    """Take a folder off the page. Its files stay."""
    _change(lambda kept: {**kept, "place": "" if kept["place"] == str(folder) else kept["place"],
                          "folders": [f for f in kept["folders"] if f != str(folder)],
                          "hidden": [h for h in kept["hidden"] if h[0] != str(folder)]})


def found_again(old, new):
    """A folder was moved or renamed by hand: go on with its new place. False when no papers of ours are there."""
    old, new = str(old), os.path.abspath(new)
    if not _in(new):
        return False

    def moved(folder):
        return new if folder == old else folder
    _change(lambda kept: {**kept, "place": moved(kept["place"]), "folders": list(dict.fromkeys(map(moved, kept["folders"]))),
                          "hidden": [[moved(folder), name] for folder, name in kept["hidden"]]})
    return True


# ---- The papers ----

@lru_cache(maxsize=5000)
def _facts(report, _changed):
    """What the page shows of a paper, from its report. `_changed` makes a new version of the file count."""
    kept = json.loads(Path(report).read_text("utf-8"))
    about = kept.get("about") or {}
    checks = [f"page {c['page']}: {c['what']} {c['state']}, {c['why'].splitlines()[0]}" for c in kept["attention"]
              if c["state"] != "unchecked" and c["why"]]
    return {"title": str(about.get("title") or Path(kept["source"]).stem), "by": str(about.get("below the title") or ""),
            "sha": str(kept["sha256"])[:16], "pages": int(kept["pages"]), "reader": str(kept["reader"]),
            "counts": {str(name): int(n) for name, n in kept["counts"].items()}, "checks": list(dict.fromkeys(checks))}


def _in(folder):
    """[(name, facts, when it was made)] of the papers converted into `folder`, the newest first."""
    found = []
    if not os.path.isdir(folder):                        # older Pythons raise in glob for a folder that may not be opened
        return []
    for report in Path(folder).glob("files/*/report.json"):
        name = report.parent.name
        try:
            made = report.stat().st_mtime_ns
            if (Path(folder) / f"{name}.md").is_file():
                found.append((name, _facts(str(report), made), made))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):      # not ours, or damaged
            continue
    return sorted(found, key=lambda paper: -paper[2])


def groups():
    """All papers by folder, for the page: those without a folder first, then the folder for new ones, then the others."""
    kept = _read()
    hidden = {tuple(entry) for entry in kept["hidden"]}
    order = sorted(dict.fromkeys(kept["folders"]), key=lambda folder: folder != kept["place"])
    result = []
    for folder in [str(unsaved()), *order]:
        is_ours, is_lost = folder == str(unsaved()), not os.path.isdir(folder)
        papers = [{"id": name_id(folder, name), "name": name, **facts} for name, facts, _ in _in(folder)
                  if (folder, name) not in hidden]
        if papers or (is_lost and not is_ours):
            result.append({"id": name_id(folder), "name": "" if is_ours else Path(folder).name,
                           "label": "" if is_ours else label(folder), "is_saved": not is_ours, "is_lost": is_lost,
                           "papers": papers})
    return result


def folder_of(identity):
    """The remembered folder with this id, or None."""
    return next((Path(f) for f in _read()["folders"] if name_id(f) == identity), None)


def paper_of(identity):
    """(folder, name) of the paper with this id, also of one taken off the page, or None."""
    for folder in [str(unsaved()), *_read()["folders"]]:
        for name, _, _ in _in(folder):
            if name_id(folder, name) == identity:
                return Path(folder), name
    return None


# ---- Saving ----

def _free_name(name, folder, sha256):
    """The name of a paper's files in `folder`: its own, unless another paper has it already."""
    from .cli import is_free
    stem, n = name, 2
    while not is_free(name, folder, sha256):
        name, n = f"{stem} ({n})", n + 1
    return name


def _address(name):
    return LINK_SIGNS.sub(lambda sign: quote(sign[0]), name)


def move(name, source, target):
    """Move one paper with its pictures. The old files go only after the new ones are complete."""
    files = files_of(name, source)
    new = _free_name(name, target, json.loads((files / "report.json").read_text("utf-8"))["sha256"])
    text = (Path(source) / f"{name}.md").read_text("utf-8")
    shutil.copytree(files, files_of(new, target), dirs_exist_ok=True)
    (Path(target) / f"{new}.md").write_text(text.replace(f"](<files/{_address(name)}/", f"](<files/{_address(new)}/"), "utf-8")
    (Path(source) / f"{name}.md").unlink()
    shutil.rmtree(files)
    return new


def settle(folder):
    """New papers go to `folder` from now on, and those that waited go there now. Returns how many."""
    folder = Path(os.path.abspath(folder))
    folder.mkdir(parents=True, exist_ok=True)
    with lock:
        note(folder)                       # first, so that a move that stops halfway leaves every paper on the page
        hidden = {tuple(entry) for entry in _read()["hidden"]}
        waiting = [name for name, _, _ in _in(unsaved()) if (str(unsaved()), name) not in hidden]
        moved = [move(name, unsaved(), folder) for name in waiting]
        note(folder, moved)
        _change(lambda kept: {**kept, "place": str(folder)})
        list_all(folder)
    return len(moved)


def settle_first():
    """Nobody has to choose a folder before the first paper, and none waits where nobody finds it. The page shows the folder and
    can change it. Where it cannot be made, the page asks."""
    if not _read()["place"]:
        try:
            settle(suggested())
        except OSError:
            return


# ---- Search ----

def has_search():
    return _read()["search"]


def list_all(folder):
    """Bring the first file of a folder up to date, and its index if it has one or holds many papers."""
    if index.is_on(folder) or has_search() and index.is_wanted(folder):
        index.sync(folder)
    return overview.write(folder)


def set_search(is_on):
    """On: folders with many papers get a search, now and later. Off: none has one. One that is gone or closed is left out."""
    _change(lambda kept: {**kept, "search": is_on})
    for folder in _read()["folders"]:
        try:
            if os.path.isdir(folder) and _in(folder):
                if is_on:
                    index.allow(folder)
                else:
                    index.turn_off(folder)
                list_all(folder)
        except (OSError, sqlite3.Error):
            continue


def tidy():
    """Throw away what was taken off the page before it had a folder. Not at once, so that it can be put back."""
    with lock:
        for folder, name in _read()["hidden"]:
            if folder == str(unsaved()) and name == Path(name).name:
                (unsaved() / f"{name}.md").unlink(missing_ok=True)
                shutil.rmtree(files_of(name, unsaved()), ignore_errors=True)
        _change(lambda kept: {**kept, "hidden": [h for h in kept["hidden"] if h[0] != str(unsaved())]})
