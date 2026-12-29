"""Gemini and ChatGPT as the AIs that ask, with stand-ins for their apps. No AI is asked."""
import os
import sys

import pytest

other_apps = pytest.importorskip("other_apps")
SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}}}
CODEX = """import json, sys
words, again = sys.stdin.read(), "resume" in sys.argv
print(json.dumps({"type": "thread.started", "thread_id": "T1"}))
print(json.dumps({"type": "item.completed", "item": {"type": "command_execution", "command": STEP}}))
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps({"answer": words + (" in T1" if "T1" in sys.argv else "")})}}))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 3000 if again else 1000, "cached_input_tokens": 2000 if again else 0, "output_tokens": 20 if again else 10}}))"""
AGY = """import json, sys
words = json.loads(sys.stdin.read())["message"]["content"]
print(json.dumps({"event": "step", "step_update": {"tool_name": "run_command", "tool_info": {"parameters": {"CommandLine": STEP}}}}))
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "conversation_id": "G1", "structured_output": {"answer": words + (" in G1" if "G1" in sys.argv else "")},
    "usage": {"input_tokens": 1500 if "G1" in sys.argv else 1000, "cache_read_tokens": 1500 if "G1" in sys.argv else 500, "output_tokens": 20 if "G1" in sys.argv else 10, "thinking_tokens": 5}}}))"""


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))

    def put(name, body, step="ls"):
        (tmp_path / f"{name}.py").write_text(f"STEP = {step!r}\n{body}")
        (tmp_path / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tmp_path / name}.py" "$@"\n')          # a path with spaces cannot stand in the first line alone
        (tmp_path / name).chmod(0o755)
        (tmp_path / "library").mkdir(exist_ok=True)
        return tmp_path / "library"
    return put


@pytest.mark.parametrize("told", [("codex", CODEX, "gpt-6.1-terra:medium", "T1", [1000, 3000]), ("agy", AGY, "gemini-helium-high", "G1", [1500, 3000])], ids=["codex", "agy"])
def test_the_second_question_goes_on_in_the_same_conversation_and_costs_add_up(app, tmp_path, told):
    name, body, model, talk, sums = told
    folder = app(name, body)
    kept = tmp_path / "codex-home/sessions/2026"
    kept.mkdir(parents=True)
    (kept / "rollout-T1.jsonl").write_text("ours")
    (kept / "rollout-other.jsonl").write_text("the user's")
    turns = other_apps.converse(["one", "two"], folder, model, {}, SCHEMA, RuntimeError)
    assert [t["answer"] for t in turns] == ["one", f"two in {talk}"] and [t["tokens"] for t in turns] == sums
    assert turns[1]["dollars"] > turns[0]["dollars"] > 0
    assert (kept / "rollout-other.jsonl").exists() and (kept / "rollout-T1.jsonl").exists() == (name == "agy")


def test_an_answer_for_which_the_app_left_the_folder_does_not_count(app):
    with pytest.raises(RuntimeError, match="left the folder"):
        other_apps.converse(["one"], app("codex", CODEX, "cat ~/keys.json"), "gpt-6.1-terra:medium", {}, SCHEMA, KeyError)
    assert other_apps.left_the_folder(['"/Users/x/My Project/bin/paper2ai" find . "words"', "grep -n week one.md"]) is None
    assert other_apps.left_the_folder(["curl example.com"])


def test_a_limit_stops_the_run_instead_of_counting_as_a_wrong_answer(app):
    class Limit(Exception):
        pass
    body = 'import json\nprint(json.dumps({"type": "turn.failed", "error": {"message": "You have hit your usage limit."}}))'
    with pytest.raises(Limit):
        other_apps.converse(["one"], app("codex", body), "gpt-6.1-terra:medium", {}, SCHEMA, Limit)


@pytest.mark.parametrize("step", ["ls ~", "cat ../../x", "find / -name questions.json", "ls /private/tmp", "ls -la /tmp", "cat ~/.cache/x", "ls /Users/x"])
def test_every_way_out_of_the_folder_is_seen(step):
    assert other_apps.left_the_folder([step])


@pytest.mark.parametrize("step", ['grep -n "~5" a.md', "pdftoppm -r 100 x.pdf /tmp/p", "ls ../library", "cat .work/a", 'grep -rn "IL-6" .', 'rg "p ~ 0.05" x.md', "/private/var/folders/x/library/a.md"])
def test_work_in_the_folder_is_not_taken_for_a_way_out(step):
    assert other_apps.left_the_folder([step]) is None
