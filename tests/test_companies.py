"""Asking a company with a key of your own, with a pretend company on this computer."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

import pytest
from PIL import Image

from paper2ai import companies, keys, readers

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["html"], "properties": {"html": {"type": "string"}}}
SEES = {"image_input": {"supported": True}, "structured_outputs": {"supported": True},
        "effort": {"supported": True, "low": {"supported": True}, "high": {"supported": True}, "max": {"supported": False}}}
MODELS = {"data": [{"id": "claude-opus-5-6", "display_name": "Claude Opus 5.6", "capabilities": SEES},
                   {"id": "claude-sonnet-5-6", "display_name": "Claude Sonnet 5.6", "capabilities": SEES},
                   {"id": "claude-old", "display_name": "Old", "capabilities": SEES, "lifecycle": "deprecated"},
                   {"id": "claude-blind", "display_name": "Blind", "capabilities": {**SEES, "image_input": {"supported": False}}},
                   {"id": "models/gemini-helium"}, {"id": "gemini-helium-tts"}, {"id": "gpt-5"}, {"id": "gpt-4"}, {"id": "gpt-6-audio"}]}
CLAUDE = {"model": "claude-sonnet-5-6", "stop_reason": "end_turn", "usage": {"input_tokens": 5, "output_tokens": 2},
          "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": '{"html": "hi"}'}]}
OTHERS = {"model": "real", "choices": [{"message": {"content": '{"html": "hi"}'}}]}


@pytest.fixture
def company(monkeypatch):
    """Every company lives on this computer; `replies` are given out one after the other, the last one again and again."""
    seen, replies = [], [(200, CLAUDE)]

    class Web(BaseHTTPRequestHandler):
        def _reply(self, status, body):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            key = self.headers.get("x-api-key") or self.headers.get("Authorization", "")
            self._reply(*((200, MODELS) if "right" in key else (401, {"error": f"bad key {key}"})))

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, dict(self.headers), body))
            self._reply(*(replies.pop(0) if len(replies) > 1 else replies[0]))

        def log_message(self, *_):
            pass

    web = HTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=web.serve_forever, args=(0.01,), daemon=True).start()
    for one in companies.COMPANIES.values():
        monkeypatch.setattr(one, "url", f"http://127.0.0.1:{web.server_port}/v1")
        keys.keep(one.name, "right")
    yield seen, replies
    web.shutdown()
    web.server_close()


@pytest.fixture
def dot():
    return Image.new("RGB", (2, 2))


def test_claude_is_asked_its_own_way(company, dot):
    seen, _ = company
    reader = readers.choose("anthropic-key")
    assert reader.ask("What is it?", dot, SCHEMA) == {"html": "hi"}
    path, headers, body = seen[0]
    assert path == "/v1/messages" and headers["X-Api-Key"] == "right" and "Authorization" not in headers
    assert body["model"] == "claude-sonnet-5-6" and "temperature" not in body
    assert body["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}}
    assert reader.used == {"claude-sonnet-5-6": {"answers": 1, "input": 5, "output": 2, "seconds": pytest.approx(0, abs=1)}}


def test_the_others_are_asked_the_openai_way(company, dot):
    seen, replies = company
    replies[:] = [(200, OTHERS)]
    assert readers.choose("google-key", "gemini-4-carbon:high").ask("q", dot, SCHEMA) == {"html": "hi"}
    path, headers, body = seen[0]
    assert path == "/v1/chat/completions" and headers["Authorization"] == "Bearer right"
    assert (body["model"], body["reasoning_effort"]) == ("gemini-4-carbon", "high") and "temperature" not in body


def test_a_busy_company_is_asked_again(company, dot):
    seen, replies = company
    replies[:] = [(429, {"error": "rate limit"}), (529, {"error": "overloaded"}), (200, CLAUDE)]
    assert readers.choose("anthropic-key").ask("q", dot, SCHEMA) == {"html": "hi"} and len(seen) == 3


GOOGLE_MINUTE = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "You exceeded your current quota, please check your "
                 "plan and billing details. Please retry in 45.6s.",
                 "details": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"}]}}
GOOGLE_DAY = json.loads(json.dumps(GOOGLE_MINUTE).replace("PerMinute", "PerDay"))
OPENAI_SPENT = {"error": {"message": "You exceeded your current quota, please check your plan and billing details.",
                          "code": "insufficient_quota"}}


def test_a_limit_for_the_minute_is_waited_for(company, dot):
    seen, replies = company
    replies[:] = [(429, GOOGLE_MINUTE), (200, OTHERS)]
    assert readers.choose("google-key").ask("q", dot, SCHEMA) == {"html": "hi"} and len(seen) == 2


@pytest.mark.parametrize(("name", "model", "body", "message"), [
    ("google-key", "gemini-helium:low", GOOGLE_DAY, "for today"), ("openai-key", "gpt-5:low", OPENAI_SPENT, "no credit left")])
def test_a_limit_that_waiting_does_not_lift_is_said_at_once(company, dot, name, model, body, message):
    seen, replies = company
    replies[:] = [(429, body)]
    with pytest.raises(readers.ReaderError, match=message) as error:
        readers.choose(name, model).ask("q", dot, SCHEMA)
    assert error.value.stop and len(seen) == 1


def test_a_key_is_never_sent_on_to_another_address(company, monkeypatch):
    asked = []

    class Web(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.end_headers()

        def log_message(self, *_):
            pass
    web = HTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=web.serve_forever, args=(0.01,), daemon=True).start()
    monkeypatch.setattr(companies.Google, "url", f"http://127.0.0.1:{web.server_port}/v1")
    with pytest.raises(readers.ReaderError):
        companies.Google.models("right")
    web.shutdown()
    web.server_close()
    assert asked == ["/v1/models?limit=200"]


def test_stop_does_not_wait_for_an_answer(dot):
    go_on, stopped = threading.Event(), threading.Event()

    class Slow(BaseHTTPRequestHandler):
        def do_POST(self):
            threading.Timer(0.1, stopped.set).start()
            go_on.wait(20)

        def log_message(self, *_):
            pass
    web = ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    web.daemon_threads = True
    threading.Thread(target=web.serve_forever, args=(0.01,), daemon=True).start()
    start = time.monotonic()
    with pytest.raises(readers.Cancelled):
        readers.choose("auto", "m", f"http://127.0.0.1:{web.server_port}/v1", stopped).ask("q", dot, SCHEMA)
    assert time.monotonic() - start < 5
    go_on.set()
    web.shutdown()


def test_another_key_can_be_given_when_the_first_came_from_outside(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "from outside")
    keys.forget("google-key")
    assert keys.get("google-key", "GEMINI_API_KEY") == ""
    keys.keep("google-key", "new")
    assert keys.get("google-key", "GEMINI_API_KEY") == "new"


def test_a_key_store_that_breaks_is_like_none(monkeypatch):
    def broken(*_):
        raise RuntimeError("locked")
    for name in ("get_password", "set_password", "delete_password"):
        monkeypatch.setattr(keys.keyring, name, broken)
    assert keys.get("google-key") == "" and keys.keep("google-key", "k") is False and keys.get("google-key") == "k"
    keys.forget("google-key")
    assert keys.get("google-key") == ""


@pytest.mark.parametrize(("status", "body", "message", "stop"), [
    (401, {"error": "invalid x-api-key right"}, "did not accept this key", True),
    (400, {"error": "Your credit balance is too low"}, "no credit left", True),
    (404, {"error": "model"}, "does not offer the model claude-sonnet-5-6", True),
    (429, {"error": "rate limit"}, "too many requests", True),
    (429, {"error": {"message": "You have reached your API usage limits", "details": {"error_code": "enforced_spend_limit_reached"}}},
     "no credit left", True),
    (402, {"error": {"type": "billing_error"}}, "no credit left", True),
    (200, {**CLAUDE, "stop_reason": "refusal"}, "declined", False),
    (200, {**CLAUDE, "stop_reason": "max_tokens"}, "too long", False),
    (200, {**CLAUDE, "stop_reason": "schema_enforcement_failed"}, "no usable answer", False)])
def test_what_goes_wrong_is_said_without_the_key(company, dot, status, body, message, stop):
    company[1][:] = [(status, body)]
    with pytest.raises(readers.ReaderError, match=message) as error:
        readers.choose("anthropic-key").ask("q", dot, SCHEMA)
    assert error.value.stop is stop and "right" not in str(error.value)


def test_only_models_that_can_read_a_picture_are_offered(company):
    names = {name: [model for model, _ in one.models()] for name, one in companies.COMPANIES.items()}
    assert names["anthropic-key"] == ["claude-sonnet-5-6:low", "claude-opus-5-6:low", "claude-opus-5-6:high", "claude-sonnet-5-6:high"]
    assert names["google-key"] == ["gemini-helium:low", "gemini-helium:medium", "gemini-helium:high"]
    assert names["openai-key"] == ["gpt-5:low", "gpt-5:medium", "gpt-5:high"]
    assert companies.OpenAI.models()[0] == ("gpt-5:low", "GPT 5, low effort")


def test_the_page_learns_whether_a_key_works(company, monkeypatch):
    monkeypatch.setattr(readers, "APPS", {})
    monkeypatch.setattr(readers, "local", list)
    keys.keep("google-key", "wrong")
    keys.forget("openai-key")
    claude, google, openai = readers.offers()
    assert claude["state"] == "ready" and claude["models"][0]["base"] == "Claude Sonnet 5.6" and claude["models"][0]["effort"] == "low"
    assert google["state"] == "not working" and "did not accept" in google["why"] and "wrong" not in google["why"]
    assert openai["state"] == "no key"


def test_without_a_key_the_next_step_is_named():
    with pytest.raises(readers.ReaderError, match="GEMINI_API_KEY"):
        readers.choose("google-key")


@pytest.mark.parametrize("model", ["--x", "a b", "claude:fast"])
def test_strange_models_are_refused(company, model):
    with pytest.raises(readers.ReaderError):
        readers.choose("anthropic-key", model)


@pytest.mark.parametrize(("name", "title", "base", "effort", "note"), [
    ("claude-sonnet-5-6:low", "Claude Sonnet 5.6, low effort", "Claude Sonnet 5.6", "low", ""),
    ("haiku:low", "Claude Haiku, low effort: cheapest, weaker", "Claude Haiku", "low", "cheapest, weaker"),
    ("gemini-helium-xhigh", "Gemini Helium (Very High)", "Gemini Helium", "xhigh", ""),
    ("", "Codex's own choice", "Codex's own choice", "", ""), ("qwen3-vl:8b", "qwen3-vl:8b", "qwen3-vl:8b", "", "")])
def test_model_and_effort_are_told_apart(name, title, base, effort, note):
    parts = readers._parts(name, title)
    assert (parts["base"], parts["effort"], parts["note"]) == (base, effort, note)


def test_a_key_is_kept_even_without_a_key_store(monkeypatch):
    def refuse(*_):
        raise keys.keyring.errors.NoKeyringError
    for name in ("get_password", "set_password", "delete_password"):
        monkeypatch.setattr(keys.keyring, name, refuse)
    assert keys.keep("google-key", "k") is False and keys.get("google-key") == "k"
    keys.forget("google-key")
    monkeypatch.setenv("OPENAI_API_KEY", "from outside")
    assert keys.get("openai-key", "OPENAI_API_KEY") == "from outside"
    assert keys.is_plausible("sk-1") and not any(map(keys.is_plausible, ("", "a b", "a\nb", "ü", "x" * 501)))
