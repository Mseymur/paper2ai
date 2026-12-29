"""The numbers of ask_long.py, as PLAN-long-use.md names them. Only runs that are complete in every arm count."""
import json
import random
import re
from collections import defaultdict
from statistics import mean

from ask_long import break_even, by_letter, name_of, records

OURS, EDGE, RESAMPLED = "ours-claude-sonnet-5-6-low", 10, 10_000
SIDES = 0.0125 / 2       # 95% for four comparisons
COSTS = {"seconds": 1, "tokens": 0, "dollars": 4}          # digits shown


def right_page(question, given):
    return bool({*map(int, re.findall(r"\d+", given)[:4])} & {*question["pages"]})


def corrected(grades, by_eye):
    """The verdicts after a look at the paper: {"drop": {id: why}, "verdicts": {id: {answer: verdict}}}."""
    fixed = by_eye.get("verdicts", {})
    return {i: {**given, **fixed.get(i, {})} for i, given in grades["answers"].items() if i not in by_eye.get("drop", {})}


def complete(runs, talks):
    """The records of the runs that every arm of a model has finished."""
    arms, have = defaultdict(set), defaultdict(set)
    for r in runs:
        arms[r["model"]].add(r["arm"])
        have[r["model"], r["run"], r["arm"]].add(r["talk"])
    done = {(m, n) for m, n, _ in have if all(len(have[m, n, arm]) == talks for arm in arms[m])}
    return [r for r in runs if (r["model"], r["run"]) in done]


def rows(runs, about, verdicts, ends):
    """One line for each answer: what was asked, by which arm, and how it went."""
    for r in runs:
        for place, (name, turn) in enumerate(zip(r["ids"], r["turns"]), 1):
            if name in verdicts:
                q = about[name]
                yield {"model": r["model"], "arm": r["arm"], "run": r["run"], "talk": r["talk"], "place": place, "length": len(r["ids"]), "id": name,
                       "kind": q["kind"], "paper": q["paper"], "verdict": verdicts[name][turn["answer"]], "letter": by_letter(q["answer"], turn["answer"]),
                       "end": ends[name_of(r)][name], "page": right_page(q, turn["page"]), **{k: turn[k] for k in COSTS}}


def share(lines, is_so):
    return mean(map(is_so, lines)) if lines else 0


def is_right(line):
    return line["verdict"] == "right"


def between(mine, theirs, value):
    """The difference of two arms and its interval, from drawing papers again."""
    papers = defaultdict(lambda: ([], []))
    for side, lines in enumerate((mine, theirs)):
        for line in lines:
            papers[line["paper"]][side].append(value(line))
    sums, draw = [(sum(a), len(a), sum(b), len(b)) for a, b in papers.values()], random.Random(0)

    def gap(some):
        a, n, b, m = map(sum, zip(*some))
        return a / n - b / m, (a / n) / (b / m) if b else 0
    drawn = [gap(draw.choices(sums, k=len(sums))) for _ in range(RESAMPLED)]
    low, high = int(RESAMPLED * SIDES), -int(RESAMPLED * SIDES) - 1
    return [(gap(sums)[i], sorted(d[i] for d in drawn)[low], sorted(d[i] for d in drawn)[high]) for i in (0, 1)]


def line_of(arm, lines, runs):
    kinds = " | ".join(f"{share([x for x in lines if x['kind'] == k], is_right):.1%}" for k in ("table", "figure", "text"))
    by_run = "/".join(str(sum(is_right(x) for x in lines if x["run"] == n)) for n in sorted({x["run"] for x in lines}))
    last = [x for x in lines if x["place"] > x["length"] - EDGE]
    cells = [share(lines, is_right), share(lines, lambda x: x["verdict"] == "wrong"), share(lines, lambda x: x["letter"]), share(lines, lambda x: x["end"] == "right"),
             share([x for x in lines if x["place"] <= EDGE], is_right), share(last, is_right), share(lines, lambda x: x["page"])]
    costs = " | ".join(f"{mean(x[k] for x in lines):,.{digits}f}" for k, digits in COSTS.items())
    size = mean(r["turns"][-1]["size"] for r in runs)
    return f"| {arm} | {by_run} | {kinds} | " + " | ".join(f"{c:.1%}" for c in cells) + f" | {costs} | {size:,.0f} |"


def report(folder, out):
    asked, conversion = (json.loads((folder / name).read_text("utf-8")) for name in ("questions.json", "conversion.json"))
    grades = json.loads((out / "grades.json").read_text("utf-8"))
    by_eye = json.loads((out / "checked.json").read_text("utf-8")) if (out / "checked.json").exists() else {}
    about, runs = {q["id"]: q for q in asked["questions"]}, complete(records(out), len(asked["conversations"]))
    every, text = list(rows(runs, about, corrected(grades, by_eye), grades["ends"])), []
    for model in sorted({r["model"] for r in runs}):
        arms = {arm: [x for x in every if (x["model"], x["arm"]) == (model, arm)] for arm in sorted({x["arm"] for x in every if x["model"] == model})}
        text += [f"\n## {model}: {len({x['id'] for x in every})} questions, runs {sorted({r['run'] for r in runs if r['model'] == model})}\n",
                 "| Arm | right in each run | tables | figures | text | right | wrong | by the letter | right at the end | first 10 | last 10 | page | seconds | tokens | dollars | size at the end |",
                 "|" + "---|" * 16]
        text += [line_of(arm, lines, [r for r in runs if (r["model"], r["arm"]) == (model, arm)]) for arm, lines in arms.items()]
        text += [""] + [against(arm, arms[OURS], lines, conversion) for arm, lines in arms.items() if arm != OURS]
    return "\n".join(text)


def against(arm, mine, theirs, conversion):
    gap, low, high = (100 * v for v in between(mine, theirs, is_right)[0])
    told = [f"ours against {arm}: {gap:+.1f} points ({low:+.1f} to {high:+.1f})"]
    for cost in COSTS:
        times, low, high = between(mine, theirs, lambda x, c=cost: x[c])[1]
        told.append(f"{cost} x{times:.2f} ({low:.2f} to {high:.2f})")
    for cost in ("seconds", "dollars"):
        ours, other = ([mean(x[cost] for x in lines if (x["talk"], x["place"]) == at) for at in sorted({(x["talk"], x["place"]) for x in lines})]
                       for lines in (mine, theirs))
        start = conversion[OURS][cost] - conversion.get(arm, {}).get(cost, 0)
        told.append(f"{cost} of the conversion paid back after {break_even(start, ours, other) if start > 0 else 0} questions")
    return "; ".join(told)
