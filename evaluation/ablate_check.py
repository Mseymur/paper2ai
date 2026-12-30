"""What each part of the table check is good for: plant errors in verified tables, switch one part off, count what gets through.

    python evaluation/ablate_check.py FOLDER-OF-PDFS [--reader claude] [--model claude-sonnet-5-6:low]

Asks no AI: the papers must have been converted before, so that the AI's answers are kept on this computer.
"""
import argparse
import random
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from functools import partial
from pathlib import Path
from unittest import mock

from attack_checker import errors, is_repaired

from paper2ai import check, convert, layout, merged, readers, tables

COPIES = 2               # of each kind of error, per table
AT_ONCE = 10
NUMBER = re.compile(r"\d[\d.,]*")
KINDS = {
    "changed": ("change a digit", "raise the last digit", "add a minus sign", "lose a minus sign",
                "lose a dash between two numbers", "write two numbers as one", "lose the stars", "write a power flat",
                "add a dash inside a number",
                "move the gap inside a number", "lose one of the signs in a cell"),
    "lost or added": ("lose a value", "lose a dash that is a value", "add a dash as a value", "lose the first row",
                      "lose the last row", "add words in brackets"),
    "wrong place": ("swap two cells in a row", "swap two cells in a column", "move the row labels down by one",
                    "slide a value into the empty cell beside it", "give a value to the empty column beside it too",
                    "give a value to the empty row below too"),
    "merged": ("write two rows as one", "write two rows under one label as one", "write every two rows as one",
               "write two columns as one")}
KIND_OF = {name: kind for kind, names in KINDS.items() for name in names}
OFF = {"lost words": (), "added words": (), "place": (("_misplaced", ([], [])),),
       "disputed spelling": (("_disputed", []),),
       "lone dashes and powers": (("_lone_dashes", ([], (), {})), ("_lost_powers", [])), "merged rows and columns": ()}


def verdict_without(part, table, words, vocabulary, drawn):
    """The verdict with one part of the check switched off; `part` None keeps all."""
    with ExitStack() as off:
        for name, nothing in OFF.get(part, ()):
            off.enter_context(mock.patch.object(check, name, lambda *_, nothing=nothing: nothing))
        if part == "merged rows and columns":
            off.enter_context(mock.patch.object(merged, "faults", lambda *_: []))
        found = check.verify(table, words, vocabulary, drawn)
    return replace(found, missing=() if part == "lost words" else found.missing,
                   invented=() if part == "added words" else found.invented)


def passes_simple_check(table, words):
    """A simple check to compare with: every number of the table is printed somewhere in its area."""
    printed = set(NUMBER.findall(" ".join(w.text for w in words)))
    return all(n in printed for cell in table.cells for n in NUMBER.findall(tables.plain(cell.text)))


def not_kept(*_):
    raise readers.ReaderError("this answer is not kept; convert the paper first", again=False)


def given_tables(paper, reader):
    """What the check was given for the first answer about each table of the paper, and what it said."""
    given, verify = {}, check.verify

    def watched(table, words, vocabulary, drawn=None):
        found = verify(table, words, vocabulary, drawn)
        given.setdefault(id(words), (table, words, vocabulary, drawn, found))
        return found

    with mock.patch.object(check, "verify", watched):
        result = convert.convert(paper, reader, layout.Layout(), figures=False)
    return list(given.values()), result.report["counts"]


def attack(chosen, paper):
    reader = readers.choose(*chosen)
    reader._send = not_kept                 # asks no AI
    given, counts = given_tables(paper, reader)
    rnd, tally = random.Random(Path(paper).stem), Counter()
    parts = (None, *OFF)
    for _, words, vocabulary, drawn, found in given:
        if not found.words:
            continue
        tally["first answer", "right away" if found.ok else "fault" if found.faults else "hint"] += 1
        if not found.ok:
            continue
        tally["simple check refuses a verified table"] += not passes_simple_check(found.table, words)
        for name, wrong in (e for _ in range(COPIES) for e in errors(found.table, rnd)):
            tally["planted", KIND_OF[name]] += 1
            tally["missed", "simple", KIND_OF[name]] += passes_simple_check(wrong, words)
            for part in parts:
                verdict = verdict_without(part, wrong, words, vocabulary, drawn)
                is_noticed = not verdict.ok or bool(verdict.described)
                if is_noticed:
                    tally["refused" if verdict.faults else "asked", part, KIND_OF[name]] += 1
                    continue
                state = "put right" if is_repaired(name, found.table, verdict.table) else "missed"
                tally[state, part, KIND_OF[name]] += 1
                if part is None:
                    tally["by name", state, name] += 1
    return tally, Counter(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--reader", default="claude")
    parser.add_argument("--model", default="claude-sonnet-5-6:low")
    parser.add_argument("--first", type=int, help="only so many papers")
    args = parser.parse_args()
    papers = sorted(map(str, Path(args.folder).glob("*.pdf")))[:args.first]
    with ProcessPoolExecutor(AT_ONCE) as pool:
        done = list(pool.map(partial(attack, (args.reader, args.model)), papers))
    tally, counts = (sum((d[i] for d in done), Counter()) for i in (0, 1))
    print(len(papers), "papers", dict(counts))
    for key in sorted((k for k in tally if k[0] == "first answer"), key=str):
        print(key, tally[key])
    print("simple check refuses a verified table:", tally["simple check refuses a verified table"])
    planted = {kind: tally["planted", kind] for kind in KINDS}
    print("planted", planted, sum(planted.values()))
    for word in ("refused", "asked", "put right"):
        print(word, {kind: tally[word, None, kind] for kind in KINDS})
    for key in sorted(k for k in tally if k[0] == "by name"):
        print(*key[1:], tally[key])
    for part in (None, *OFF, "simple"):
        missed = [tally["missed", part, kind] for kind in KINDS]
        print(f"{'missed, all parts on' if part is None else part:32}", *(f"{n:6}" for n in missed), f"{sum(missed):6}")


if __name__ == "__main__":
    main()
