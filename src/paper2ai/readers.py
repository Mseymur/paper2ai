"""Choose the AI that reads tables, figures and formulas, and say what is missing before it can."""
from concurrent.futures import ThreadPoolExecutor

from .apps import Antigravity, Claude, Codex
from .reader import Cancelled, Reader, ReaderError
from .servers import Server, local

__all__ = ["APPS", "Cancelled", "Reader", "ReaderError", "Server", "choose", "installed", "offers"]

APPS = {"agy": Antigravity, "claude": Claude, "codex": Codex}      # "auto" takes the first one installed
READY, SIGNED_OUT, MISSING = "ready", "signed out", "not installed"


def installed():
    return [name for name, app in APPS.items() if app.find()]


def choose(name, model="", url="", cancel=None):
    """The reader for a name from the command line; None means no AI at all."""
    if url and name == "none":
        raise ReaderError("--reader none sends nothing, so it cannot be used together with --server", stop=True)
    if url:
        return Server(url, model, cancel)
    if name == "none":
        return None
    if name == "auto":
        name = next(iter(installed()), None)
        if name is None:
            raise ReaderError("No AI app found. `paper2ai models` shows what you can use and how to get it; --reader none "
                              "works without an AI", stop=True)
    if name not in APPS:
        raise ReaderError(f"Unknown reader {name!r}", stop=True)
    return APPS[name](model, cancel)


def _offer(name):
    app = APPS[name]
    state = MISSING if not app.find() else READY if app.question(*app.status)[0] else SIGNED_OUT
    models = app.models() if state == READY else []
    return {"id": name, "name": app.company, "state": state, "page": app.page,
            "command": " ".join((app.program, *app.signing_in)),
            "models": [{"id": m, "name": title} for m, title in models], "recommended": app.recommended}


def offers():
    """Every AI that could read papers on this computer, whether it is ready, and its models. Nothing is sent to an AI."""
    with ThreadPoolExecutor() as pool:
        apps, here = pool.map(_offer, APPS), pool.submit(local)
        return [*apps, *({"id": s["url"], "name": f"{s['name']} (on this computer)", "state": READY, "page": "", "command": "",
                          "models": [{"id": m, "name": m} for m in s["models"]], "recommended": "", "blind": s["blind"]}
                         for s in here.result())]
