"""A detailed history of one conversion, for finding out at which step something went wrong. Off unless asked for.

`note` may be called from anywhere and does nothing while no log is kept. The AI's answers are kept on disk, so a paper that
came out wrong can be converted again with the log on: the same answers come back, and the log shows what was made of them.
"""
import contextlib
import json
import sys
import threading
import time
from contextvars import ContextVar
from pathlib import Path

from . import text

_log = ContextVar("log", default=None)
_about = ContextVar("about", default=None)     # what the present step works on, such as {"page": 3, "item": "table 1"}
LONG = 60                # characters: longer facts get a block of their own in the readable log


class Log:
    def __init__(self, events=()):
        self.events, self._lock, self._start = list(events), threading.Lock(), time.monotonic()

    def add(self, step, code, facts):
        event = {"seconds": round(time.monotonic() - self._start, 2), "step": step, "code": code, **(_about.get() or {}), **facts}
        with self._lock:
            self.events.append(event)

    def lines(self):
        """For programs: one JSON object per line, in the order things happened."""
        return "".join(json.dumps(event, ensure_ascii=False, default=str) + "\n" for event in self.events)

    def readable(self):
        """For people: the same history, sorted by the thing worked on, so one table can be followed from start to end."""
        out = ["# What happened, step by step", "Times are seconds since the start; `file:line` is the code that ran."]
        groups = {}
        for event in self.events:
            groups.setdefault((event.get("page", 0), event.get("item", "")), []).append(event)
        for (page, item), events in sorted(groups.items(), key=lambda g: g[0][0]):
            out.append("## " + (f"Page {page}" if page else "The whole paper") + (f", {item}" if item else ""))
            out += [_told(event) for event in events]
        return "\n\n".join(out) + "\n"

    def save(self, folder):
        """`log.md` to read and `log.jsonl` for programs, beside the converted paper."""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "log.md").write_text(self.readable(), "utf-8")
        (folder / "log.jsonl").write_text(self.lines(), "utf-8")


def _told(event):
    answer = event.get("answer")
    if isinstance(answer, dict):                        # its parts one by one, so that a table can be read as a table
        event = {**{k: v for k, v in event.items() if k != "answer"}, **{f"answer, {k}": v for k, v in answer.items()}}
    facts = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str) for k, v in event.items()
             if k not in ("seconds", "step", "code", "page", "item")}
    short = "; ".join(f"{k}: {v}" for k, v in facts.items() if len(v) <= LONG and "\n" not in v)
    blocks = [f"{k}:\n\n{text.fenced(v)}" for k, v in facts.items() if len(v) > LONG or "\n" in v]
    head = f"**{event['seconds']} s, {event['step']}** (`{event['code']}`)"
    return "\n\n".join([f"{head} {short}".rstrip(), *blocks])


@contextlib.contextmanager
def kept(log):
    """Everything inside this block is written to `log`; None keeps nothing."""
    before = _log.set(log)
    try:
        yield
    finally:
        _log.reset(before)


@contextlib.contextmanager
def about(**what):
    before = _about.set({**(_about.get() or {}), **what})
    try:
        yield
    finally:
        _about.reset(before)


def note(step, **facts):
    if log := _log.get():
        caller = sys._getframe(1)
        log.add(step, f"{caller.f_code.co_filename.replace(chr(92), '/').rsplit('/', 1)[-1]}:{caller.f_lineno} "
                      f"{caller.f_code.co_name}", facts)
