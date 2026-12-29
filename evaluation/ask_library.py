"""One question, one new chat, a folder with a whole library: PDFs against converted files. The protocol is in PLAN-library.md.

    python evaluation/ask_library.py ask    LIBRARY OUT --arm pdf markitdown ours --model haiku:low [--pilot]
    python evaluation/ask_library.py grade  LIBRARY OUT
    python evaluation/ask_library.py report LIBRARY OUT

LIBRARY holds questions.json and one folder for each arm. The AI works in a copy of the folder that is thrown away. It has the
shell and may read, but reaches neither the internet nor anything outside; every command is kept in the record. macOS only (cp -c).
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import comb
from pathlib import Path

import other_apps
from ask_papers import claude, listed, tokens

# hidden folders in which kept answers and logs of the AI apps lie; the others are needed to start a shell
KEPT = (".cache", ".claude/projects", ".claude/history.jsonl", ".claude/file-history", ".claude-science", ".codex", ".gemini", ".antigravity", ".paper2ai", ".mineru", ".config", ".ssh", ".env", ".cursor", ".copilot",
        ".zsh_history", ".bash_history", ".zsh_sessions")
ALONE = {"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                     "network": {"allowedDomains": []}, "filesystem": {"denyRead": [str(p) for p in Path.home().glob("[!.]*") if p.name != "Library"]}}}
TASKS = {
    "find": """This folder is a researcher's library of scientific papers. Answer the question from these papers only, not from memory. Give
numbers exactly as printed. If the papers do not tell, answer "not found". In `source` name the file, in `page` the page.

{question}""",
    "verify": """This folder is a researcher's library of scientific papers. A literature review contains the sentence below. Check in the paper it
speaks of whether the paper really says so. Answer `supported` if everything in it is right, `contradicted` if anything in it is wrong
(say what in `why`), `not found` if the library does not tell. In `source` name the file, in `page` the page.

{question}""",
    "compare": """This folder is a researcher's library of scientific papers. Fill in one row of a comparison table for each user study named below, from
these papers only, not from memory. If a paper reports several studies, take its main one, and say which. Write "not found" where a paper does not tell.

{question}""",
}
TEXT = {"type": "string"}
COLUMNS = {"design": "design of the study", "participants": "number of participants and who they were", "device": "device or hardware",
           "conditions": "conditions compared", "measures": "what was measured, with which scales"}
SCHEMAS = {"find": {"answer": TEXT, "source": TEXT, "page": TEXT},
           "verify": {"answer": {"enum": ["supported", "contradicted", "not found"]}, "why": TEXT, "source": TEXT, "page": TEXT},
           "compare": {"rows": {"type": "array", "items": {
               "type": "object", "properties": dict.fromkeys(("study", *COLUMNS), TEXT), "required": ["study", *COLUMNS],
               "additionalProperties": False}}}}
GRADE = """Below are questions about scientific papers, each with the right answer, what to accept, and several given answers.
Judge every given answer by its meaning: `right` when it says what the right answer says, however it is worded; `wrong` when a value, sign,
name or direction differs or a required part is missing; `none` when it says that it did not find or does not know the answer.

{questions}"""
VERDICTS = listed("verdicts", {"id": TEXT, "given": TEXT, "verdict": {"enum": ["right", "wrong", "none"]}})
WORK = ".work"           # the shell's own temporary folder is shared by all chats, and what lies there cannot be opened
SPACE = f"\n\nIf you need temporary files, put them into the folder ./{WORK}."
SETUP = {}               # a program the AI may use: {"instructions": FILE, "environment": {...}, "sockets": [...], "read": [FOLDER], "program": [FOLDER]}
AT_ONCE_BROKEN = 60      # seconds: when all tries break within this time, the app or the network is at fault, not the question
TRIES = 3                # then the question counts as not answered
TOGETHER = 8             # questions for the grader at a time
RESAMPLED = 10_000


def broken(target, failures, rounds=5):
    """A question that got no answer in all tries is not written among the answers, or nobody would ask it again: it waits in failed/ for the next start. Only after so many starts it counts as failed. True: written for good."""
    note = target.parent / "failed" / target.name
    before = json.loads(note.read_text("utf-8"))["starts"] if note.exists() else 0
    note.parent.mkdir(exist_ok=True)
    note.write_text(json.dumps({"starts": before + 1, "failures": failures}, ensure_ascii=False), "utf-8")
    return before + 1 >= rounds


class Limit(Exception):
    """A usage limit is reached: this says nothing about the arm, so stop and go on later."""


def tools(setup):
    """What the AI app is told about its tools, and about a program that it may use."""
    sandbox = {**ALONE["sandbox"], "network": {"allowedDomains": [], "allowUnixSockets": setup.get("sockets", [])},
               "filesystem": {"denyRead": [*ALONE["sandbox"]["filesystem"]["denyRead"], *(str(Path.home() / name) for name in KEPT), *(str(p) for name in ("-Users-*", "s") for p in Path("/private/tmp").glob(f"claude-*/{name}"))], "allowRead": setup.get("program", [])}}
    return ["--tools", "Read,Bash", "--allowedTools", "Bash", "Read(./**)", *(f"Read(/{folder}/**)" for folder in setup.get("read", [])),
            "--settings", json.dumps({"sandbox": sandbox}),
            *(["--append-system-prompt", Path(setup["instructions"]).read_text("utf-8")] if "instructions" in setup else [])]


def run(question, folder, model):
    kind, _, effort = model.partition(":")
    fields = SCHEMAS[question["task"]]
    schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    with tempfile.TemporaryDirectory(prefix="library-") as place:
        copy = Path(place) / "library"
        subprocess.run(["cp", *["-c"] * (sys.platform == "darwin"), "-R", f"{Path(folder).resolve()}", copy], check=True)         # resolved: a link would be copied as a link, and the AI would write into the original
        (copy / WORK).mkdir()
        if other_apps.app_of(model):
            turn = other_apps.converse([TASKS[question["task"]].format(question=question["question"]) + SPACE], copy, model, SETUP, schema, Limit)[0]
            return {**{k: turn[k] for k in fields}, "tokens": {"read": turn["tokens"], "written": turn["written"]}, "dollars": turn["dollars"], "turns": len(turn["steps"]) + 1,
                    "seconds": round(turn["seconds"], 1), "steps": turn["steps"]}
        done = subprocess.run(
            ["claude", "--print", "--restricted", "--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--no-chrome",
             "--disable-slash-commands", "--permission-mode", "dontAsk", *tools(SETUP),
             "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(schema), "--model", kind, "--effort", effort],
            input=TASKS[question["task"]].format(question=question["question"]) + SPACE, cwd=copy, capture_output=True, text=True, timeout=1200,
            env={**os.environ, **SETUP.get("environment", {})}, check=False)
    lines = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    reply = next((line for line in lines if line.get("type") == "result"), {})
    if re.search(r"limit|overloaded|out of .{0,12}usage|\b(?:429|529)\b", str(reply.get("result", "")), re.I) and reply.get("is_error"):
        raise Limit(reply["result"])
    if not reply.get("structured_output"):
        raise RuntimeError(f"no answer: {reply.get('subtype')} {str(reply.get('result'))[:200]} {done.stderr[-200:]}")
    messages = [line["message"]["content"] for line in lines if line.get("type") == "assistant"]
    steps = [part["input"] for content in messages for part in content if part.get("type") == "tool_use" and part["name"] in ("Read", "Bash")]
    return {**reply["structured_output"], "tokens": tokens(reply), "dollars": reply["total_cost_usd"], "turns": reply["num_turns"],
            "seconds": round(reply["duration_ms"] / 1000, 1), "steps": [s.get("command") or f"Read {s.get('file_path')} {s.get('pages', '')}"
                                                                         for s in steps]}


def ask(library, out, questions, arms, model, at_once):
    """The arms take turns in random order, so that a slow hour of the service meets all of them."""
    out.mkdir(parents=True, exist_ok=True)
    mix, stopped, again = random.Random(1), [], []

    def one(job):
        question, arm = job
        begun = time.monotonic()
        target = out / f"{arm} {model.replace(':', '-')} {question['task']} {question['id']}.json"
        if target.exists() or stopped:
            return
        found, failures = None, []
        while not found and len(failures) < TRIES:
            try:
                found = run(question, library / arm, model)
            except Limit as error:
                stopped.append(str(error))
                return
            except (RuntimeError, OSError, json.JSONDecodeError, subprocess.SubprocessError) as error:
                failures.append(str(error)[:300])
        if not found and time.monotonic() - begun < AT_ONCE_BROKEN:
            return stopped.append(f"{target.stem} broke {TRIES} times at once: {failures[-1]}")
        if not found and not broken(target, failures):
            return again.append(target.stem)
        found = {**(found or {"answer": "not found", "rows": []}), "failures": failures}
        target.write_text(json.dumps({"arm": arm, "model": model, "id": question["id"], "task": question["task"], **found},
                                     ensure_ascii=False, indent=1), "utf-8")

    with ThreadPoolExecutor(at_once) as pool:
        list(pool.map(one, [(q, arm) for q in questions for arm in mix.sample(arms, len(arms))]))
    if stopped:
        raise SystemExit(f"Stopped, run again later to go on: {stopped[0]}")
    if again:
        raise SystemExit(f"{len(again)} got no answer, run again: {again[0]}")


def records(out):
    return [json.loads(p.read_text("utf-8")) for p in sorted(out.glob("*.json")) if p.name not in ("grades.json", "checked.json")]


def pieces(question, record):
    """What is judged by itself: an answer, or each cell of a table. Yields (name, question, right answer, given answer)."""
    if question["task"] != "compare":
        yield "", question["question"], f"{question['answer']}\nAccept: {question['accept']}", record["answer"]
        return
    rows = {row["study"].strip().casefold(): row for row in record["rows"]}
    for study, cells in question["studies"].items():
        for column, right in cells.items():
            row = rows.get(study.casefold(), {})
            yield (f"{study}: {column}", f"{study}: {COLUMNS[column]}?",
                   f"{right}\nAccept: the main facts of this, shorter or in other words; details may be missing, nothing may contradict it",
                   row.get(column, "not found"))


def grade(questions, out, model):
    """Claims need no judge. All other answers to a question are shown together, in random order, without their arm."""
    given, mix, verdicts = defaultdict(list), random.Random(0), {}
    for r in records(out):
        given[r["id"], r["task"]].append(r)
    order = {}                                       # {(id, piece): [(record, question, right answer, given answer)]}
    for q in questions:
        for r in given[q["id"], q["task"]] if q["task"] != "verify" else ():
            for name, *shown in pieces(q, r):
                order.setdefault((q["id"], name), []).append((r, *shown))
    order = [(key, mix.sample(answers, len(answers))) for key, answers in order.items()]

    def some(few):
        shown = "\n\n".join(f"## Question {number}\n{answers[0][1]}\nRight answer: {answers[0][2]}\n" + "\n".join(
            f"Given {n}: {answer[3]}" for n, answer in enumerate(answers, 1)) for number, (_, answers) in few)
        return claude(GRADE.format(questions=shown), VERDICTS, model)["structured_output"]["verdicts"]

    numbered = list(enumerate(order, 1))
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(some, [numbered[i:i + TOGETHER] for i in range(0, len(numbered), TOGETHER)]):
            verdicts.update({(v["id"].split()[-1], v["given"].split()[-1]): v["verdict"] for v in found})
    grades = [{"id": key[0], "piece": key[1], "task": r["task"], "arm": r["arm"], "model": r["model"],
               "verdict": verdicts[str(number), str(n)]}                               # a missing verdict must fail loudly
              for number, (key, answers) in numbered for n, (r, *_) in enumerate(answers, 1)]
    grades += [{"id": q["id"], "piece": "", "task": "verify", "arm": r["arm"], "model": r["model"],
                "verdict": "none" if r["answer"] == "not found" else "right" if r["answer"] == q["answer"] else "wrong"}
               for q in questions if q["task"] == "verify" for r in given[q["id"], "verify"]]
    (out / "grades.json").write_text(json.dumps(grades, ensure_ascii=False, indent=1), "utf-8")


def by_chance(only_one, only_other):
    """Exact two-sided McNemar test: how likely so uneven a split is if both arms are equally good."""
    both = only_one + only_other
    return min(1.0, 2 * sum(comb(both, k) for k in range(min(only_one, only_other) + 1)) / 2 ** both) if both else 1.0


def share(pairs, papers):
    """How many times as much the second arm needs, with a 95% interval from drawing papers again."""
    groups, mix = defaultdict(list), random.Random(0)
    for pair, paper in zip(pairs, papers, strict=True):
        groups[paper].append(pair)
    groups = [(sum(a for a, _ in g), sum(b for _, b in g)) for g in groups.values()]
    drawn = sorted(sum(b for _, b in g) / sum(a for a, _ in g) for g in (mix.choices(groups, k=len(groups)) for _ in range(RESAMPLED)))
    return sum(b for _, b in groups) / sum(a for a, _ in groups), drawn[RESAMPLED // 40], drawn[-RESAMPLED // 40]


def corrected(chances):
    """Holm's correction for asking several times: {name: p} to {name: corrected p}."""
    out, highest = {}, 0
    for place, name in enumerate(sorted(chances, key=chances.get)):
        highest = max(highest, min(1, chances[name] * (len(chances) - place)))
        out[name] = highest
    return out


COSTS = {"tokens": lambda r: r["tokens"]["read"], "dollars": lambda r: r["dollars"], "seconds": lambda r: r["seconds"],
         "turns": lambda r: r["turns"]}


def told(name, runs, marks):
    """One arm's line: how many answers of each kind were right, and what a question cost."""
    kinds, answered = defaultdict(list), [r for r in runs if "tokens" in r]
    for kind, mark in marks:
        kinds[kind].append(mark)
    counts = [sum(m.count(v) for m in kinds.values()) for v in ("right", "wrong", "none")]
    costs = [sum(cost(r) for r in answered) / len(answered) for cost in COSTS.values()]
    return (f"  {name:12} right {counts[0]}, wrong {counts[1]}, none {counts[2]} | "
            + ", ".join(f"{kind} {m.count('right')}/{len(m)}" for kind, m in sorted(kinds.items()))
            + " | {:,.0f} tokens, ${:.4f}, {:.1f} s, {:.1f} turns".format(*costs) + f" | no answer after {TRIES} tries: {len(runs) - len(answered)}")


def checked(grades, by_eye):
    """The grades after a look at the paper itself. A key can be wrong or too narrow, so whoever reads the answers it calls wrong
    writes down, with the reason, which questions go for all arms ("drop") and which answers are right after all ("right"): a
    question for all arms alike, or one answer as "ID ARM MODEL"."""
    right = by_eye.get("right", {})
    return [{**g, "verdict": "right"} if g["verdict"] == "wrong" and {g["id"], f"{g['id']} {g['arm']} {g['model']}"} & {*right} else g
            for g in grades if g["id"] not in by_eye.get("drop", {})]


def report(questions, out):
    by_eye = json.loads((out / "checked.json").read_text("utf-8")) if (out / "checked.json").exists() else {}
    questions = [q for q in questions if q["id"] not in by_eye.get("drop", {})]
    about = {q["id"]: q for q in questions}
    runs = {(r["arm"], r["model"], r["id"]): r for r in records(out)}
    grades = checked(json.loads((out / "grades.json").read_text("utf-8")), by_eye)
    arms, models = sorted({g["arm"] for g in grades}), sorted({g["model"] for g in grades})
    chances, lines = {}, []
    for model in models:
        done = [q for q in about if all((arm, model, q) in runs for arm in arms)]
        for is_table in (False, True):
            mine = [q for q in done if (about[q]["task"] == "compare") == is_table]
            if not mine:
                continue
            verdict = {arm: {(g["id"], g["piece"]): g["verdict"] for g in grades
                             if (g["arm"], g["model"]) == (arm, model) and g["id"] in mine} for arm in arms}
            lines.append(f"\n{model}: {len(mine)} {'tables' if is_table else 'questions'} asked in every arm")
            lines += [told(arm, [runs[(arm, model, q)] for q in mine],
                           [(p.split(": ")[-1] or about[q]["kind"], v) for (q, p), v in verdict[arm].items()]) for arm in arms]
            for other in [arm for arm in arms if arm != "ours" and "ours" in arms and not is_table]:
                won = sum(v == "right" != verdict[other][k] for k, v in verdict["ours"].items())
                lost = sum(v == "right" != verdict["ours"][k] for k, v in verdict[other].items())
                chances[model, other] = by_chance(won, lost)
                both = [q for q in mine if all("tokens" in runs[(arm, model, q)] for arm in ("ours", other))]
                lines.append(f"  ours against {other}: right only in ours {won}, only there {lost}, p = {chances[model, other]:.4f}; "
                             + "; ".join("{} x{:.2f} ({:.2f} to {:.2f})".format(name, *share(
                                 [(cost(runs[(other, model, q)]), cost(runs[("ours", model, q)])) for q in both],
                                 [about[q]["file"] for q in both])) for name, cost in list(COSTS.items())[:3]))
    print("\n".join(lines))
    print("\nCorrected for all comparisons (Holm):", {" ".join(k): round(p, 4) for k, p in corrected(chances).items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["ask", "grade", "report"])
    parser.add_argument("library", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--arm", nargs="+", help="folders in LIBRARY: pdf markitdown ours")
    parser.add_argument("--model", default="claude-opus-5-6:low", help="who answers, or who grades")
    parser.add_argument("--pilot", action="store_true", help="only the questions that do not count")
    parser.add_argument("--at-once", type=int, default=4)
    options = parser.parse_args()
    questions = [q for q in json.loads((options.library / "questions.json").read_text("utf-8")) if q["pilot"] == options.pilot]
    if options.action == "ask":
        ask(options.library, options.out, questions, options.arm, options.model, options.at_once)
    elif options.action == "grade":
        grade(questions, options.out, options.model)
    else:
        report(questions, options.out)


if __name__ == "__main__":
    main()
