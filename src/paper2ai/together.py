"""Several papers at the same time, each in a process of its own: while one waits for its AI, the next is prepared.

Processes, because PDFium must not be used by two threads.
"""
import multiprocessing
import os
import queue
import signal
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from multiprocessing.connection import wait as wait_for

LOOK = 0.2               # seconds between two looks whether somebody cancelled
PARTING = 5              # seconds for the AI apps to end once the main program is gone
_mine = {}               # in each process: what it converts with


def run(work, begin, papers, at_once):
    """(paper, what `work(tools, *paper)` returned or the Exception it raised), as they get done. `begin()` makes the tools once
    in each process. After an error with `stop` no paper is begun any more; it is raised when those at work are finished."""
    context, last = multiprocessing.get_context("spawn"), None
    with ProcessPoolExecutor(min(at_once, len(papers)), context, _begin, (begin,)) as pool:
        waiting = {pool.submit(_work, work, paper): paper for paper in papers}
        try:
            while waiting:
                for future in wait(waiting, return_when=FIRST_COMPLETED).done:
                    paper = waiting.pop(future)
                    error = future.exception()
                    if getattr(error, "stop", False):
                        last = last or error
                        waiting = {f: p for f, p in waiting.items() if not f.cancel()}
                    else:
                        yield paper, error or future.result()
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
    if last:
        raise last


class Aside:
    """A process of its own for a thread of the app: it does one job after the other, says how far it is, and can be cancelled."""

    def __init__(self, begin):
        self._begin, self._pool = begin, None

    def run(self, work, job, cancelled, told):
        """What `work(tools, cancel, tell, *job)` returns. `told` gets everything `tell` is called with."""
        if self._pool is None:
            context = multiprocessing.get_context("spawn")
            self._cancel, self._said = context.Event(), context.Queue()
            self._pool = ProcessPoolExecutor(1, context, _begin_aside, (self._begin, self._cancel, self._said))
        future = self._pool.submit(_work_aside, work, job)
        while True:
            if cancelled.is_set():
                self._cancel.set()
            try:
                told(*self._said.get(timeout=LOOK))
            except queue.Empty:
                if future.done():
                    break
        try:
            return future.result()
        except BaseException as error:                       # what a failed or cancelled job left running must not reach the next
            self._cancel.set()
            self._pool.shutdown(wait=False)
            self._pool = None
            if isinstance(error, BrokenProcessPool):
                raise RuntimeError("the program that reads this paper ended by itself, perhaps for lack of memory") from error
            raise


def _begin_aside(begin, cancel, said):
    _mine.update(stop=cancel, said=said)
    _begin(begin)


def _work_aside(work, job):
    return work(_mine["tools"], _mine["stop"], lambda *words: _mine["said"].put(words), *job)


def _begin(begin):
    signal.signal(signal.SIGINT, lambda *_: sys.exit(130))        # Ctrl+C reaches every process: end without a word
    threading.Thread(target=_end_with_parent, daemon=True).start()
    _mine["tools"] = begin()


def _end_with_parent():
    """A main program that was killed cannot tell us to stop."""
    wait_for([multiprocessing.parent_process().sentinel])
    if cancel := getattr(_mine.get("tools"), "cancel", None):
        cancel()
    if stop := _mine.get("stop"):
        stop.set()
    time.sleep(PARTING)
    os._exit(1)


def _work(work, paper):
    return work(_mine["tools"], *paper)
