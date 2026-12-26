"""Sheets for the look by eye, without the programs' names, and the verdicts put back beside the names.

    python evaluation/new_papers_by_eye.py sheets PAPERS_DIR [--parts 4]
    python evaluation/new_papers_by_eye.py again  PAPERS_DIR --before OLD_VERSIONS     # what was cut out anew since
    python evaluation/new_papers_by_eye.py join   PAPERS_DIR

PAPERS_DIR/by-eye/PART holds sheet.md and the pages as pictures. Whoever looks writes PART/verdicts.json: {"17": {"right": true, "why": "..."}}.
The names are in PAPERS_DIR/names.json, which must not be opened before the verdicts are there."""
import argparse
import json
import random
from pathlib import Path

from score_new_papers import SEED, is_right, save, shown

RIGHT_ONES = 10          # tables of each program that the judge called right, looked at too
WRONG_ONES = {"markitdown": 20}          # it has almost no tables: a sample is enough; of the others every one
HOW = """# Which of these tables are right?

Each item is one table as some program wrote it, a row on each line, cells parted by " | ". Compare it with the picture of the printed page. The LaTeX
is what the authors wrote; where page and LaTeX differ, the page counts. An item is **wrong** when somebody who reads only this item would be misled: would take a wrong value or word,
miss one, or give one to the wrong row or column. A lost minus sign or star, 103 for a power of ten, or two rows squeezed into one mislead. An empty cell where the page prints a dash for "nothing" does not.
It is **right** otherwise. Not errors: spacing, bold, capitals, LaTeX or plain ways to write the same thing, a missing caption or note, a heading in one row instead of two, a merged cell written once or
repeated, citations as numbers or names. A judge before you listed what it found, or nothing; it can be wrong either way, so look yourself.
If the table the LaTeX describes is not on the picture at all, write "not printed" as the reason.
"""


def sheets(papers, parts):
    versions = json.loads((papers / "versions.json").read_text("utf-8"))
    errors = {(v["id"], v["program"]): v["errors"] for v in json.loads((papers / "verdicts.json").read_text("utf-8")) if v.get("errors") is not None}
    right_ones = {key for key, found in errors.items() if is_right(found)}
    draw, picked = random.Random(SEED), []
    for program in sorted({v["program"] for v in versions}):
        mine = [v for v in versions if v["program"] == program and v["version"]]
        wrong = [v for v in mine if (v["id"], program) not in right_ones]
        right = [v for v in mine if (v["id"], program) in right_ones]
        picked += draw.sample(wrong, min(WRONG_ONES.get(program, len(wrong)), len(wrong)))
        picked += draw.sample(right, min(RIGHT_ONES, len(right)))
    names = lay_out(papers, picked, errors, parts, draw)
    save(papers / "names.json", names)


def again(papers, before):
    """One more sheet: versions looked at that are cut out or shown otherwise now, and those the judge calls wrong only now."""
    versions = json.loads((papers / "versions.json").read_text("utf-8"))
    names = json.loads((papers / "names.json").read_text("utf-8"))
    old = {(v["id"], v["program"]): (v["version"], v["pages"]) for v in json.loads(before.read_text("utf-8"))}
    errors = {(v["id"], v["program"]): v["errors"] for v in json.loads((papers / "verdicts.json").read_text("utf-8"))}
    looked = {tuple(name.split(" ", 1)) for name in names.values()}
    def is_due(v):
        key = v["id"], v["program"]
        if key in looked:
            return old[key] != (v["version"], v["pages"])
        return v["version"] and v["program"] not in WRONG_ONES and not is_right(errors[key])
    due, folder = [v for v in versions if is_due(v)], 1 + len(list((papers / "by-eye").iterdir()))
    if not due:
        return print("nothing to look at again")
    save(papers / "names.json", {**names, **lay_out(papers, due, errors, 1, random.Random(SEED), folder_from=folder, number_from=1000 * folder)})


def lay_out(papers, picked, errors, parts, draw, *, folder_from=1, number_from=1):
    """Writes the sheets and pictures: {item number: table and program}."""
    chosen = {t["id"]: t for t in json.loads((papers / "tables.json").read_text("utf-8"))}
    draw.shuffle(picked)
    order = {name: n for n, name in enumerate(dict.fromkeys(v["id"] for v in picked))}
    picked.sort(key=lambda v: order[v["id"]])            # the versions of a table stay together, in the drawn order
    names, now = {}, None
    texts = [[HOW] for _ in range(parts)]
    for n, v in enumerate(picked, number_from):
        part, table = order[v["id"]] % parts, chosen[v["id"]]
        folder = papers / "by-eye" / str(part + folder_from)
        folder.mkdir(parents=True, exist_ok=True)
        if v["id"] != now:
            now, picture = v["id"], f"table-{order[v['id']] + 1}.png"
            shown(papers / "pdf" / f"{table['paper']}.pdf", v["pages"]).save(folder / picture)
            texts[part].append(f"## Table {order[now] + 1}: see {picture}\n\n```latex\n" + "\n".join([*table["macros"], table["latex"]]) + "\n```\n")
        found = errors.get((v["id"], v["program"]))
        said = "no answer" if found is None else json.dumps(found, ensure_ascii=False)[:1500] if found else "nothing"
        texts[part].append(f"### Item {n}\n\n```\n{v['version']}\n```\n\nThe judge found: {said}\n")
        names[str(n)] = f"{v['id']} {v['program']}"
    for part, lines in enumerate(texts):
        (papers / "by-eye" / str(part + folder_from) / "sheet.md").write_text("\n".join(lines), "utf-8")
    print(len(picked), "items of", len(order), "tables in", parts, "parts")
    return names


def join(papers):
    names = json.loads((papers / "names.json").read_text("utf-8"))
    seen = {}
    for path in sorted((papers / "by-eye").glob("*/verdicts.json")):
        seen |= json.loads(path.read_text("utf-8"))
    if missing := sorted(names.keys() - seen.keys(), key=int):
        raise SystemExit(f"no verdict yet for items {', '.join(missing)}")
    last = {names[n]: seen[n] for n in sorted(names, key=int)}               # a later look replaces an earlier one
    by_table = {}
    for name, verdict in last.items():
        by_table.setdefault(name.split(" ")[0], []).append(verdict["why"])
    dropped = {name: whys[0] for name, whys in by_table.items() if all(why.lower().startswith("not printed") for why in whys)}
    save(papers / "by_eye.json", {"versions": last, "drop": dropped})
    print(len(last), "verdicts,", len(dropped), "tables dropped")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("sheets", "again", "join"))
    parser.add_argument("papers", type=Path)
    parser.add_argument("--parts", type=int, default=4)
    parser.add_argument("--before", type=Path)
    args = parser.parse_args()
    if args.step == "sheets":
        sheets(args.papers, args.parts)
    elif args.step == "again":
        again(args.papers, args.before)
    else:
        join(args.papers)


if __name__ == "__main__":
    main()
