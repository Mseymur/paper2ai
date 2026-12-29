"""The report of score_new_papers.py: how many tables are right, how sure the difference is, and how good the judge was."""
import json
import random
from collections import defaultdict

from ask_library import by_chance, corrected
from score_new_papers import is_right

MAIN, DRAWS = "ours-claude-sonnet-5-6-low", 10_000
SIDE = 0.05 / 7 / 2      # 95% shared among the seven needs of BENCHMARK.md


def lead(pairs, seed=0, side=0.025):
    """(difference in points, its interval) of [(paper, ours right, other right)], from drawing papers again; 95% by default."""
    papers, draw = defaultdict(list), random.Random(seed)
    for paper, ours, other in pairs:
        papers[paper].append(ours - other)
    groups = [(sum(found), len(found)) for found in papers.values()]
    means = []
    for _ in range(DRAWS):
        some = draw.choices(groups, k=len(groups))
        means.append(100 * sum(a for a, _ in some) / sum(n for _, n in some))
    means.sort()
    return 100 * sum(a for a, _ in groups) / sum(n for _, n in groups), means[int(side * DRAWS)], means[int((1 - side) * DRAWS)]


def judged(papers):
    """{(table, program): right?} after the look by eye, which overrules the judge; what was not found is wrong."""
    verdicts = json.loads((papers / "verdicts.json").read_text("utf-8"))
    looked = papers / "by_eye.json"
    by_eye = json.loads(looked.read_text("utf-8")) if looked.exists() else {}
    out = {(v["id"], v["program"]): is_right(v["errors"]) for v in verdicts if "program" in v and v["errors"] is not None}
    seen = {tuple(key.split(" ", 1)): value["right"] for key, value in by_eye.get("versions", {}).items()}
    return {**out, **seen}, by_eye.get("drop", {})


def report(papers):
    versions = json.loads((papers / "versions.json").read_text("utf-8"))
    marks, dropped = judged(papers)
    strict = {(v["id"], v["program"]) for v in json.loads((papers / "verdicts.json").read_text("utf-8")) if v.get("errors") == []}
    tables = sorted({v["id"] for v in versions} - {*dropped})
    about = {(v["id"], v["program"]): v for v in versions if v["id"] in tables}
    programs = sorted({program for _, program in about})
    if missing := [key for key, v in about.items() if v["version"] and key not in marks]:
        raise SystemExit(f"no verdict for {len(missing)} versions, such as {missing[0]}")
    right = {key: marks.get(key, False) for key in about}
    lines = [f"{len(tables)} tables of {len({v['paper'] for v in about.values()})} papers, {len(dropped)} dropped"]
    for program in programs:
        mine = [about[name, program] for name in tables]
        good = sum(right[v["id"], program] for v in mine)
        silent = sum(not right[v["id"], program] and not v["warned"] for v in mine)
        needless = sum(right[v["id"], program] and v["warned"] for v in mine)
        rows, held = sum(v["rows"] for v in mine), sum(v["rows_right"] for v in mine)
        whole = sum(v["rows_right"] == v["rows"] for v in mine)
        lines.append(f"{program:30} right {good} ({100 * good / len(mine):.1f}%), without any difference "
                     f"{sum((v['id'], program) in strict for v in mine)}, wrong without a warning {silent}, "
                     f"right with a warning {needless}, no table: {sum(not v['is_table'] for v in mine)} "
                     f" | without AI: tables {whole} ({100 * whole / len(mine):.1f}%), rows {100 * held / rows:.1f}%")
    chances = {}
    exact = {key: v["rows_right"] == v["rows"] for key, v in about.items()}
    for kind, value in (("judged", right.get), ("without AI", exact.get)):
        for other in (p for p in programs if p != MAIN):
            pairs = [(about[name, MAIN]["paper"], value((name, MAIN)), value((name, other))) for name in tables]
            only, there = sum(a and not b for _, a, b in pairs), sum(b and not a for _, a, b in pairs)
            chances[f"{kind} {other}"] = by_chance(only, there)
            points, low, high = lead(pairs)
            lines.append(f"{kind}: ours leads {other} by {points:.1f} points ({low:.1f} to {high:.1f}); "
                         f"only ours {only}, only there {there}")
    lines.append(f"McNemar after Holm: { {k: round(p, 4) for k, p in corrected(chances).items()} }")
    lines.append(controls({key: good for key, good in marks.items() if key[0] in tables}, right))
    return "\n".join(lines)


def controls(marks, right):
    """How often the judge itself was wrong: planted digits it did not see, and copies it judged otherwise than their original."""
    planted = [(right.get((n, p.split(" in ")[1])), good) for (n, p), good in marks.items() if p.startswith("planted")]
    caught = [good for before, good in planted if before]
    copies = [right.get((n, p.split(" of ")[1])) == good for (n, p), good in marks.items() if p.startswith("copy")]
    return (f"The judge: saw {caught.count(False)} of {len(caught)} planted digits in versions it called right; "
                 f"gave {sum(copies)} of {len(copies)} copies the same verdict as the original")
