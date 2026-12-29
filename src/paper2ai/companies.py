"""AIs of companies, asked with an API key of your own. You pay the company for each request, so none of these is ever chosen by
itself: only when somebody names it. The keys are in `keys`."""
import base64
import json
import re
import urllib.error
import urllib.request

from . import keys
from .apps import EFFORTS, MODEL_NAME
from .reader import USED, ReaderError, explain, parsed
from .servers import BUSY, SPENT, TODAY, Server, _NoRedirect

LONGEST_ANSWER = 24_000      # tokens, with what the AI thinks before it answers
LIST_TIMEOUT = 8             # seconds
SPOKEN = {"xhigh": "very high"}


class Company(Server):
    """A company that is asked the OpenAI way; `Anthropic` below has a way of its own."""

    warmth = {}              # newer models refuse a temperature
    short = company = url = page = variable = recommended = ""
    efforts = EFFORTS[:3]
    fits = re.compile("")    # the names of models that can read a picture

    def __init__(self, model="", cancel=None):
        model = model or self.recommended
        if not model or not MODEL_NAME.fullmatch(model):
            raise ReaderError(f"{model!r} is not the name of a model", stop=True)
        self.base, _, self.effort = model.partition(":")
        if self.effort and self.effort not in EFFORTS:
            raise ReaderError(f"{self.effort!r} is not an effort; choose {', '.join(EFFORTS)}", stop=True)
        if not self.key():
            raise ReaderError(f"There is no key for {self.short}. Add it on the page of `paper2ai app`, or set {self.variable}",
                              stop=True)
        super().__init__(self.url, model, cancel)
        self.at_once = 4     # a new account may ask only a little each minute

    @classmethod
    def key(cls):
        return keys.get(cls.name, cls.variable)

    @property
    def place(self):
        return self.name

    def _asked_model(self):
        return self.base

    def _more(self):
        return {"reasoning_effort": self.effort} if self.effort else {}

    def _headers(self):
        return self.signed(self.key())

    @classmethod
    def signed(cls, key):
        return {"Authorization": f"Bearer {key}"}

    def _explained(self, error, said):
        return refused(self.short, error.code, said, self.base)

    @classmethod
    def models(cls, key=""):
        """[(name for --model, name for people)] of the models this key may use. ReaderError when the key is not accepted."""
        request = urllib.request.Request(cls.url + "/models?limit=200", headers=cls.signed(key or cls.key()))
        try:
            with urllib.request.build_opener(_NoRedirect).open(request, timeout=LIST_TIMEOUT) as reply:
                listed = json.loads(reply.read()).get("data")
        except urllib.error.HTTPError as error:
            raise refused(cls.short, error.code, error.read(8000).decode("utf-8", "replace")) from error
        except (OSError, ValueError, AttributeError) as error:
            raise ReaderError(f"{cls.short} could not be reached. Are you online?") from error
        found = [(f"{name}:{effort}", f"{title}, {SPOKEN.get(effort, effort)} effort") if effort else (name, title)
                 for name, title, efforts in map(cls._model, listed if isinstance(listed, list) else []) if name
                 for effort in efforts]
        return sorted(found, key=lambda model: model[0] != cls.recommended)

    @classmethod
    def _model(cls, listed):
        """(its name, its name for people, the efforts it knows), or empty ones when it cannot read a picture."""
        name = str(listed.get("id", "")).removeprefix("models/")
        if not cls.fits.fullmatch(name):
            return "", "", ()
        return name, " ".join(part.upper() if part == "gpt" else part.capitalize() for part in name.split("-")), cls.efforts


class Google(Company):
    name = "google-key"
    short, company = "Google", "Google (your Gemini key)"
    url = "https://generativelanguage.googleapis.com/v1beta/openai"
    page = "https://aistudio.google.com/apikey"
    variable = "GEMINI_API_KEY"
    recommended = "gemini-helium:low"
    fits = re.compile(r"gemini-(?!.*(?:embedding|image|tts|audio|live|omni|robotics|computer)).+")


class OpenAI(Company):
    name = "openai-key"
    short, company = "OpenAI", "OpenAI (your key)"
    url = "https://api.openai.com/v1"
    page = "https://platform.openai.com/api-keys"
    variable = "OPENAI_API_KEY"
    fits = re.compile(r"gpt-[5-9](?!.*(?:audio|realtime|transcribe|tts|image|search|codex|chat|\d{4}-\d\d-\d\d)).*")


class Anthropic(Company):
    name = "anthropic-key"
    short, company = "Anthropic", "Anthropic (your Claude key)"
    url = "https://api.anthropic.com/v1"
    page = "https://platform.claude.com/settings/keys"
    variable = "ANTHROPIC_API_KEY"
    recommended = "claude-sonnet-5-6:low"
    cheaper = "claude-haiku-5-5:low"

    @classmethod
    def signed(cls, key):
        return {"x-api-key": key, "anthropic-version": "2026-10-21"}

    @classmethod
    def _model(cls, listed):
        can = listed.get("capabilities") or {}
        knows = {name for name, support in can.items() if isinstance(support, dict) and support.get("supported")}
        if not {"image_input", "structured_outputs"} <= knows or listed.get("lifecycle", "active") != "active":
            return "", "", ()
        efforts = [e for e in EFFORTS if "effort" in knows and (can["effort"].get(e) or {}).get("supported")]
        return str(listed["id"]), str(listed.get("display_name") or listed["id"]), efforts or [""]

    def _send(self, prompt, picture, schema):
        body = {"model": self.base, "max_tokens": LONGEST_ANSWER, "messages": [{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                         "data": base64.b64encode(picture).decode()}},
            {"type": "text", "text": prompt}]}],
            "output_config": {"format": {"type": "json_schema", "schema": schema},
                              **({"effort": self.effort} if self.effort else {})}}
        answer = self._post("/messages", body)
        why = answer.get("stop_reason")
        if why == "refusal":
            raise ReaderError("Anthropic declined to read this picture", again=False)
        if why == "max_tokens":
            raise ReaderError("The model's answer was too long and was cut off", again=False)
        if why != "end_turn":                                    # such as an answer that never took the shape asked for
            raise ReaderError("Anthropic gave no usable answer")
        texts = [part["text"] for part in answer.get("content") or [] if part.get("type") == "text"]
        usage = answer.get("usage") or {}
        return {**parsed("".join(texts), schema), USED: {
            "model": str(answer.get("model") or self.base), "output": usage.get("output_tokens") or 0,
            "input": sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))}}


def refused(short, code, said, model=""):
    """What a company's error means, in one sentence. Never repeats its words: they can hold a part of the key."""
    text = said.lower()
    if code in (401, 403) or "api key not valid" in text or "api_key_invalid" in text:
        return ReaderError(f"{short} did not accept this key. Check that you copied all of it", stop=True)
    if SPENT.search(text) or (code not in BUSY and "billing" in text):
        return ReaderError(f"Your {short} account has no credit left for this. Add some, or choose another reader", stop=True)
    if TODAY.search(text):
        return ReaderError(f"Your {short} account has no requests left for today. Go on tomorrow; what was read is kept",
                           stop=True)
    if code in BUSY:
        return ReaderError(f"{short} gets too many requests just now. Try again in a few minutes; what was read is kept",
                           stop=True)
    if code == 404:
        return ReaderError(f"{short} does not offer the model {model} to your key. Choose another", stop=True)
    return explain(short, f"{code} {said}")


COMPANIES = {company.name: company for company in (Anthropic, Google, OpenAI)}
