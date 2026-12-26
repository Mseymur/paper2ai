"""Web addresses that a line end broke. The PDF often keeps the whole address behind the printed one, as a link to click."""
import re
from urllib.parse import unquote

from .text import defused

START = 4                # letters that tell which addresses to try
LONGEST = 500            # letters; nobody prints longer ones, and a hostile file could hold endless ones
TOKEN = re.compile(r"(?<![^\s(\[{<\"“])\S{4}")
PAGE = re.compile(r"<!-- page \d+ -->")
BREAK = re.compile(r"(?: <!-- page \d+ -->)?[ \n]?")
SHORT = re.compile(r"10\.\d{4,9}/\S|(?:[\w-]+\.)+[a-z]{2,}(?:/|$)", re.I)       # a DOI by its number, or a host


def mended(text, addresses):
    """`text` with its printed addresses whole again. Only spaces and lost hyphens change: an address behind the text that
    differs from the printed one is not used, and one that is printed whole stays as it is."""
    known = {}
    for form in sorted({form for address in addresses for form in _forms(address)}, key=len, reverse=True):
        known.setdefault(form[:START], []).append(form)
    out, done = [], 0
    for token in TOKEN.finditer(text):
        if token.start() < done:
            continue
        fits = [(form, end) for form in known.get(token.group(), ()) if (end := _end(form, text, token.start()))]
        if fits and not any(text.startswith(form, token.start()) for form, _ in fits):
            form, end = fits[0]
            out += [text[done:token.start()], " ".join([form, *PAGE.findall(text[token.start():end])])]
            done = end
    return "".join([*out, text[done:]])


def _forms(address):
    """The ways a paper prints an address: whole, without "https://", or a DOI by its number alone."""
    if len(address) > LONGEST or not address.startswith(("http://", "https://")):
        return set()
    whole = {address, unquote(address)}
    bare = {re.sub(r"^https?://", "", a) for a in whole}
    short = {a for a in bare | {re.sub(r"^(?:dx\.)?doi\.org/", "", a) for a in bare} if SHORT.match(a)}
    return {form for form in whole | short if len(form) > 2 * START and not re.search(r"\s", form)
            and defused(form) == form}                     # taking a space out must not make HTML or a picture of it


def _end(form, text, at):
    """Where the address `form`, printed at `at`, ends in the text, or None if something else is printed there. Between two
    of its letters may stand a break, or a hyphen may be missing: at a line end it is taken for a word break."""
    for i, char in enumerate(form):
        if i and not text.startswith(char, at):
            at = BREAK.match(text, at).end()
        if text.startswith(char, at):
            at += 1
        elif char != "-" or not (form[i - 1:i].isalpha() and form[i + 1:i + 2].isalpha()):
            return None
    return None if text[at:at + 1].isalnum() else at
