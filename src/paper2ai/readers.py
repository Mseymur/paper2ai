"""Choose the AI that reads tables, figures and formulas, and say what is missing before it can."""
import re
from concurrent.futures import ThreadPoolExecutor

from .apps import EFFORTS, Antigravity, Claude, Codex
from .companies import COMPANIES
from .reader import Cancelled, Reader, ReaderError
from .servers import Server, local

__all__ = ["APPS", "COMPANIES", "Cancelled", "Reader", "ReaderError", "Server", "choose", "installed", "offers"]

APPS = {"agy": Antigravity, "claude": Claude, "codex": Codex}      # "auto" takes the first one installed
READY, SIGNED_OUT, MISSING, NO_KEY = "ready", "signed out", "not installed", "no key"
EFFORT = re.compile(rf"[:-]({'|'.join(EFFORTS)})$")                         # at the end of a model's name
SAID_EFFORT = re.compile(r",? \(?(?:low|medium|high|very high|xhigh|x-high|max)(?: effort)?\)?(?=:|$)", re.I)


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
    if name not in {**APPS, **COMPANIES}:
        raise ReaderError(f"Unknown reader {name!r}", stop=True)
    return {**APPS, **COMPANIES}[name](model, cancel)


def beside(reader, model=""):
    """Another model of the same AI, by default its cheaper one; None where we know of none."""
    model = model or reader.cheaper
    if not model:
        return None
    return Server(reader.url, model, reader.cancel) if type(reader) is Server else type(reader)(model, reader.cancel)


def _parts(name, title):
    """A model for the page, with its effort apart, so that model and effort can be chosen one after the other."""
    effort = EFFORT.search(name)
    base, _, note = SAID_EFFORT.sub("", title, count=1).partition(": ") if effort else (title, "", "")
    return {"id": name, "name": title, "base": base, "effort": effort[1] if effort else "", "note": note}


def _models(listed):
    return [_parts(name, title) for name, title in listed]


def _company_offer(name):
    """A company asked with a key: ready when it lists its models for the key that is kept."""
    company, state, models, why = COMPANIES[name], NO_KEY, [], ""
    if company.key():
        try:
            models, state = _models(company.models()), READY
        except ReaderError as error:
            state, why = "not working", str(error)
    return {"id": name, "kind": "key", "name": company.company, "to": company.short, "state": state, "page": company.page,
            "why": why, "command": "", "variable": company.variable, "models": models, "recommended": company.recommended,
            "cheaper": company.cheaper}


def _offer(name):
    app = APPS[name]
    state = MISSING if not app.find() else READY if app.question(*app.status)[0] else SIGNED_OUT
    models = app.models() if state == READY else []
    return {"id": name, "kind": "app", "name": app.company, "to": app.company.split(" (")[0], "state": state, "page": app.page,
            "command": " ".join((app.program, *app.signing_in)),
            "models": _models(models), "recommended": app.recommended, "cheaper": app.cheaper}


def offers():
    """Every AI that could read papers on this computer, whether it is ready, and its models. Nothing is sent to an AI."""
    with ThreadPoolExecutor() as pool:
        apps, companies, here = pool.map(_offer, APPS), pool.map(_company_offer, COMPANIES), pool.submit(local)
        return [*apps, *companies, *({"id": s["url"], "kind": "here", "to": "", "name": f"{s['name']} (on this computer)",
                                      "state": READY, "page": "", "command": "",
                          "models": _models(zip(s["models"], s["models"])), "recommended": "", "blind": s["blind"]}
                         for s in here.result())]
