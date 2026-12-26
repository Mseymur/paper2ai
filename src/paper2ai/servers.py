"""AIs behind an OpenAI-style API, above all models that run on your own computer in Ollama, LM Studio or llama.cpp."""
import base64
import http.client
import json
import os
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus

from .reader import MAX_REPLY, USED, Reader, ReaderError, explain, parsed

TIMEOUT = 240            # seconds
SLOW_TIMEOUT = 900       # seconds: a model on this computer takes its time
LONGEST_REPLY = 8000     # tokens: small models can repeat themselves without end
LOOK_TIMEOUT = 2         # seconds: for asking which models a program on this computer has
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


class Server(Reader):
    """Any server with an OpenAI-style chat API. A key, if one is needed, comes from PAPER2AI_API_KEY."""

    name = "server"

    def __init__(self, url, model, cancel=None):
        super().__init__(model, cancel)
        if not re.match(r"https?://", url):
            raise ReaderError("The server address must start with http:// or https://", stop=True)
        if not model:
            raise ReaderError("Name the model the server should use, with --model", stop=True)
        self.url = url.rstrip("/")
        self.is_here = urllib.parse.urlsplit(url).hostname in LOOPBACK
        self.at_once = 2 if self.is_here else Reader.at_once     # waiting in the server's queue would count as answering time

    def check(self):
        """Tell right away when no server runs at an address on this computer."""
        parts = urllib.parse.urlsplit(self.url)
        if self.is_here:
            try:
                socket.create_connection((parts.hostname, parts.port or 80), timeout=5).close()
            except OSError as error:
                raise ReaderError(f"Nothing answers at {self.url}. Is the server running?", stop=True) from error

    @property
    def place(self):
        return f"server {self.url}"

    def _send(self, prompt, picture, schema):
        body = {"model": self.model, "temperature": 0, "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(picture).decode()}}]}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "reply", "strict": True, "schema": schema}}}
        if self.is_here:
            body["max_tokens"] = LONGEST_REPLY           # some companies' servers know it by another name
        headers = {"Content-Type": "application/json"}
        if key := os.environ.get("PAPER2AI_API_KEY"):
            headers["Authorization"] = f"Bearer {key}"
        request = urllib.request.Request(f"{self.url}/chat/completions", json.dumps(body).encode(), headers)
        try:
            with self._opener().open(request, timeout=SLOW_TIMEOUT if self.is_here else TIMEOUT) as reply:
                answer = json.loads(reply.read(MAX_REPLY))
                choice = answer["choices"][0]
                content = choice["message"]["content"]
        except urllib.error.HTTPError as error:
            if error.code == HTTPStatus.NOT_FOUND:
                raise ReaderError(f"The server at {self.url} does not know this address or the model {self.model}",
                                  stop=True) from error
            raise explain("the server", f"{error.code} {error.reason} " + error.read(2000).decode("utf-8", "replace")) from error
        except (OSError, http.client.HTTPException, KeyError, IndexError, TypeError, ValueError) as error:
            is_late = isinstance(getattr(error, "reason", error), TimeoutError)
            raise ReaderError(f"The server at {self.url} {'took too long' if is_late else 'did not answer properly'}",
                              again=not is_late) from error
        if choice.get("finish_reason") == "length":
            raise ReaderError("The model's answer was too long and was cut off", again=False)
        usage = answer.get("usage") or {}
        return {**parsed(content, schema), USED: {"model": str(answer.get("model") or self.model),
                                                  "input": usage.get("prompt_tokens", 0),
                                                  "output": usage.get("completion_tokens", 0)}}

    def _opener(self):
        """Never follows a redirect with the key, and never sends a request for this computer through a proxy."""
        return urllib.request.build_opener(_NoRedirect, *([urllib.request.ProxyHandler({})] if self.is_here else []))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


def _get(url, body=None):
    """JSON from a server on this computer, or None when nothing useful answers."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=LOOK_TIMEOUT) as reply:
            found = json.loads(reply.read(MAX_REPLY))
            return found if isinstance(found, dict) else None
    except (OSError, ValueError, http.client.HTTPException):
        return None


def _listed(found, name):
    items = (found or {}).get(name)
    return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []


def _ollama(root):
    names = [str(m.get("name", "")) for m in _listed(_get(f"{root}/api/tags"), "models")]
    return names, [n for n in names if "vision" in ((_get(f"{root}/api/show", {"model": n}) or {}).get("capabilities") or ())]


def _lm_studio(root):
    models = [m for m in _listed(_get(f"{root}/api/v1/models"), "models") if m.get("type") != "embedding"]
    seeing = [m for m in models if isinstance(m.get("capabilities"), dict) and m["capabilities"].get("vision")]
    return [str(m.get("key", "")) for m in models], [str(m.get("key", "")) for m in seeing]


def _llama_cpp(root):
    names = [str(m.get("id", "")) for m in _listed(_get(f"{root}/v1/models"), "data")]
    sees = ((_get(f"{root}/props") or {}).get("modalities") or {}).get("vision")
    return names, names if sees else []


LOCAL = (("Ollama", 11434, _ollama), ("LM Studio", 1234, _lm_studio), ("llama.cpp", 8080, _llama_cpp))


def local():
    """[{"name", "url", "models": those that can see pictures, "blind": how many cannot}] of the programs running here."""
    found = []
    for name, port, ask in LOCAL:
        root = f"http://127.0.0.1:{port}"
        names, seeing = ask(root)
        if names:
            found.append({"name": name, "url": f"{root}/v1", "models": seeing, "blind": len(names) - len(seeing)})
    return found
