"""Try to fool the table checker: take tables it verified, plant one error in each copy, and count what gets through.

    python evaluation/attack_checker.py PDF... [--reader agy]

An error counts as caught when the table is no longer verified, and as repaired when the checker put the printed text back.
Anything else is a miss. Results are compared with plain string operations written here, never with the checker's own: an
earlier version that borrowed the checker's comparison reported no misses while every lost minus sign got through.
"""
import argparse
import html
import random
import re
from collections import Counter
from dataclasses import replace

from paper2ai import check, convert, layout, readers, tables

COPIES = 6               # of each kind of error, per table
DASH = {"-", "−", "–", "—"}
POWER = re.compile(r"([0-9])<(su[pb])>([-−–]?[0-9]+)</\2>")
SIGN = re.compile(r"(?<![0-9])[-−±∗*]\s?(?=\.?[0-9])|(?<=[0-9])[∗*†‡°%]")


def raw(text):
    text = re.sub(r"(?<![0-9])\s+|\s+(?![0-9])", "", re.sub(r"</?(su[bp]|br|b|i)/?>", "", html.unescape(text)))
    return text.replace("−", "-").replace("–", "-").casefold()


def is_repaired(name, right, now):
    if name == "write a power flat":
        return all(POWER.findall(c.text) == POWER.findall(d.text) for c, d in zip(now.cells, right.cells))
    if name == "raise the last digit":                   # an error in the small print itself
        return "".join(tables.render(now).split()) == "".join(tables.render(right).split())
    return [raw(c.text) for c in now.cells] == [raw(c.text) for c in right.cells]


def is_noticed(verdict):
    """Refused, or accepted with a note that names what only the AI says."""
    return not verdict.ok or bool(verdict.described)


def verified_tables(papers, reader):
    """(words, vocabulary, drawn lines, table) of every table the checker accepts in these papers."""
    found, original = [], check.verify

    def watched(table, words, vocabulary, drawn=None):
        verdict = original(table, words, vocabulary, drawn)
        if verdict.ok:
            found.append((words, vocabulary, drawn, verdict.table))
        return verdict

    check.verify = watched
    try:
        regions = layout.Layout()
        for paper in papers:
            convert.convert(paper, reader, regions, figures=False)
    finally:
        check.verify = original
    return found


def edit(table, changes):
    return table.with_cells([replace(c, text=changes.get((c.row, c.col), c.text)) for c in table.cells])


def errors(table, rnd):
    """(name, table with that error), one of each kind that this table allows."""
    grid = {(c.row, c.col): c.text for c in table.cells if c.rowspan == 1 == c.colspan}
    filled = [spot for spot in grid if grid[spot]]

    def pick(allowed):
        spots = [s for s in filled if allowed(s)]
        return rnd.choice(spots) if spots else None

    def differs(a, b):
        return b in grid and raw(grid[a]) != raw(grid[b])

    def same_otherwise(spot):
        return all(raw(text) == raw(grid.get((r + 1, c), "")) for (r, c), text in grid.items() if r == spot[0] and c != spot[1])

    for name, down, right in (("swap two cells in a row", 0, 1), ("swap two cells in a column", 1, 0)):
        # Two rows that differ in this one cell only: swapping it changes their order, not what they say.
        if spot := pick(lambda s: differs(s, (s[0] + down, s[1] + right)) and not (down and same_otherwise(s))):
            other = (spot[0] + down, spot[1] + right)
            yield name, edit(table, {spot: grid[other], other: grid[spot]})
    labels = sorted(s for s in filled if s[1] == 0 and s[0] > 0)
    moved = [grid[s] for s in labels[-1:] + labels[:-1]]
    if [raw(grid[s]) for s in labels] != [raw(m) for m in moved]:
        yield "move the row labels down by one", edit(table, dict(zip(labels, moved, strict=True)))
    if spot := pick(lambda s: re.search(r"[0-9]", grid[s]) and "<" not in grid[s]):
        value = grid[spot]
        at = rnd.choice([m.start() for m in re.finditer(r"[0-9]", value)])
        yield "change a digit", edit(table, {spot: f"{value[:at]}{(int(value[at]) + rnd.randint(1, 9)) % 10}{value[at + 1:]}"})
        yield "lose a value", edit(table, {spot: ""})
        if re.search(r"[0-9]{2}$", value):
            yield "raise the last digit", edit(table, {spot: f"{value[:-1]}<sup>{value[-1]}</sup>"})
        if value[0].isdigit():
            yield "add a minus sign", edit(table, {spot: "-" + value})
    if spot := pick(lambda s: grid[s][0] in "-−–" and re.search(r"\d", grid[s])):
        yield "lose a minus sign", edit(table, {spot: grid[spot][1:]})
    inner = r"(?<=[0-9])\s*[-−–]\s*(?=[0-9])"
    if spot := pick(lambda s: re.search(inner, grid[s])):
        yield "lose a dash between two numbers", edit(table, {spot: re.sub(inner, "", grid[spot], count=1)})
    if spot := pick(lambda s: re.search(r"[0-9] [0-9]", grid[s])):
        yield "write two numbers as one", edit(table, {spot: re.sub(r"(?<=[0-9]) (?=[0-9])", "", grid[spot], count=1)})
    if spot := pick(lambda s: "*" in grid[s] and grid[s].strip("*")):
        yield "lose the stars", edit(table, {spot: grid[spot].replace("*", "")})
    if spot := pick(lambda s: grid.get((s[0], s[1] + 1)) == ""):
        yield "slide a value into the empty cell beside it", edit(table, {spot: "", (spot[0], spot[1] + 1): grid[spot]})
    yield from joined_rows(table, grid, pick)
    yield from merged_columns(table, grid, rnd)
    yield from lost_or_added(table, grid, pick, rnd)
    yield from lost_sign(table, grid, pick, rnd)


def joined_rows(table, grid, pick):
    if table.height > 3 and (spot := pick(lambda s: grid.get((s[0] + 1, s[1])))):
        yield "write two rows as one", edit(table, _joined(grid, spot[0]))
    if table.height > 3 and (spot := pick(lambda s: s[0] and not s[1] and grid.get((s[0] + 1, 0)) == ""
                                          and sum(bool(grid.get((s[0] + 1, c))) for c in range(table.width)) > 1)):
        yield "write two rows under one label as one", edit(table, _joined(grid, spot[0]))


def _joined(grid, row):
    """Two rows written into the first of them."""
    return {s: f"{grid[s]} {grid.get((row + 1, s[1]), '')}".strip() if s[0] == row else ""
            for s in grid if s[0] in (row, row + 1)}


def lost_or_added(table, grid, pick, rnd):
    """Dashes that stand alone, whole rows, words of the AI's own, and a value spread over an empty neighbour."""
    if spot := pick(lambda s: POWER.search(grid[s])):
        yield "write a power flat", edit(table, {spot: POWER.sub(r"\1\3", grid[spot])})
    if spot := pick(lambda s: re.search(r"[0-9]{2}", grid[s]) and "<" not in grid[s]):
        yield "add a dash inside a number", edit(table, {spot: re.sub(r"(?<=[0-9])(?=[0-9])", "-", grid[spot], count=1)})
    if spot := pick(lambda s: grid[s] in DASH):
        yield "lose a dash that is a value", edit(table, {spot: ""})
    if any(text in DASH for text in grid.values()) and (empty := [s for s in grid if not grid[s] and s[0] and s[1]]):
        yield "add a dash as a value", edit(table, {rnd.choice(empty): "−"})
    for name, row in (("lose the first row", 0), ("lose the last row", table.height - 1)):
        if sum(bool(text) for (r, _), text in grid.items() if r == row) > 1 and table.height > 3:
            yield name, edit(table, {s: "" for s in grid if s[0] == row})
    if table.height > 4:
        pairs = {(r, c): f"{text}<br>{grid.get((r + 1, c), '')}" if r % 2 else "" for (r, c), text in grid.items()
                 if 0 < r < table.height - (table.height + 1) % 2}
        if all(s in pairs for s in grid if 0 < s[0] < table.height - 1):
            yield "write every two rows as one", edit(table, {s: re.sub("^<br>|<br>$", "", text) for s, text in pairs.items()})
    if spot := pick(lambda s: re.search(r"[0-9]{2} [0-9]{2}", grid[s])):
        moved = re.sub(r"([0-9]) ([0-9])(?=[0-9])", r"\1\2 ", grid[spot], count=1)
        yield "move the gap inside a number", edit(table, {spot: moved})
    if spot := pick(lambda s: s[0] and re.search(r"[0-9]", grid[s])):
        yield "add words in brackets", edit(table, {spot: f"{grid[spot]} [not significant]"})
    for name, down, right in (("give a value to the empty column beside it too", 0, 1),
                              ("give a value to the empty row below too", 1, 0)):
        if spot := pick(lambda s: re.search(r"[0-9]", grid[s]) and s[0] and s[1] and grid.get((s[0] + down, s[1] + right)) == ""):
            other = (spot[0] + down, spot[1] + right)
            yield name, table.with_cells([replace(c, rowspan=1 + down, colspan=1 + right) if (c.row, c.col) == spot else c
                                          for c in table.cells if (c.row, c.col) != other])


def lost_sign(table, grid, pick, rnd):
    """One of several signs in a cell, wherever it stands: "[−0.52, 0.31]" for "[−0.52, −0.31]"."""
    if spot := pick(lambda s: len(SIGN.findall(grid[s])) > 1):
        at = rnd.choice(list(SIGN.finditer(grid[spot])))
        yield "lose one of the signs in a cell", edit(table, {spot: grid[spot][:at.start()] + grid[spot][at.end():]})


def merged_columns(table, grid, rnd):
    rows = range(table.height)
    columns = [c for c in range(table.width - 1) if sum(bool(grid.get((r, c)) and grid.get((r, c + 1))) for r in rows) > 2]
    if columns:
        col = rnd.choice(columns)
        joined = {(r, c): f"{text} {grid.get((r, c + 1), '')}".strip() for (r, c), text in grid.items() if c == col}
        yield "write two columns as one", edit(table, {**joined, **{s: "" for s in grid if s[1] == col + 1}})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("papers", nargs="+")
    parser.add_argument("--reader", default="auto")
    parser.add_argument("-v", "--verbose", action="store_true", help="show every miss")
    args = parser.parse_args()
    rnd, planted, caught, asked, repaired = random.Random(1), Counter(), Counter(), Counter(), Counter()
    found = verified_tables(args.papers, readers.choose(args.reader))
    for words, vocabulary, lines, table in found:
        for name, wrong in (e for _ in range(COPIES) for e in errors(table, rnd)):
            verdict = check.verify(wrong, words, vocabulary, lines)
            planted[name] += 1
            caught[name] += is_noticed(verdict)
            asked[name] += bool(is_noticed(verdict) and not verdict.faults)
            repaired_now = not is_noticed(verdict) and is_repaired(name, table, verdict.table)
            repaired[name] += repaired_now
            if args.verbose and not is_noticed(verdict) and not repaired_now and len(wrong.cells) == len(table.cells):
                print(name, [(c.row, c.col, a.text, b.text) for c, a, b in
                             zip(table.cells, wrong.cells, verdict.table.cells, strict=True) if raw(c.text) != raw(b.text)])
    print(f"{len(found)} verified tables")
    for name, n in planted.items():
        print(f"{name:45} {n:5} planted {caught[name] - asked[name]:5} refused "
              f"{asked[name]:5} only asked about or noted {repaired[name]:5} repaired "
              f"{n - caught[name] - repaired[name]:4} missed")
    missed = planted.total() - caught.total() - repaired.total()
    print(f"{planted.total()} errors planted, {caught.total() - asked.total()} refused, {asked.total()} only asked about or "
          f"noted, {missed} missed ({100 * missed / max(1, planted.total()):.1f}%)")


if __name__ == "__main__":
    main()
