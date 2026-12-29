"""The AI apps are replaced by small scripts that behave like them."""
import json
import os
import stat
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from conftest import FakeReader

from paper2ai import apps, layout, prompts, reader, readers, servers, trial

SCHEMA = {"type": "object", "required": ["html"], "properties": {"html": {"type": "string"}}}


pytestmark = pytest.mark.skipif(os.name == "nt", reason="the pretend apps are shell scripts")


@pytest.fixture
def app(tmp_path, monkeypatch):
    """Install a pretend app: `app("claude", "print(...)")`."""
    folder = tmp_path / "bin"
    folder.mkdir()
    monkeypatch.setenv("PATH", str(folder))
    monkeypatch.setenv("HOME", str(tmp_path))

    def install(name, body):
        script, path = folder / f"{name}.py", folder / name
        script.write_text(f"import json, os, sys, time\nquestion = sys.stdin.read()\n{body}\n")
        path.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return install


def test_an_app_lying_in_the_current_folder_is_not_started(app, tmp_path, monkeypatch):
    app("claude", "")
    monkeypatch.chdir(tmp_path / "bin")
    assert apps.Claude.find()
    monkeypatch.setenv("PATH", ".")                                   # Windows looks there first, whatever the path says
    assert apps.Claude.find() is None
    monkeypatch.setenv("PATH", f".{os.pathsep}{tmp_path / 'bin'}")    # the installed one is still found behind it
    assert apps.Claude.find() == str(tmp_path / "bin" / "claude")


CODEX = """open(sys.argv[sys.argv.index("--output-last-message") + 1], "w").write(json.dumps({"html": question}))"""
CLAUDE = """print(json.dumps({"structured_output": {"html": question.split(chr(10))[0]}}))"""
AGY = """
print("starting")
print(json.dumps({"event": "init"}))
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "structured_output": {"html": json.loads(question)["message"]["content"][:4]}}}))
"""


@pytest.mark.parametrize(("name", "body"), [("codex", CODEX), ("claude", CLAUDE), ("agy", AGY)])
def test_each_app_is_asked_and_its_answer_kept(app, picture, name, body):
    app(name, body)
    reader = readers.choose("auto")
    assert reader.name == name and readers.installed() == [name]
    assert reader.ask("copy", picture, SCHEMA) == {"html": "copy"} == reader.ask("copy", picture, SCHEMA)
    assert reader.calls == 1


def test_apps_get_the_picture_but_no_keys(app, picture, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    app("claude", """print(json.dumps({"structured_output": {"html": str([os.path.exists("picture.png"), os.environ.get("OPENAI_API_KEY")])}}))""")
    assert readers.choose("claude").ask("x", picture, SCHEMA)["html"] == "[True, None]"


@pytest.mark.parametrize(("output", "message", "calls"), [
    ("You've hit your usage limit", "usage limit", 1), ("Please log in", "not signed in", 1), ("unknown option --x", "too old", 1),
    ("model is not supported", "cannot use this model", 1), ("resembles existing copyrighted works", "declined", 2),
    ("something odd", "could not answer", 4)])
def test_failures_are_explained_and_only_passing_ones_are_repeated(app, picture, output, message, calls):
    app("claude", f"print({output!r}, file=sys.stderr); sys.exit(1)")
    reader = readers.choose("claude")
    for _ in range(2):
        with pytest.raises(readers.ReaderError, match=message):
            reader.ask("x", picture, SCHEMA)
    assert reader.calls == calls


@pytest.mark.parametrize("body", ["print('no json')", "print(json.dumps({'is_error': True, 'result': 'x'}))",
                                  "print(json.dumps({'structured_output': {'other': 1}}))"])
def test_unreadable_answers_are_errors_not_results(app, picture, body):
    app("claude", body)
    with pytest.raises(readers.ReaderError):
        readers.choose("claude").ask("x", picture, SCHEMA)


def test_codex_tells_what_it_took(app, picture):
    app("codex", CODEX + """\nprint(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 900, "output_tokens": 30}}))""")
    codex = readers.choose("codex", "gpt-6.1-terra")
    codex.ask("Read it.", picture, SCHEMA)
    used = codex.used["gpt-6.1-terra"]
    assert used.pop("seconds") >= 0 and used == {"answers": 1, "input": 900, "output": 30}


def test_agy_and_codex_without_an_answer(app, picture):
    app("agy", "print(json.dumps({'event': 'result', 'result': {'status': 'ERROR', 'error': 'quota exceeded'}}))")
    app("codex", "print('usage limit reached')")
    for name in ("agy", "codex"):
        with pytest.raises(readers.ReaderError, match="usage limit") as caught:
            readers.choose(name).ask("x", picture, SCHEMA)
        assert caught.value.stop


def test_a_running_app_is_stopped_on_cancel_and_on_timeout(app, picture, monkeypatch):
    app("claude", "time.sleep(60)")
    cancel = threading.Event()
    threading.Timer(0.3, cancel.set).start()
    with pytest.raises(readers.Cancelled):
        readers.choose("claude", cancel=cancel).ask("x", picture, SCHEMA)
    with pytest.raises(readers.Cancelled):
        readers.choose("claude", cancel=cancel).ask("x", picture, SCHEMA)
    monkeypatch.setattr(apps, "TIMEOUT", 0.3)
    with pytest.raises(readers.ReaderError, match="longer than"):
        readers.choose("claude").ask("x", picture, SCHEMA)


def test_a_long_question_to_an_app_that_does_not_listen_can_be_stopped(app, picture, monkeypatch):
    app("claude", "time.sleep(60)")
    monkeypatch.setattr(apps, "TIMEOUT", 0.3)
    start = time.monotonic()
    with pytest.raises(readers.ReaderError, match="longer than"):
        readers.choose("claude").ask("x" * 5_000_000, picture, SCHEMA)
    assert time.monotonic() - start < 8


def test_choosing(app):
    assert readers.choose("none") is None
    for name in ("auto", "unknown"):
        with pytest.raises(readers.ReaderError):
            readers.choose(name)
    for url, model in (("ftp://x", "m"), ("http://x", "")):
        with pytest.raises(readers.ReaderError):
            readers.choose("auto", model, url)


@pytest.fixture
def server():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            seen.append((self.headers.get("Authorization"), {}, self.path))
            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            seen.append((self.headers.get("Authorization"), json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
                         self.path))
            self.send_response({"bad": 429, "moved": 302, "unknown": 404}.get(seen[-1][1]["model"], 200))
            self.send_header("Location", "/elsewhere")
            self.end_headers()
            reply = {"choices": [{"message": {"content": "```json\n{\"html\": \"hi\"}\n```"},
                                  "finish_reason": "length" if seen[-1][1]["model"] == "endless" else "stop"}]}
            self.wfile.write(json.dumps(reply).encode())
    web = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{web.server_port}/v1", seen
    web.shutdown()
    web.server_close()


def test_a_server_is_asked_the_openai_way(server, picture, monkeypatch):
    url, seen = server
    monkeypatch.setenv("PAPER2AI_API_KEY", "key")
    assert readers.choose("auto", "good", url).ask("x", picture, SCHEMA) == {"html": "hi"}
    key, body, _ = seen[0]
    assert key == "Bearer key" and body["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    with pytest.raises(readers.ReaderError, match="usage limit"):
        readers.choose("auto", "bad", url).ask("x", picture, SCHEMA)
    with pytest.raises(readers.ReaderError, match="did not answer"):
        readers.choose("auto", "good", "http://127.0.0.1:9/v1").ask("x", picture, SCHEMA)


def test_the_kept_answers_belong_to_one_question(app, picture):
    app("claude", CLAUDE)
    reader = readers.choose("claude")
    assert reader.ask("one", picture, SCHEMA) != reader.ask("two", picture, SCHEMA)
    assert len(list((layout.cache_dir() / "replies").glob("*.json"))) == 2
    assert os.listdir(layout.cache_dir() / "replies")


@pytest.mark.parametrize("excuse", ["I cannot complete the transcription of this document because of content filters.",
                                    "I'm sorry, but I can't assist with that.", "Unable to read the picture.",
                                    "I cannot copy this page into Markdown because my response attempts were blocked."])
def test_an_excuse_is_never_taken_for_the_text_of_a_page(app, picture, excuse):
    app("claude", f"print(json.dumps({{'structured_output': {{'html': {excuse!r}}}}}))")
    with pytest.raises(readers.ReaderError, match="declined"):
        readers.choose("claude").ask("x", picture, SCHEMA)


def test_a_page_that_begins_like_an_excuse_is_kept(app, picture):
    page = "I cannot read this letter again without thinking of the summer we met. " * 8
    app("claude", f"print(json.dumps({{'structured_output': {{'html': {page!r}}}}}))")
    assert readers.choose("claude").ask("x", picture, SCHEMA)["html"] == page


@pytest.mark.parametrize("answer", [{"html": None, "notes": ""}, {"html": 5, "notes": ""}, {"html": "<table></table>"},
                                    {"html": "", "notes": ""}])
def test_an_empty_answer_or_one_of_the_wrong_shape_is_an_error_and_not_kept(picture, answer):
    good = {"html": "x", "notes": ""}
    reader = FakeReader(html=[answer, answer, good])
    with pytest.raises(readers.ReaderError, match="shape|empty"):
        reader.ask("q", picture, prompts.TABLE_SCHEMA)
    assert reader.ask("q", picture, prompts.TABLE_SCHEMA) == good


def test_a_blank_page_may_be_answered_with_nothing(picture):
    assert FakeReader(markdown=[{"markdown": ""}]).ask("q", picture, prompts.PAGE_SCHEMA) == {"markdown": ""}


def test_a_doubt_named_by_the_ai_is_not_an_excuse():
    reply = {"kind": "chart", "summary": "B is higher.", "unreadable": "Unable to read the smallest labels of the document axis."}
    assert readers.Reader()._without_refusal(reply) == reply


def test_words_of_the_paper_in_an_error_do_not_mislead():
    assert not reader.explain("codex", "Study of user authentication and rate limits" + " x" * 2000 + " stream disconnected").stop


def test_nothing_is_sent_when_nothing_was_asked_for():
    with pytest.raises(readers.ReaderError, match="none"):
        readers.choose("none", "m", "http://localhost:1/v1")


def test_a_local_server_is_never_asked_through_a_proxy(server, picture, monkeypatch):
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:9")
    monkeypatch.delenv("no_proxy", raising=False)
    assert readers.Server(server[0], "good").ask("q", picture, SCHEMA) == {"html": "hi"}


def test_the_key_never_follows_a_redirect(server, picture):
    url, seen = server
    with pytest.raises(readers.ReaderError):
        readers.Server(url, "moved").ask("q", picture, SCHEMA)
    assert {path for _, _, path in seen} == {"/v1/chat/completions"}


@pytest.mark.parametrize(("model", "message", "stop"), [("unknown", "does not know", True), ("endless", "too long", False)])
def test_a_server_that_cannot_answer_is_asked_once(server, picture, model, message, stop):
    url, seen = server
    with pytest.raises(readers.ReaderError, match=message) as error:
        readers.Server(url, model).ask("q", picture, SCHEMA)
    assert error.value.stop is stop and len(seen) == 1


def test_a_server_on_this_computer_gets_few_requests_at_once():
    assert readers.Server("http://localhost:1/v1", "m").at_once < readers.Server("https://example.com/v1", "m").at_once


OPENED = """
print(json.dumps({"event": "step_update", "step_update": {"tool_name": "read_file", "state": "DONE",
                                                          "tool_info": {"parameters": {"Path": %s}}}}))
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "structured_output": {"html": "a"}}}))
"""


def test_an_answer_is_thrown_away_when_the_app_opened_another_file(app, picture):
    app("agy", OPENED % 'os.path.join(os.getcwd(), "picture.png")')
    assert readers.choose("agy").ask("x", picture, SCHEMA) == {"html": "a"}
    for path in ('"/etc/hosts"', '"../picture.png"', '""'):
        app("agy", OPENED % path)
        with pytest.raises(readers.ReaderError, match="something else"):
            readers.choose("agy").ask(path, picture, SCHEMA)


def test_the_model_and_effort_reach_the_app_and_the_report(app, picture):
    app("claude", """asked = sys.argv[sys.argv.index("--model") + 1] + " " + sys.argv[sys.argv.index("--effort") + 1]
print(json.dumps({"structured_output": {"html": asked}, "usage": {"input_tokens": 5, "cache_read_input_tokens": 7, "output_tokens": 3},
                  "modelUsage": {"claude-small": {"outputTokens": 1}, "claude-opus-9": {"outputTokens": 3}}}))""")
    chosen = readers.choose("claude", "opus:medium")
    for _ in range(2):                                    # the second answer is a kept one and counts the same
        assert chosen.ask("x", picture, SCHEMA) == {"html": "opus medium"}
    used = chosen.used["claude-opus-9"]
    assert chosen.calls == 1 and used.pop("seconds") >= 0 and used == {"answers": 2, "input": 24, "output": 6}
    assert readers.choose("claude", "haiku").ask("x", picture, SCHEMA) == {"html": "haiku low"}


@pytest.mark.parametrize("model", ["--dangerous", "a b", "", "x" * 200])
def test_a_model_name_can_never_be_an_option(model):
    if model:
        with pytest.raises(readers.ReaderError, match="not the name"):
            readers.choose("claude", model)
    else:
        assert readers.choose("claude").model == apps.Claude.recommended


def test_signed_out_and_missing_apps_come_with_the_next_step(app, monkeypatch):
    monkeypatch.setattr(servers, "LOCAL", ())
    app("agy", 'print("gemini-9\\tGemini 9\\ngemini-helium-low\\tHelium\\nx-orchestrator\\tO") if sys.argv[1] == "models" else None')
    app("claude", "sys.exit(1)")
    agy, claude, codex, *companies = readers.offers()
    assert {offer["state"] for offer in companies} == {"no key"}
    assert agy["state"] == "ready" and [m["id"] for m in agy["models"]] == ["gemini-helium-low", "gemini-9"]
    assert claude["state"] == "signed out" and claude["command"] == "claude auth login" and not claude["models"]
    assert codex["state"] == "not installed" and codex["page"].startswith("https://")


def test_a_failed_sign_in_check_during_a_paper_names_the_command(app, picture):
    app("agy", 'print("Error: not logged in"); sys.exit(1)')
    with pytest.raises(readers.ReaderError, match="Run `agy login`") as caught:
        readers.choose("agy").ask("x", picture, SCHEMA)
    assert caught.value.stop


@pytest.mark.parametrize(("replies", "models", "blind"), [
    ({"/api/tags": {"models": [{"name": "sees"}, {"name": "blind"}]}, "/api/show": {"capabilities": ["completion", "vision"]}}, ["sees"], 1),
    ({"/api/v1/models": {"models": [{"key": "sees", "type": "llm", "capabilities": {"vision": True}}, {"key": "b", "type": "llm"},
                                    {"key": "e", "type": "embedding"}]}}, ["sees"], 1),
    ({"/v1/models": {"data": [{"id": "sees"}]}, "/props": {"modalities": {"vision": True}}}, ["sees"], 0),
    ({"/v1/models": ["strange"]}, [], 0)])
def test_models_on_this_computer_are_found_with_their_eyes(monkeypatch, replies, models, blind):
    def get(url, body=None):
        reply = replies.get(url.removeprefix("http://127.0.0.1:1"))
        return {"capabilities": ["completion"]} if body == {"model": "blind"} else reply if isinstance(reply, dict) else None

    monkeypatch.setattr(servers, "_get", get)
    monkeypatch.setattr(servers, "LOCAL", tuple((name, 1, ask) for name, _, ask in servers.LOCAL))
    found = servers.local()
    assert [(s["models"], s["blind"], s["url"]) for s in found] == ([(models, blind, "http://127.0.0.1:1/v1")] if models else [])


def test_strange_answers_on_a_local_port_are_nothing(server):
    root = server[0].removesuffix("/v1")
    assert servers._get(f"{root}/api/tags") is None and servers._get("http://127.0.0.1:9/x") is None


def test_the_trial_tells_good_from_bad():
    drawn, words, values = trial.table(1)
    rows = [[w.text for w in words[11 + 9 * r:11 + 9 * (r + 1)]] for r in range(trial.ROWS)]
    head = "<tr><th rowspan=2>Group</th><th colspan=4>Before</th><th colspan=4>After</th></tr><tr>" + "".join(
        f"<th>{w.text}</th>" for w in words[3:11]) + "</tr>"
    html = f"<table>{head}{''.join('<tr>' + ''.join(f'<td>{v}</td>' for v in row) + '</tr>' for row in rows)}</table>"
    assert values == 112 and drawn.width > 900
    from unittest.mock import patch
    with patch.object(trial, "table", lambda: (drawn, words, values)):
        assert trial.run(FakeReader(html=[{"html": html, "notes": ""}]))["state"] == "good"
        wrong = html.replace(rows[0][1], "77.77", 1).replace(rows[1][1], "66.66", 1)
        assert trial.run(FakeReader(html=[{"html": wrong, "notes": ""}] * 2))["state"] == "weak"
        assert trial.run(FakeReader(html=[readers.ReaderError("no quota", stop=True)]))["message"].endswith("(no quota).")


@pytest.mark.parametrize("said", ["You've hit your 5-hour limit · resets 12:10pm", "You've hit your weekly limit", "You've hit your limit"])
def test_a_reached_limit_stops_the_run_and_is_not_taken_for_a_refusal(said):
    output = json.dumps({"subagent_stats": {"refused": {}}, "result": said})          # the word "refused" stands in every reply
    assert reader.explain("claude", output).stop
