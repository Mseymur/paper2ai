"""A working day with a folder of papers: forty questions in one conversation, then "what did I ask you today?". The protocol is in PLAN-long-use.md.

    python evaluation/ask_long.py ask    PAPERS_DIR OUT --arm pdf ours-claude-sonnet-5-6-low mineru marker markitdown --model claude-haiku-5-5:low --run 1
    python evaluation/ask_long.py grade  PAPERS_DIR OUT
    python evaluation/ask_long.py report PAPERS_DIR OUT

PAPERS_DIR holds questions.json, pdf/ and out/ARM, the folder that the AI gets. It works in a copy that is thrown away, with a shell
and leave to read, but reaches neither the internet nor anything outside. macOS only (cp -c)."""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ask_library
import other_apps
from ask_library import GRADE, SPACE, VERDICTS, WORK, Limit, tools
from ask_papers import claude, listed, tokens
from library_questions import squeezed

BEGIN = """This folder is my library of scientific papers. I will ask you questions about them, one after the other. Answer from these papers only, not from memory.
Give numbers exactly as printed. If the papers do not tell, answer "not found". In `source` name the file, in `page` the page.""" + SPACE + "\n\n"
END = """Make a table of everything I asked you today, in the order I asked: my question in a few words, the value you found, the paper, the page. Write it as a Markdown table in `answer`."""
AT_END = """In one conversation somebody was asked the questions below, one after the other, and at the end wrote the table under them. Judge by meaning. `right`: the table has the question
and gives the right answer. `wrong`: it gives another answer. `none`: the table lacks the question, or says that nothing was found.

{questions}

# The table

{table}"""
NO_END = False           # set by --no-end
TEXT = {"type": "string"}
SCHEMA = {"type": "object", "properties": dict.fromkeys(("answer", "source", "page"), TEXT), "required": ["answer", "source", "page"], "additionalProperties": False}
VERDICT = {"enum": ["right", "wrong", "none"]}
ROWS = listed("verdicts", {"number": {"type": "integer"}, "verdict": VERDICT})
AGENT = "mineru-agent"   # the PDFs, with the library and the instructions MinerU offers to AI agents; needs --setup
JUDGE, TOGETHER, TRIES, LONGEST = "claude-opus-5-6:low", 6, 3, 900          # seconds for one question
AT_ONCE_BROKEN = 60          # seconds for all tries of a conversation
LIMIT = re.compile(r"(usage|weekly|session|hourly|5-hour|opus|sonnet|haiku) limit|hit your .{0,20}limit|rate.?limit|overloaded|out of .{0,12}usage|\b(?:429|529)\b", re.I)


def is_limit(words):
    return bool(LIMIT.search(words))


def command(model, setup):
    kind, _, effort = model.partition(":")
    return ["claude", "--print", "--restricted", "--safe-mode", "--strict-mcp-config", "--no-session-persistence", "--no-chrome", "--disable-slash-commands",
            "--permission-mode", "dontAsk", *tools(setup),
            "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(SCHEMA), "--model", kind, "--effort", effort]


def told(app, words):
    """One question to the open conversation, and what came back: (the result, the steps, tokens in the conversation at the end)."""
    app.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": words}}) + "\n")
    app.stdin.flush()
    steps, size, errors = [], 0, []
    for line in app.stdout:
        event = json.loads(line) if line.startswith("{") else {}
        if event.get("type") == "result":
            return {**event, "errors_seen": errors}, steps, size
        if event.get("type") == "user" and isinstance(event["message"].get("content"), list):          # what the tools gave back: refused and failed commands are kept
            errors += [str(p.get("content"))[:200] for p in event["message"]["content"] if isinstance(p, dict) and p.get("type") == "tool_result" and p.get("is_error")]
        if event.get("type") == "assistant":
            used = event["message"].get("usage", {})
            size = sum(used.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")) or size
            steps += [p["input"].get("command") or f"Read {p['input'].get('file_path')} {p['input'].get('pages', '')}".strip()
                      for p in event["message"]["content"] if p.get("type") == "tool_use" and p["name"] in ("Read", "Bash")]
    raise RuntimeError("the conversation broke off")


def talk(questions, folder, model, setup):
    """A whole conversation: what was answered to each question, and what it had taken until then."""
    with tempfile.TemporaryDirectory(prefix="library-") as place:
        copy, turns = Path(place) / "library", []
        subprocess.run(["cp", *["-c"] * (sys.platform == "darwin"), "-R", Path(folder).resolve(), copy], check=True)              # resolved: a link would be copied as a link, and the AI would write into the original
        (copy / WORK).mkdir()
        if other_apps.app_of(model):
            words = [*(q["question"] for q in questions), *([] if NO_END else [END])]
            return other_apps.converse([BEGIN + setup.get("begin", "") + "\n\n" + words[0], *words[1:]], copy, model, setup, SCHEMA, Limit)
        with subprocess.Popen(command(model, setup), cwd=copy, env={**os.environ, **setup.get("environment", {})}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as app:
            try:
                for n, words in enumerate([*(q["question"] for q in questions), *([] if NO_END else [END])]):
                    clock = threading.Timer(LONGEST, app.kill)
                    clock.start()
                    try:
                        reply, steps, size = told(app, (BEGIN + setup.get("begin", "") + "\n\n" if n == 0 else "") + words)
                    finally:
                        clock.cancel()
                    turns.append(noted(reply, steps, size))
            finally:
                app.kill()
    return turns


def noted(reply, steps, size):
    said, failed = reply.get("structured_output"), str(reply.get("result"))[:300]
    if not said and is_limit(failed):
        raise Limit(failed)
    if not said:                                              # a broken line, a sign-in: no answer, so the conversation is asked again
        raise RuntimeError(f"no answer: {failed}")
    return {**said, "seconds": reply["duration_ms"] / 1000, "tokens": tokens(reply)["read"],
            "written": tokens(reply)["written"], "dollars": reply["total_cost_usd"], "size": size, "steps": steps, "errors": reply.get("errors_seen", []), "used_so_far": reply.get("modelUsage", {}), "by": sorted(reply.get("modelUsage", {}))}


def grown(turns):
    """The app counts tokens and dollars from the start of the conversation: what each question added."""
    keys, before, out = ("tokens", "written", "dollars"), {}, []
    for turn in turns:
        out.append({**turn, **{k: turn[k] - before.get(k, 0) for k in keys if k in turn}})
        before = turn
    return out


def with_failures(conversation, failures):
    """Written after the last try, so that nobody takes a failure for an answer: the report counts it apart."""
    return [{"answer": "", "source": "", "page": "", "failed": failures[-1], "seconds": 0, "tokens": 0, "written": 0, "dollars": 0, "steps": []} for _ in conversation]


def ask(args, setup):
    """The arms take turns in random order, so that a slow hour of the service meets all of them."""
    global NO_END  # noqa: PLW0603
    NO_END = args.no_end
    folder, out, arms, model, run = args.papers, args.out, args.arm, args.model, args.run
    asked = json.loads((folder / "questions.json").read_text("utf-8"))
    about, mix, stopped = {q["id"]: q for q in asked["questions"]}, random.Random(run), []
    again = []
    out.mkdir(parents=True, exist_ok=True)

    def one(job):
        number, arm = job
        begun = time.monotonic()
        target, failures = out / f"{arm} {model.replace(':', '-')} run {run} talk {number}.json", []
        while not target.exists() and not stopped and len(failures) < TRIES:
            try:
                turns = talk([about[i] for i in asked["conversations"][number]], folder / ("pdf" if arm in ("pdf", AGENT) else f"out/{arm}"), model, setup)
            except Limit as error:
                return stopped.append(str(error))
            except (RuntimeError, OSError, json.JSONDecodeError, subprocess.SubprocessError) as error:
                failures.append(f"{type(error).__name__}: {error}"[:300])
                continue
            value = {"arm": arm, "model": model, "run": run, "talk": number, "ids": asked["conversations"][number], "failures": failures, "turns": grown(turns)}
            target.write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")
            print(target.stem, f"{sum(t['seconds'] for t in turns):.0f} s, ${turns[-1]['dollars']:.2f}, {turns[-1]['size']:,} tokens at the end", flush=True)
        if len(failures) == TRIES and time.monotonic() - begun < AT_ONCE_BROKEN:        # not the question is at fault but the app or the way: nothing is written, somebody looks
            return stopped.append(f"{target.stem} broke {TRIES} times at once: {failures[-1]}")
        if len(failures) == TRIES and not ask_library.broken(target, failures):
            return again.append(target.stem)
        if len(failures) == TRIES:
            conversation = asked["conversations"][number]
            target.write_text(json.dumps({"arm": arm, "model": model, "run": run, "talk": number, "ids": conversation, "failures": failures, "turns": with_failures(conversation, failures)}, ensure_ascii=False, indent=1), "utf-8")
            print("FAILED", target.stem, failures, flush=True)

    with ThreadPoolExecutor(args.at_once) as pool:
        list(pool.map(one, [(number, arm) for number in range(len(asked["conversations"]))[:args.only] for arm in mix.sample(arms, len(arms))]))
    if stopped:
        raise SystemExit(f"Stopped, run again later to go on: {stopped[0]}")
    if again:
        raise SystemExit(f"{len(again)} conversations got no answer, run again: {again[0]}")


def records(out):
    return [json.loads(p.read_text("utf-8")) for p in sorted(out.glob("* talk *.json"))]


def grade(folder, out):
    """Equal answers get one verdict, whoever gave them; the judge sees no names. What is judged already is kept."""
    questions = json.loads((folder / "questions.json").read_text("utf-8"))["questions"]
    path = out / "grades.json"
    grades = json.loads(path.read_text("utf-8")) if path.exists() else {"answers": {}, "ends": {}}
    given = defaultdict(set)
    for r in records(out):
        for name, turn in zip(r["ids"], r["turns"]):
            given[name].add(turn["answer"])
    waiting = [(q, sorted(given[q["id"]] - grades["answers"].get(q["id"], {}).keys())) for q in questions]
    waiting = [(q, random.Random(0).sample(some, len(some))) for q, some in waiting if some]

    def answers(few):
        shown = "\n\n".join(f"## Question {n}\n{q['question']}\nRight answer: {q['answer']}\nAccept: {q['accept']}\n" + "\n".join(
            f"Given {i}: {a}" for i, a in enumerate(some, 1)) for n, (q, some) in enumerate(few, 1))
        said = claude(GRADE.format(questions=shown), VERDICTS, JUDGE)["structured_output"]["verdicts"]
        verdict = {(v["id"].split()[-1], v["given"].split()[-1]): v["verdict"] for v in said}
        return {q["id"]: {a: verdict[str(n), str(i)] for i, a in enumerate(some, 1)} for n, (q, some) in enumerate(few, 1)}

    def end(record):
        about = {q["id"]: q for q in questions}
        shown = "\n\n".join(f"{n}. {about[i]['question']}\nRight answer: {about[i]['answer']}\nAccept: {about[i]['accept']}" for n, i in enumerate(record["ids"], 1))
        said = claude(AT_END.format(questions=shown, table=record["turns"][-1]["answer"]), ROWS, JUDGE)["structured_output"]["verdicts"]
        verdict = {v["number"]: v["verdict"] for v in said}
        return name_of(record), {i: verdict[n] for n, i in enumerate(record["ids"], 1)}           # a missing verdict must fail loudly

    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(answers, [waiting[i:i + TOGETHER] for i in range(0, len(waiting), TOGETHER)]):
            for name, verdicts in found.items():
                grades["answers"][name] = {**grades["answers"].get(name, {}), **verdicts}
        grades["ends"] |= dict(pool.map(end, [r for r in records(out) if name_of(r) not in grades["ends"]]))
    path.write_text(json.dumps(grades, ensure_ascii=False, indent=1), "utf-8")


def name_of(record):
    return f"{record['arm']} {record['model']} {record['run']} {record['talk']}"


def by_letter(key, answer):
    """Does the value itself stand in the answer? No AI, and strict."""
    value = re.search(r"[-−–]?\d[\d.,]*", key)
    if value and len(squeezed(key)) - len(squeezed(value[0])) < 4:
        wanted = value[0].replace("−", "-").replace("–", "-").rstrip(".,")
        return bool(re.search(rf"(?<![\d.\-]){re.escape(wanted)}(?![\d]|\.\d)", answer.replace("−", "-").replace("–", "-")))
    return squeezed(key) in squeezed(answer)


def break_even(start, ours, other):
    """After how many questions is what the conversion took paid back? Beyond the last question at the mean pace; None is never."""
    mine, theirs = start, 0
    for n, (a, b) in enumerate(zip(ours, other), 1):
        mine, theirs = mine + a, theirs + b
        if mine <= theirs:
            return n
    saved = (sum(other) - sum(ours)) / len(ours)
    return round(start / saved) if saved > 0 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["ask", "grade", "report"])
    parser.add_argument("papers", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--arm", nargs="+")
    parser.add_argument("--model", default="claude-haiku-5-5:low")
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--at-once", type=int, default=5)
    parser.add_argument("--only", type=int, help="so many conversations, for a pilot")
    parser.add_argument("--no-end", action="store_true", help="leave out the last request for a table of everything asked, which the big test does not grade")
    parser.add_argument("--setup", type=Path, help='a program the AI may use: {"instructions": FILE, "environment": {...}, "sockets": [...], "read": [FOLDER]}')
    args = parser.parse_args()
    if args.action == "ask":
        ask(args, json.loads(args.setup.read_text("utf-8")) if args.setup else {})
    elif args.action == "grade":
        grade(args.papers, args.out)
    else:
        from long_use_report import report
        print(report(args.papers, args.out))


if __name__ == "__main__":
    main()
