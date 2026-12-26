"""Does an AI answer better from our file than from the PDF itself? The protocol is in PLAN.md, question 4.

    python evaluation/ask_papers.py ask    QUESTIONS.json FOLDER OUT --kind pdf --model claude-sonnet-5-6:low
    python evaluation/ask_papers.py grade  QUESTIONS.json KEY.json OUT --model claude-opus-5-6:low
    python evaluation/ask_papers.py report QUESTIONS.json OUT

Give each kind its own --label when two folders hold the same kind (two versions of our file, or the same run repeated).

QUESTIONS is [{"id", "paper", "kind", "question"}], KEY is [{"id", "answer", "accept"}]. FOLDER holds one file per paper; --kind
is its ending. The Claude app opens it with its own Read tool; nothing else differs between the kinds. The grader sees all
answers to a question in random order and is not told where they come from.
"""
import argparse
import collections
import json
import random
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ASK = """The file ./{name} is a scientific paper. Answer the questions below from this file only, not from memory. Look up every
answer in the file. Give numbers exactly as the paper gives them. If the file does not tell, answer "not in the file".

{questions}"""
GRADE = """Below are questions about scientific papers, each with the right answer, what to accept, and several given answers.
Judge every given answer by its meaning: it is right when it says what the right answer says, however it is worded, and wrong
when a value, sign, name or direction differs, when a required part is missing, or when it says it does not know.

{questions}"""


def listed(name, properties):
    item = {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
    return {"type": "object", "properties": {name: {"type": "array", "items": item}}, "required": [name],
            "additionalProperties": False}


ANSWERS = listed("answers", {"id": {"type": "integer"}, "answer": {"type": "string"}})
VERDICTS = listed("verdicts", {"id": {"type": "integer"}, "letter": {"type": "string"}, "right": {"type": "boolean"}})


def claude(prompt, schema, model, file=None, folder=None):
    """The app's reply. It may read `file`, or what is in `folder`, and nothing else."""
    kind, _, effort = model.partition(":")
    with tempfile.TemporaryDirectory(prefix="ask-") as empty:
        tools = ["--tools", ""] if not folder else ["--tools", "Read", "--allowedTools", "Read(./**)"]
        if file:
            shutil.copy(file, Path(empty) / f"paper{file.suffix}")
            tools = ["--tools", "Read", "--allowedTools", f"Read(./paper{file.suffix})"]
        done = subprocess.run(
            ["claude", "--print", "--restricted", "--safe-mode", "--strict-mcp-config", "--no-session-persistence",
             "--no-chrome", "--disable-slash-commands", "--permission-mode", "dontAsk", "--permission-prompts", "none", *tools,
             "--output-format", "json", "--json-schema", json.dumps(schema), "--model", kind, "--effort", effort or "low"],
            input=prompt, cwd=folder or empty, capture_output=True, text=True, timeout=900, check=False)
    reply = json.loads(done.stdout)
    if done.returncode or reply.get("is_error") or not reply.get("structured_output"):
        raise RuntimeError(f"no answer: {str(reply.get('result'))[:300]}")
    return reply


def tokens(reply):
    """All tokens the model was sent in all its steps together, kept ones included, and all it wrote."""
    used = reply.get("modelUsage", {}).values()
    return {"read": sum(u.get(k, 0) for u in used for k in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")),
            "written": sum(u.get("outputTokens", 0) for u in used)}


def ask(questions, folder, out, kind, model, label):
    """One request per paper with all its questions; a record that exists is kept."""
    def one(paper):
        target = out / f"{label} {model.replace(':', '-')} {paper}.json"
        if target.exists():
            return
        mine = "\n".join(f"{q['id']}. {q['question']}" for q in questions if q["paper"] == paper)
        reply = claude(ASK.format(name=f"paper.{kind}", questions=mine), ANSWERS, model, folder / f"{paper}.{kind}")
        out.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({
            "kind": label, "model": model, "paper": paper, "answers": reply["structured_output"]["answers"],
            "answered_by": list(reply.get("modelUsage", {})), "tokens": tokens(reply), "dollars": reply.get("total_cost_usd"),
            "turns": reply.get("num_turns"), "seconds": round(reply.get("duration_ms", 0) / 1000)}, ensure_ascii=False, indent=1),
            "utf-8")

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, sorted({q["paper"] for q in questions})))


def records(out):
    return [json.loads(p.read_text("utf-8")) for p in sorted(out.glob("*.json")) if p.name != "grades.json"]


def shuffled(runs, questions):
    """{question id: [(letter, run, answer)]} in an order that tells nothing about the source."""
    given, mix = collections.defaultdict(list), random.Random(7)
    for run in runs:
        found = {a["id"]: a["answer"] for a in run["answers"]}
        for question in questions:
            if question["paper"] == run["paper"]:
                given[question["id"]].append((f"{run['kind']} {run['model']}", found.get(question["id"], "no answer")))
    return {key: [(chr(65 + i), *pair) for i, pair in enumerate(mix.sample(pairs, len(pairs)))] for key, pairs in given.items()}


def grade(questions, key, out, model):
    given, right = shuffled(records(out), questions), {k["id"]: k for k in key}

    def one(paper):
        parts = []
        for q in (q for q in questions if q["paper"] == paper):
            k = right[q["id"]]
            parts.append(f"## Question {q['id']}\n{q['question']}\nRight answer: {k['answer']}\nAccept: {k['accept']}\n"
                         + "\n".join(f"Given {letter}: {answer}" for letter, _, answer in given[q["id"]]))
        reply = claude(GRADE.format(questions="\n\n".join(parts)), VERDICTS, model)
        return {(v["id"], v["letter"].strip()[-1]): v["right"] for v in reply["structured_output"]["verdicts"]}

    verdicts = {}
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(one, sorted({q["paper"] for q in questions})):
            verdicts.update(found)
    grades = [{"id": key, "run": run, "answer": answer, "right": verdicts[key, letter]}      # a missing verdict must fail loudly
              for key, answers in given.items() for letter, run, answer in answers]
    (out / "grades.json").write_text(json.dumps(grades, ensure_ascii=False, indent=1), "utf-8")


def report(questions, out):
    kinds, grades = {q["id"]: q["kind"] for q in questions}, json.loads((out / "grades.json").read_text("utf-8"))
    groups, table = sorted(set(kinds.values())), collections.defaultdict(collections.Counter)
    for g in grades:
        table[g["run"]][kinds[g["id"]]] += g["right"]
    papers = {q["paper"] for q in questions}
    done = collections.defaultdict(set)
    for r in records(out):
        done[f"{r['kind']} {r['model']}"].add(r["paper"])
    if gaps := {run: sorted(papers - had) for run, had in done.items() if papers - had}:
        raise SystemExit(f"These runs lack papers, so their sums would mislead: {gaps}")
    heads = [f"{kind}, {sum(k == kind for k in kinds.values())}" for kind in groups]
    print("| Read from, by |", " | ".join(heads), f"| all, {len(kinds)} | dollars | tokens read | steps |")
    print("|" + "---|" * (len(groups) + 5))
    for run, counts in sorted(table.items()):
        mine = [r for r in records(out) if f"{r['kind']} {r['model']}" == run]
        cost, steps = (sum(r.get(key) or 0 for r in mine) for key in ("dollars", "turns"))
        read = sum(r.get("tokens", {}).get("read", 0) for r in mine)
        right = " | ".join(str(counts[k]) for k in groups)
        print(f"| {run} | {right} | {sum(counts.values())} | {cost:.2f} | {read:,} | {steps} |")
    for g in sorted(grades, key=lambda g: g["id"]):
        if not g["right"]:
            print(f"wrong: {g['id']} ({kinds[g['id']]}) {g['run']}: {g['answer'][:200]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["ask", "grade", "report"])
    parser.add_argument("questions", type=Path)
    parser.add_argument("paths", type=Path, nargs="+")
    parser.add_argument("--kind", choices=["pdf", "md", "txt", "html", "json"], default="md")
    parser.add_argument("--label", help="the name of this run in the report; the kind if left out")
    parser.add_argument("--model", default="claude-sonnet-5-6:low")
    options = parser.parse_args()
    asked = json.loads(options.questions.read_text("utf-8"))
    if options.action == "ask":
        ask(asked, *options.paths, options.kind, options.model, options.label or options.kind)
    elif options.action == "grade":
        grade(asked, json.loads(options.paths[0].read_text("utf-8")), options.paths[1], options.model)
    else:
        report(asked, options.paths[0])
