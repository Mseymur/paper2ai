"""Questions about new papers for long conversations. The protocol is in PLAN-long-use.md.

    python evaluation/long_use_questions.py PAPERS_DIR

PAPERS_DIR comes from new_papers.py. Writes PAPERS_DIR/questions.json. No converted file is read here, by the program or by the AI."""
import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pypdfium2
from ask_library import GRADE, VERDICTS
from ask_papers import claude
from library_questions import CAPTION, STYLE, coin, squeezed
from score_new_papers import LOCK, PRINTED, body_of, numbers, plain_words, printed_on, shown, tokens, words_of

from paper2ai import readers

KINDS, CONVERSATIONS, LENGTH = ("table", "figure", "text"), 3, 40
WRITER, SECOND = "claude-opus-5-6:low", "gemini-helium-low"
TRIES = 6                # drawn places of a paper, before it gives a text question instead
SHORTEST_QUOTE, SHORTEST_PAGE = 30, 1500          # letters
TEXT = {"type": "string"}
ABOUT = """The first picture part is the first page of a paper, the other the page in question. Write one question that a researcher could ask about their library of papers.
It has one short, definite answer. Do not hint at the answer. Do not mention the file, a page, or the number of a table or figure. {style}
In `answer` give the answer as printed, nothing else; in `accept` say which other wordings or roundings are right and what must not be missing. If no such question is possible, set `usable` to no and leave the rest empty; else yes.
"""
WHAT = {
    "table": """The answer is this one cell of the table whose LaTeX stands below: row "{row}", cell {column} of that row: {cell}
Ask so that only this cell answers it: say which row and which column in the words of the table, and what the table is about.

{latex}""",
    "figure": """The question is about a chart, plot or diagram on the page, and is answered only by looking at it: a value that can be read with certainty, which of the things shown is highest or lowest,
what follows what. Nothing that the caption or the text also tells. For a value read off an axis say in `accept` how far an answer may be off.""",
    "text": """The question is about one finding, number or condition in the running text of the page, not in a table, figure, caption or list of sources. Copy the sentence that proves the answer,
letter by letter, into `quote`.""",
}
SECOND_LOOK = """The first picture part is the first page of a paper, the other the page in question. Answer from what you see. If you cannot see it with certainty, answer "not sure".

{question}"""


def schema(*fields):
    return {"type": "object", "additionalProperties": False, "required": ["usable", *fields],
            "properties": {"usable": {"type": "string", "enum": ["yes", "no"]}, **dict.fromkeys(fields, TEXT)}}


def by_hash(items, name):
    """In an order nobody chose."""
    return sorted(items, key=lambda i: hashlib.sha1(name(i).encode()).hexdigest())


def cells(table):
    """(row, column, LaTeX) of every cell with a number, but for the first row and the first column."""
    rows = [r for r in re.split(r"\\\\|\\tabularnewline", body_of(table)) if "&" in r]
    return [(r, c, cell.strip()) for r, row in enumerate(rows) for c, cell in enumerate(re.split(r"(?<!\\)&", row))
            if r and c and "\\multi" not in cell and numbers(cell)]


def is_the_cell(answer, cell):
    return numbers(answer) == numbers(cell) != []


def rotation(papers):
    """{paper: two kinds}; every kind as often as the others."""
    pairs = [(a, b) for i, a in enumerate(KINDS) for b in KINDS[i + 1:]]
    return {paper: pairs[n % len(pairs)] for n, paper in enumerate(by_hash(papers, str))}


def conversations(questions):
    """The ids of the questions of each conversation."""
    order = [q["id"] for q in by_hash(questions, lambda q: f"talk {q['id']}")]
    return [some for n in range(0, LENGTH * CONVERSATIONS, LENGTH) if (some := order[n:n + LENGTH])]


def words_of_pages(pdf):
    with LOCK:                                           # PDFium does one thing at a time
        return [page.get_textpage().get_text_range() for page in pypdfium2.PdfDocument(pdf)]


def where_printed(table, folder):
    """The pages a table stands on; none if the PDF does not hold it."""
    with LOCK:
        pages, there = printed_on(words_of(table), folder / "pdf" / f"{table['paper']}.pdf", tokens(plain_words(table["caption"])))
    return pages if there >= PRINTED else []


def places(kind, paper, tables, pages):
    """Where a question of this kind may come from, in an order nobody chose: (page, what the writer is told)."""
    if kind == "table":
        for table in by_hash([t for t in tables if t["paper"] == paper and t["pages"]], lambda t: t["id"]):
            for row, column, cell in by_hash(cells(table), lambda c, t=table: f"{t['id']} {c}")[:2]:
                rows = [r for r in re.split(r"\\\\|\\tabularnewline", body_of(table)) if "&" in r]
                yield table["pages"], {"row": " ".join(rows[row].split()), "column": column + 1, "cell": cell,
                                       "latex": "\n".join([*table["macros"], table["latex"]])}
        return
    is_fit = {"figure": lambda page: any(k[:3].lower() == "fig" for k, _ in CAPTION.findall(page)),
              "text": lambda page: len(page) > SHORTEST_PAGE and not re.search(r"^\s*references\b", page, re.I | re.M)}[kind]
    for page in by_hash([n for n, page in enumerate(pages, 1) if is_fit(page)], lambda n: f"{paper} {kind} {n}"):
        yield [page], {}


def agreed(question, picture, reader):
    """Does an AI of another company read the same from the page, without knowing the answer?"""
    told = reader.ask(SECOND_LOOK.format(question=question["question"]), picture, {
        "type": "object", "additionalProperties": False, "required": ["answer"], "properties": {"answer": TEXT}})["answer"]
    shown_to_judge = f"## Question 1\n{question['question']}\nRight answer: {question['answer']}\nAccept: {question['accept']}\nGiven 1: {told}"
    verdict = claude(GRADE.format(questions=shown_to_judge), VERDICTS, WRITER)["structured_output"]["verdicts"][0]["verdict"]
    return verdict == "right", told


def is_proven(kind, reply, told, pdf):
    if kind == "table":
        return is_the_cell(reply["answer"], told["cell"])
    if kind == "text":
        quote = squeezed(reply["quote"])
        text = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout
        return len(quote) > SHORTEST_QUOTE and quote in squeezed(text)
    return True


def one(paper, kind, folder, tables, writer, second):
    """The first drawn place that gives a proven question; the thrown away ones are kept with their reason."""
    pdf, thrown = folder / "pdf" / f"{paper}.pdf", []
    for n, (pages, told) in enumerate(places(kind, paper, tables, words_of_pages(pdf))):
        if n == TRIES:
            break
        style, picture = coin(f"{paper} {kind}", sorted(STYLE)), shown(pdf, list(dict.fromkeys([1, *pages])))
        place = {"paper": paper, "kind": kind, "pages": pages}
        fields = ("question", "answer", "accept", *(["quote"] if kind == "text" else []))
        reply = writer.ask(ABOUT.format(style=STYLE[style]) + WHAT[kind].format(**told), picture, schema(*fields))
        why = "not usable" if reply["usable"] == "no" else "" if is_proven(kind, reply, told, pdf) else "not proven"
        if not why and kind == "figure":
            same, other = agreed(reply, picture, second)
            why = "" if same else f"the second reader says: {other}"
        if not why:
            return {"id": f"{paper} {kind}", **place, "style": style, **{f: reply[f] for f in fields}}, thrown
        thrown.append({**place, "why": why, "question": reply.get("question", ""), "answer": reply.get("answer", "")})
    return None, thrown


def pair(paper, kinds, *more):
    """Two questions of a paper. A kind it cannot give is replaced by text, or by a table if it already gives text."""
    found, thrown = [], []
    for kind in kinds:
        question, away = one(paper, kind, *more)
        thrown += away
        if question is None:
            spare = next(k for k in ("text", "table", "figure") if k not in kinds)
            question, away = one(paper, spare, *more)
            thrown += away
        found += [question] if question else []
    return found, thrown


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("papers", type=Path)
    folder = parser.parse_args().papers
    tables = [{**t, "pages": where_printed(t, folder)} for t in json.loads((folder / "tables.json").read_text("utf-8"))]
    writer, second = readers.choose("claude", WRITER), readers.choose("agy", SECOND)
    jobs = rotation({t["paper"] for t in tables}).items()
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda job: pair(*job, folder, tables, writer, second), jobs))
    questions = [q for found, _ in done for q in found]
    value = {"questions": questions, "conversations": conversations(questions), "thrown": [t for _, away in done for t in away]}
    (folder / "questions.json").write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")
    print(Counter(q["kind"] for q in questions), len(value["thrown"]), "places thrown away")


if __name__ == "__main__":
    main()
