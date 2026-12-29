"""What every AI that reads pictures has in common: an answer in a fixed JSON shape, kept on disk, so converting the same
paper again costs nothing. The AIs themselves are in `apps` and `servers`; `readers` chooses one."""
import hashlib
import io
import json
import os
import re
import tempfile
import threading
import time

from . import log
from .layout import cache_dir

MAX_REPLY = 4_000_000
LAST_WORDS = 2000        # characters of an app's output in which its error is looked for
CACHE_VERSION = "1"
USED = "_used"           # beside an answer: {"model", "input", "output", "seconds"}, as far as the AI tells
REFUSAL = re.compile(r"\W*(?:(?:i['’]m |i am )?sorry|(?:i['’]m |i am )?unable to|i can(?:no|['’]| no)t)\b.{0,120}"
                     r"\b(?:transcri|read|process|assist|help|comply|provide|complet|extract|cop(?:y|ied)|convert|reproduc|generat|"
                     r"return|output|view|see|access|fulfil|picture|image|page|document|filter|polic(?:y|ies)|safety|copyright)",
                     re.I | re.S)
HIT_LIMIT = re.compile(r"\bhit your (?:[\w-]+ ){0,2}limit\b")           # "You've hit your 5-hour limit", "... weekly limit"
REFUSAL_LENGTH = 400     # characters: a longer text that begins like this is a page, not an excuse


class ReaderError(RuntimeError):
    """`stop`: no request will work now (signed out, out of quota, not installed). `again`: the same request may work
    a second time."""

    def __init__(self, message, stop=False, again=True):
        super().__init__(message)
        self.stop = stop
        self.again = again and not stop


class Cancelled(RuntimeError):
    pass


class Reader:
    """Asks one AI. `ask` is safe to call from many threads."""

    name = ""
    cheaper = ""                 # the model of the same AI that can read first; measured by us
    at_once = 12             # requests at the same time

    def __init__(self, model="", cancel=None):
        self.model = model
        self.cancel = cancel or threading.Event()
        self.start_count()
        self._lock = threading.Lock()
        self._blocked = None

    @property
    def blocked(self):
        """The error that keeps every request from working, such as a used-up allowance."""
        return self._blocked

    @property
    def place(self):
        """What a kept answer belongs to."""
        return self.name

    def start_count(self):
        """At the start of each paper, so that its report tells of this paper alone."""
        self.calls, self.used = 0, {}                 # {model as the AI names it: {"answers", "input", "output"}}

    def ask(self, prompt, picture, schema):
        """The reply as a dict matching `schema`."""
        data = io.BytesIO()
        picture.save(data, "PNG")
        shape = json.dumps(schema, sort_keys=True)
        key = hashlib.sha256("\0".join((CACHE_VERSION, self.place, self._kept_as(), prompt, shape)).encode() + data.getvalue())
        kept = cache_dir() / "replies" / f"{key.hexdigest()}.json"
        if reply := _kept_reply(kept, schema):
            log.note("AI answered before, kept answer used", model=self.model, question=prompt, answer=reply)
            return self._counted(self._without_refusal(reply))
        if self.cancel.is_set():
            raise Cancelled("Cancelled")
        if self._blocked:
            raise self._blocked
        try:
            reply = self._try(prompt, data.getvalue(), schema)
        except ReaderError as error:
            if error.stop:
                self._blocked = error
            if not error.again:
                raise
            reply = self._try(prompt, data.getvalue(), schema)      # a passing fault: once more
        kept.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=kept.parent, delete=False, encoding="utf-8") as part:
            json.dump(reply, part, ensure_ascii=False)
        os.replace(part.name, kept)
        return self._counted(reply)

    def _kept_as(self):
        """The model's name in the key of a kept answer."""
        return self.model

    def _counted(self, reply):
        """The answer alone; what it took is added up."""
        used = reply.get(USED, {})
        with self._lock:
            sums = self.used.get(used.get("model", ""), {"answers": 0, "input": 0, "output": 0, "seconds": 0})
            more = {"answers": 1, **{k: used.get(k) or 0 for k in ("input", "output", "seconds")}}
            self.used = {**self.used, used.get("model", ""): {k: n + more[k] for k, n in sums.items()}}
        return {k: v for k, v in reply.items() if k != USED}

    def _try(self, prompt, picture, schema):
        with self._lock:
            self.calls += 1
        start = time.monotonic()
        try:
            reply = self._without_refusal(parsed(self._send(prompt, picture, schema), schema))
        except ReaderError as error:
            log.note("AI gave no usable answer", model=self.model, question=prompt, error=str(error))
            raise
        reply = {**reply, USED: {**reply.get(USED, {}), "seconds": round(time.monotonic() - start, 1)}}
        log.note("AI answered", model=self.model, question=prompt, answer=reply)
        return reply

    def _without_refusal(self, reply):
        """An excuse in place of the text must never end up in a paper."""
        texts = [reply.get(name, "") for name in ("html", "markdown", "summary")]
        if any(len(text) < REFUSAL_LENGTH and REFUSAL.match(text) for text in texts):
            raise ReaderError(f"{self.name} declined to read this picture", again=False)
        return reply

    def _send(self, prompt, picture, schema):
        raise NotImplementedError


def _kept_reply(path, schema):
    try:
        return parsed(path.read_text("utf-8"), schema)
    except (OSError, ValueError, ReaderError):
        return None                                     # none yet, or not usable: ask


def _fits(value, schema):
    """True when a value has the shape asked for; small models sometimes ignore it."""
    kind = schema["type"]
    if kind == "object":
        return isinstance(value, dict) and all(k in value and _fits(value[k], s) for k, s in schema["properties"].items())
    if kind == "array":
        return isinstance(value, list) and all(_fits(v, schema["items"]) for v in value)
    return isinstance(value, int if kind == "integer" else str) and value in schema.get("enum", [value])


def parsed(text, schema):
    """The reply as a dict of the shape asked for."""
    if isinstance(text, str):
        text = re.sub(r"^\s*```(?:json)?|```\s*$", "", text)
        try:
            text = json.loads(text)
        except json.JSONDecodeError as error:
            raise ReaderError("The AI's reply was not valid JSON") from error
    if not _fits(text, schema):
        raise ReaderError("The AI's reply did not have the shape asked for")
    if "markdown" not in text and not any(value for name, value in text.items() if name != USED):       # a page can be blank
        raise ReaderError("The AI's reply was empty")
    return text


def explain(name, output, sign_in=""):
    """Turn an app's error output into one clear sentence. `sign_in` is the command that helps when nobody is signed in."""
    text = output[-LAST_WORDS:].lower()                 # what comes before may be the paper's own words

    def says(*words):
        return any(word in text for word in words)

    if says("not logged", "please log in", "/login", "sign in", "authentication failed", "authentication_error",
            "authentication required", "unauthorized", "invalid api key"):
        return ReaderError(f"You are not signed in to {name}. " + (f"Run `{sign_in}`" if sign_in else "Sign in there")
                           + ", then try again", stop=True)
    if says("quota", "rate limit", "usage limit", "too many requests", "exceeded your") or HIT_LIMIT.search(text):
        return ReaderError(f"The usage limit of your {name} account is reached. Try later or choose another reader", stop=True)
    if says("unknown option", "unknown flag", "unexpected argument"):
        return ReaderError(f"Your {name} app is too old for this request. Update it", stop=True)
    if says("model is not supported", "invalid model", "model_not_found", "not have access to"):
        return ReaderError(f"Your {name} account cannot use this model. Choose another; `paper2ai models` lists them", stop=True)
    if says("safety filter", "content filter", "copyrighted works", "refus", "can't assist", "cannot assist"):
        return ReaderError(f"{name} declined to read this picture", again=False)
    return ReaderError(f"{name} could not answer this request")
