"""Everything the AI reads: tables (checked against the PDF), figures, formulas and scanned pages."""
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

from PIL import Image, ImageDraw, ImageFont

from . import check, drawn, figures, log, pdf, prompts, symbols, tables, text
from .readers import ReaderError

LONGEST_SIDE = 2000      # pixels: more makes requests slower without helping the reader
ACCEPTED_FAULTS = 0.1    # of a table's words: beyond this its printed text is shown too
LONG_WORD, SENTENCE = 4, 4                 # letters; such words in a line that is more than labels
USELESS = 0.5            # of the printed words: with more faults than this the table is not worth showing
MAX_LISTED = 20
FOR_LOOKS = re.compile(r"</?(?:u|span)\b[^<>]*>", re.I)     # tags of a transcription that say nothing about the content
GREEK = dict(zip("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi chi psi "
                 "omega".split(), "αβγδεζηθικλμνξπρστυφχψω", strict=True))
SIGNS = {**symbols.LATEX, "lt": "<", "gt": ">", "leqslant": "≤", "geqslant": "≥", **GREEK,
         **{f"var{name}": sign for name, sign in GREEK.items()}, **{name.title(): sign.upper() for name, sign in GREEK.items()}}
COMPARED = re.compile("[a-zA-Z0-9α-ωΑ-Ω+=<>/≤≥≠±×≈∼∝∞∈∂∇∧∨⊂⊃⊆⊇∩∪→←↔⇒⇐⇔≫≪-]")
ACCENT = re.compile("[\u0300-\u0337]")       # the next one is the stroke of "≠"
ONE_SHAPE = str.maketrans({"∆": "Δ", "⩽": "≤", "⩾": "≥", "~": "∼", "ς": "σ"})
FUNCTIONS = "arccos|arcsin|arctan|arg|cos|cosh|cot|det|dim|exp|inf|ker|lim|ln|log|max|min|mod|sin|sinh|sup|tan|tanh"


@dataclass(frozen=True)
class Reading:
    """What came out of one picture. `state` is verified, doubtful, unchecked or failed."""

    markdown: str
    state: str
    detail: str = ""
    above: tuple = field(default=())
    below: tuple = field(default=())
    has_names: bool = False       # a table whose first row names the columns


def fit(picture):
    copy = picture.copy()
    copy.thumbnail((LONGEST_SIDE, LONGEST_SIDE), Image.LANCZOS)
    return copy


def _lines(words):
    return "\n".join(text.line_text(row, marks=False) for row in text.lines(words))


def _printed(intro, words):
    """The PDF's own words as help for the AI, with a warning about symbols the PDF itself does not know."""
    if not words:
        return ""
    lines = _lines(words)
    return (prompts.UNKNOWN_SYMBOLS if pdf.UNKNOWN in lines else "") + intro + lines


def read_table(reader, picture, words, vocabulary, box=None, then=None):
    """Read a table, check it against the PDF's words, and ask once more about whatever is wrong. `box` is the part of the page
    in the picture; with it the drawn lines are checked too. `then` is a stronger AI that is asked about the faults instead."""
    if reader is None:
        return _raw_table(words, "no AI was used, so the cells are only lined up as printed")
    lines = drawn.Drawn(picture, box) if box else None
    roots = prompts.ROOTS if any("√" in w.text for w in words) else ""
    first = prompts.TABLE + roots + _printed(prompts.TABLE_WORDS, words)
    best, notes, html, problem, question, asked, kept = None, "", "", "", first, (), ()
    for asked_now in (reader, then, then) if then else (reader, reader):
        try:
            reply = asked_now.ask(question, fit(picture), prompts.TABLE_SCHEMA)
            html = reply["html"]
            table = _only(tables.parse(html))
            verdict = check.verify(table, words, vocabulary, lines)
            log.note("table compared with the PDF's words", faults=verdict.faults, words=verdict.words, wrong=verdict.feedback(),
                     **{"cells we changed": _changes(table, verdict.table), "table": tables.render(verdict.table)})
        except (ReaderError, tables.TableError) as error:
            problem = str(error)
            log.note("no table from this answer", why=problem)
            if getattr(error, "stop", False):
                break
            question = first + prompts.TABLE_AGAIN.format(faults=problem, html=html)
            continue
        settled = tuple(h for h in verdict.hints if h in asked)                          # looked at twice: the AI decides
        verdict = replace(verdict, hints=tuple(h for h in verdict.hints if h not in asked))
        if best is None or (verdict.faults, len(verdict.hints)) < (best.faults, len(best.hints)):
            best, notes, kept = verdict, reply["notes"].strip(), settled
        if best.ok or not verdict.words:
            break
        asked = verdict.hints
        question = first + prompts.TABLE_AGAIN.format(faults=verdict.feedback(check.MAX_REPORTED), html=html)
    if best is None:
        return _raw_table(words, f"the table could not be read ({problem})")
    has_names = all(cell.header for cell in best.table.cells if cell.row == 0)
    return replace(_table_reading(best, notes, words, kept), has_names=has_names)


def _changes(before, after):
    """[(row, column, the AI's text, ours)] where the check changed what the AI wrote."""
    return [(a.row + 1, a.col + 1, a.text, b.text) for a, b in zip(before.cells, after.cells) if a.text != b.text]


def _only(found):
    """One table; a reply that splits it into several is stacked again when the widths agree."""
    if len(found) == 1:
        return found[0]
    if len({t.width for t in found}) > 1:
        raise tables.TableError("the reply holds several tables; return one")
    cells, height = [], 0
    for table in found:
        cells += [tables.replace(c, row=c.row + height) for c in table.cells]
        height += table.height
    return tables.Table(tuple(cells), height, found[0].width)


def _table_reading(verdict, notes, words, kept=()):
    """`kept`: what the AI was asked about and left as it was."""
    body = text.defused(tables.render(verdict.table))
    if verdict.trusted:
        body += (f"\n\n> The PDF's own text is unclear in some cells of this table. There, letters and symbols are as the AI "
                 f"read them: {', '.join(verdict.trusted[:MAX_LISTED])}"
                 + (f" and {len(verdict.trusted) - MAX_LISTED} more" if len(verdict.trusted) > MAX_LISTED else ""))
    if verdict.described:
        body += "\n\n> Words in [brackets] that an AI wrote for marks that are not text: " \
                + text.defused("; ".join(dict.fromkeys(verdict.described)))
    if verdict.renamed:
        body += "\n\n> Signs that the PDF's text calls otherwise, as the AI read them: " \
                + text.defused("; ".join(f"{sign!r} for {stored!r}" for stored, sign in verdict.renamed))
    if kept:
        places = defaultdict(list)
        for row, column, _, why in kept[:MAX_LISTED]:
            places[why].append(f"row {row + 1}, column {column + 1}")
        asked = "".join(f"\n> - {why}: {'; '.join(dict.fromkeys(where))}" for why, where in places.items())
        body += f"\n\n> Looked at twice, and left as the AI read it:{text.defused(asked)}"
    if notes:
        body += f"\n\n> Marks in this table (read by AI): {text.defused(' '.join(notes.split()))}"
    if verdict.ok:
        return Reading(body, "verified", "", verdict.above, verdict.below)
    if not verdict.words:
        return Reading(body + "\n\n> Unchecked: this table is a picture in the PDF, so an AI read it and nothing "
                              "could confirm it.", "unchecked", "the table is a picture")
    if verdict.faults > USELESS * verdict.words:
        return _raw_table(words, "the AI's table did not match the PDF")
    faults = verdict.feedback()                          # all of them: a wrong value without a mark would be trusted
    listed = "\n".join(f"> - {line}" for line in faults.split("\n"))
    body += f"\n\n> Doubtful: this table does not fully match the PDF's own text:\n{listed}"
    if verdict.faults > ACCEPTED_FAULTS * verdict.words:        # either may be wrong, so the reader gets both
        body += f"\n\n> The exact printed text, line by line, to compare:\n\n{text.fenced(_spaced(words))}"
        return Reading(body, "doubtful", faults)
    return Reading(body, "doubtful", faults, verdict.above, verdict.below)


def _raw_table(words, reason):
    if not words:
        return Reading(f"> Missing: this table is only in the image; {reason}.", "failed", reason)
    return Reading(f"> The table's exact printed text, line by line, because {reason}:\n\n{text.fenced(_spaced(words))}",
                   "failed", reason)


def _spaced(words):
    """Text laid out in columns with spaces, as it stands on the page."""
    left = min(w.box[0] for w in words)
    letter = sum(w.box[2] - w.box[0] for w in words) / sum(len(w.text) for w in words)
    out = []
    for row in text.lines(words):
        line = ""
        for word in row:
            at = round((word.box[0] - left) / letter)
            line += " " * max(at - len(line), 0 if word.glued or not line else 1) + word.text
        out.append(line)
    return "\n".join(out)


def read_figure(reader, picture, words, caption, background=""):
    printed = text.defused("; ".join(_lines(words).splitlines()))
    if reader is None:
        return Reading(f"Text in the figure: {printed}" if printed else "", "failed", "no AI was used")
    question = prompts.FIGURE + (f"\nIts caption: {caption}" if caption else "") + background \
        + _printed(prompts.FIGURE_WORDS, words)
    try:
        readout = reader.ask(question, fit(picture), prompts.FIGURE_SCHEMA)
        doubtful = figures.unsupported(readout, words)
        state = "unchecked" if doubtful is None else "doubtful" if doubtful else "matching"
        shown = figures.render(readout, doubtful)
        return Reading(shown + _unsaid(shown, words), state, ", ".join(doubtful or ()))
    except (ReaderError, KeyError, TypeError) as error:
        kept = f"\n\nText in the figure: {printed}" if printed else ""
        return Reading(f"The figure could not be read ({error}).{kept}", "failed", str(error))


def _unsaid(shown, words):
    """Lines of text printed in a figure that the AI passed over, as in a long example. Single labels are left to it."""
    said = check.normal(tables.plain(shown))
    lost = []
    for row in text.lines([w for w in words if not w.angle]):
        keys = [check.normal(w.text) for w in row]
        found = [key for key in keys if len(key) >= LONG_WORD and key.isalpha()]
        if len(found) >= SENTENCE and sum(key not in said for key in found) > len(found) / 2:
            lost.append(text.line_text(row))
    return f"\n\nAlso printed in the figure: {text.defused(' / '.join(lost))}" if lost else ""


def sheet_of(pictures):
    """Several cut-outs on one picture, each under its number."""
    gap = 40
    font = ImageFont.load_default(24)
    width = max(p.width for p in pictures) + 20
    sheet = Image.new("RGB", (width, sum(p.height + gap + 10 for p in pictures)), "white")
    draw, y = ImageDraw.Draw(sheet), 0
    for number, picture in enumerate(pictures, 1):
        draw.text((4, y + 6), f"#{number}", fill="red", font=font)
        sheet.paste(picture, (10, y + gap))
        y += picture.height + gap + 10
    return sheet


def read_formulas(reader, pictures, printed):
    """One Reading per formula; `printed` is each formula's text in the PDF."""
    try:
        reply = reader.ask(prompts.FORMULAS, sheet_of(pictures), prompts.FORMULA_SCHEMA)
        latex = {item["number"]: _safe_latex(item["latex"]) for item in reply["formulas"]}
    except (ReaderError, KeyError, TypeError) as error:
        return [Reading(value, "failed", str(error)) for value in printed]
    out = []
    for number, value in enumerate(printed, 1):
        if not latex.get(number):
            out.append(Reading(value, "failed", "no answer for this formula"))
        elif value and not _same_digits(latex[number], value):
            out.append(Reading(f"$$\n{latex[number]}\n$$\n\n> Doubtful formula: its digits differ from the PDF's text "
                               f"`{value.replace('`', '')}`", "doubtful", "digits differ"))
        else:
            out.append(Reading(f"$$\n{latex[number]}\n$$", "matching" if value and _same_symbols(latex[number], value)
                               else "unchecked"))
    return out


def read_snippets(reader, pictures, printed):
    """Running text in which the PDF holds unknown symbols: only those symbols are taken from the AI."""
    try:
        reply = reader.ask(prompts.SNIPPETS, sheet_of(pictures), prompts.SNIPPET_SCHEMA)
        seen = {item["number"]: item["text"] for item in reply["pieces"]}
    except (ReaderError, KeyError, TypeError) as error:
        return [Reading(value, "failed", str(error)) for value in printed]
    out = []
    for number, value in enumerate(printed, 1):
        fixed = text.defused(symbols.fill_unknown(value, seen.get(number, "")))
        log.note("unknown symbols filled in", pdf=value, ai=seen.get(number, ""), ours=fixed)
        out.append(Reading(fixed, "failed", f"some symbols could not be read; {pdf.UNKNOWN} marks them") if pdf.UNKNOWN in fixed
                   else Reading(fixed, "unchecked", "symbols the PDF stores as unknown codes were read by AI"))
    return out


def _safe_latex(latex):
    """Nothing but one formula: no end of it in the middle, no HTML and no picture. A space does not matter there."""
    latex = re.sub(r"\n\s*\n", "\n", re.sub(r"^\$+|(?<!\\)\$+$", "", latex.strip()).strip())
    latex = re.sub(r"\\text\{([^{}$]*)\$([^{}$]*)\$([^{}$]*)\}", r"\\text{\1}\2\\text{\3}", latex)
    return "" if re.search(r"(?<!\\)\$", latex) else re.sub(r"<(?=[a-zA-Z/!?])", "< ", latex).replace("![", "! [")


def _bare_latex(latex):
    """Without spacing, numbers of equations and column letters, which are not printed."""
    return re.sub(r"\\(?:hspace|vspace|kern|mkern|hskip)\*?\{?[^}\s]*\}?|\\\\\[[^\]]*\]|\\tag\*?\{\(?\w{0,4}\.?\w{0,3}\)?\}"
                  r"|(?<=\{array\})\{[clr| ]+\}", "", latex)


def _same_digits(latex, printed):
    latex = _bare_latex(latex)
    return Counter(re.findall(r"\d", latex)) == Counter(re.findall(r"\d", re.sub(r"</?su[pb]>", "", printed)))


def _same_symbols(latex, printed):
    """The same letters, digits and signs. Hats, bars and the arrangement are not compared: the PDF often lacks them."""
    latex = re.sub(rf"\\({FUNCTIONS})(?![a-zA-Z])", r"\1", re.sub(r"\\(?:begin|end)\{[^}]*\}", "", _bare_latex(latex)))
    latex = re.sub(r"\\([a-zA-Z]+)", lambda name: SIGNS.get(name[1], ""), latex)
    bare = (ACCENT.sub("", unicodedata.normalize("NFKD", tables.plain(value))) for value in (latex, printed))
    seen, exact = (Counter(COMPARED.findall(unicodedata.normalize("NFC", value).translate(check.DASHES).translate(ONE_SHAPE)))
                   for value in bare)
    return seen == exact


def read_page(reader, picture, prompt=prompts.PAGE):
    """A part of a page that is only a picture, or with `prompts.SCAN` a whole scanned page, as Markdown."""
    try:
        copied = reader.ask(prompt, fit(picture), prompts.PAGE_SCHEMA)["markdown"].strip()
        unsure = len(prompts.UNSURE.findall(copied))
        state, detail = ("doubtful", f"hard to read: the AI marked {unsure} place{'s' * (unsure > 1)}") if unsure \
            else ("unchecked", "read by AI from a picture")
        return Reading(text.defused(tables.flattened(text.defused(FOR_LOOKS.sub("", copied)))), state, detail)
    except ReaderError as error:
        return Reading("", "failed", str(error))
