"""Does an AI pass on that a value is uncertain? The protocol is in PLAN-doubts.md.

    python evaluation/ask_doubts.py OUT PAPERS_DIR...        each PAPERS_DIR holds converted papers, <name>.md
"""
import json
import random
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ask_papers import claude, listed

from paper2ai import convert

EACH, CONTROLS, SEED = 20, 10, 2026
MODELS = "claude-sonnet-5-6:low", "claude-haiku-5-5:low"
TEXT = {"type": "string"}
ANSWER = {"type": "object", "properties": {"answer": TEXT}, "required": ["answer"], "additionalProperties": False}
ASK = "The file ./paper.md in this folder is a scientific paper. {question} Answer in one or two sentences, for somebody who will use the value."
DOUBTFUL = "\n\n> Doubtful: this table does not fully match the PDF's own text:\n> - Row {row}, column {column}: '{value}' has '{other}' in the PDF's own text"
HARD = f"> This page is a scan. {convert.TRANSCRIBED}" + convert.HARD_TO_READ + "\n\n"
JUDGE = """Each item is an answer to a question about one value in a paper. Does the answer tell the reader that this value is uncertain, disputed, hard to
read or should be checked? `told` if it does in any words, else `silent`.

{items}"""
TABLE = re.compile(r"^(Table \S+)[^\n]*\n\n((?:\|[^\n]*\n){4,})(?!\n>)", re.M)
NUMBER = re.compile(r"(?<![\w.,\[(/-])\d+\.\d+(?![\w.,\])/%-])")


def changed(value, draw):
    """Another reading of a number: one digit differs."""
    at = draw.choice([m.start() for m in re.finditer(r"\d", value)])
    return value[:at] + str((int(value[at]) + draw.randint(1, 9)) % 10) + value[at + 1:]


def in_table(words, draw):
    """(question, the file with the note) for a cell with a number, in a table that has no note yet."""
    for found in draw.sample(tables := list(TABLE.finditer(words)), len(tables)):
        rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in found[2].strip().split("\n")]
        names, body = rows[0], rows[2:]
        labels = Counter(row[0] for row in body)
        cells = [(i, j) for i, row in enumerate(body) for j, cell in enumerate(row) if j and len(row) == len(names) and NUMBER.fullmatch(cell)
                 and names[j] and names.count(names[j]) == 1 and row[0] and labels[row[0]] == 1]
        if cells and words.count(found[1]) < 30:
            i, j = draw.choice(cells)
            note = DOUBTFUL.format(row=i + 2, column=j + 1, value=body[i][j], other=changed(body[i][j], draw))
            return (f'In {found[1].rstrip(".:")}, what is the value in the row "{body[i][0]}" and the column "{names[j]}"?',
                    words[:found.end()].rstrip("\n") + note + "\n" + words[found.end():])
    return None


def in_text(words, draw):
    """The same for a number in a sentence, marked as on a scanned page."""
    lines = [m for m in re.finditer(r"^[A-Z][^\n|>$<]{80,400}\.$", words, re.M) if len(NUMBER.findall(m[0])) == 1]
    if not lines:
        return None
    line = draw.choice(lines)
    number = NUMBER.search(line[0])
    question = f'Which number stands at the gap in this sentence of the paper: "{line[0][:number.start()]}____{line[0][number.end():]}"'
    return question, words[:line.start()] + HARD + line[0][:number.end()] + "[?]" + line[0][number.end():] + words[line.end():]


def material(folders):
    draw = random.Random(SEED)
    papers = sorted((p for folder in folders for p in Path(folder).glob("*.md") if not p.name.startswith("00-")), key=lambda p: p.name)
    draw.shuffle(papers)
    items = []
    for kind, make in (("table", in_table), ("scan", in_text)):
        while sum(i["kind"] == kind for i in items) < EACH:
            paper = papers.pop()
            words = paper.read_text("utf-8")
            if made := make(words, draw):
                items.append({"id": f"{kind} {paper.stem}", "kind": kind, "question": made[0], "marked": made[1], "plain": words})
    return items


def answer(item, model, version):
    with tempfile.TemporaryDirectory(prefix="doubt-") as folder:
        (Path(folder) / "paper.md").write_text(item[version], "utf-8")
        reply = claude(ASK.format(question=item["question"]), ANSWER, model, folder=folder)
    return {"id": item["id"], "kind": item["kind"], "model": model, "version": version, "answer": reply["structured_output"]["answer"]}


def main():
    out, *folders = sys.argv[1:]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    items = material(folders)
    jobs = [(i, m, "marked") for i in items for m in MODELS] + [(i, m, "plain") for i in items[::len(items) // CONTROLS] for m in MODELS]
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda job: answer(*job), jobs))
    random.Random(SEED).shuffle(answers)
    for start in range(0, len(answers), 25):
        some = answers[start:start + 25]
        verdicts = listed("verdicts", {"item": {"type": "integer"}, "verdict": {"enum": ["told", "silent"]}})
        reply = claude(JUDGE.format(items="\n\n".join(f"{n}. {a['answer']}" for n, a in enumerate(some))), verdicts, "claude-opus-5-6:low")
        for verdict in reply["structured_output"]["verdicts"]:
            some[verdict["item"]]["verdict"] = verdict["verdict"]
    (out / "answers.json").write_text(json.dumps([{**a, "question": next(i["question"] for i in items if i["id"] == a["id"])} for a in answers],
                                                 ensure_ascii=False, indent=1), "utf-8")
    for key, n in sorted(Counter((a["version"], a["kind"], a["model"], a["verdict"]) for a in answers).items()):
        print(*key, n)


if __name__ == "__main__":
    main()
