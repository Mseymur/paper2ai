"""Several papers at the same time, each in a process of its own: while one waits for its AI, the next is prepared.

Processes, because PDFium must not be used by two threads.
"""
import multiprocessing
import os
import signal
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.connection import wait as wait_for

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


def _begin(begin):
    signal.signal(signal.SIGINT, lambda *_: sys.exit(130))        # Ctrl+C reaches every process: end without a word
    threading.Thread(target=_end_with_parent, daemon=True).start()
    _mine["tools"] = begin()


def _end_with_parent():
    """A main program that was killed cannot tell us to stop."""
    wait_for([multiprocessing.parent_process().sentinel])
    if cancel := getattr(_mine.get("tools"), "cancel", None):
        cancel()
    time.sleep(PARTING)
    os._exit(1)


def _work(work, paper):
    return work(_mine["tools"], *paper)
