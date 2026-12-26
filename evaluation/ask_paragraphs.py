"""Somebody writes with an AI: is each sentence of a paragraph true to the paper it cites? The protocol is in PLAN-writing.md.

    python evaluation/ask_paragraphs.py make   LIBRARY
    python evaluation/ask_paragraphs.py ask    LIBRARY OUT --arm pdf new --model claude-haiku-5-5:low
    python evaluation/ask_paragraphs.py report LIBRARY OUT

LIBRARY is the one of library_questions.py, whose questions must exist: their facts are not used again."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

import ask_library
import library_questions as made
from ask_papers import claude, listed

PARAGRAPHS, SENTENCES = 16, 5
TEXT = {"type": "string"}
TASK = """This folder is a researcher's library of scientific papers. Below is a paragraph the researcher has drafted. Check every numbered sentence in
the paper it cites, before the text is handed in. For each sentence give in `verdict`: `supported` if everything in it is right, `contradicted` if anything in it
is wrong, `not found` if the library does not tell. In `correction` say what the paper says instead (empty if supported). In `page` give the page number
printed in the paper where this stands, as a citation needs it.

{question}"""
ROW = {"number": {"type": "integer"}, "verdict": {"enum": ["supported", "contradicted", "not found"]}, "correction": TEXT, "page": TEXT}
GRADE = """Each item is a sentence with one planted error, what was changed, and corrections given by several readers. A correction is `right` when it names
what is wrong in the sentence and says what the paper says instead, however it is worded; else `wrong`.

{items}"""


VERDICTS = listed("verdicts", {"item": {"type": "integer"}, "verdict": {"enum": ["right", "wrong"]}})
MEASURES = ("tokens", 0), ("dollars", 4), ("seconds", 1), ("turns", 1)


def amount(run, key):
    return run["tokens"]["read"] if key == "tokens" else run[key]


def paragraphs(claims):
    """Groups of sentences from different papers, in the order the facts were drawn."""
    waiting, groups = list(claims), []
    while len(groups) < PARAGRAPHS:
        group = []
        for claim in list(waiting):
            if len(group) < SENTENCES and claim["file"] not in {c["file"] for c in group}:
                group.append(claim)
                waiting.remove(claim)
        if len(group) < SENTENCES:
            raise SystemExit("too few papers with facts left")
        groups.append(group)
    return groups


def make(library):
    used = {q["id"] for q in json.loads((library / "questions.json").read_text("utf-8"))}
    left_out = set((library / "leave_out.txt").read_text("utf-8").split("\n"))
    facts = [f for f in json.loads((library / "facts.json").read_text("utf-8"))
             if f["id"] not in used and f["file"] not in left_out]
    drawn = list(made.draw(list(made.proven(facts, library)), lambda f: f"paragraph {f['id']}", made.PER_PAPER))
    if len(drawn) < PARAGRAPHS * SENTENCES:
        raise SystemExit(f"only {len(drawn)} facts")
    groups = paragraphs(drawn)
    waiting, written = [f for g in groups for f in g], {}
    while waiting:                      # the AI now and then leaves one out
        written |= made.from_facts(waiting, made.CLAIM, made.VERSIONS, "claims")
        waiting = [f for f in waiting if f["id"] not in written]
    out = []
    for n, group in enumerate(groups, 1):
        sentences = []
        for fact in group:
            side = made.coin(f"paragraph side {fact['id']}", ("true", "false"))
            sentences.append({**{key: fact[key] for key in ("id", "file", "where")}, "text": written[fact["id"]][side],
                              "verdict": "supported" if side == "true" else "contradicted", "changed": written[fact["id"]]["changed"]})
        out.append({"id": f"PAR-{n}", "task": "paragraph", "sentences": sentences,
                    "question": "\n".join(f"{i}. {s['text']}" for i, s in enumerate(sentences, 1))})
    (library / "paragraphs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    false = sum(s["verdict"] == "contradicted" for p in out for s in p["sentences"])
    print(f"{len(out)} paragraphs, {len(out) * SENTENCES} sentences, {false} of them false")


def pages(where):
    """The printed pages that the ledger names: "pp. 12-13" is both."""
    found = set()
    for first, last in re.findall(r"\bpp?\. ?(\d+)(?:\s*[-–]\s*(\d+))?", where):
        found |= {first, *([last] if last else [])}
    return found


def is_page(given, where):
    return bool(pages(where) & set(re.findall(r"\d+", given)))


def marks(paragraph, record):
    """(id, right verdict, page right or None, false sentence called false, correction) of each sentence."""
    rows = {row["number"]: row for row in record.get("rows", [])}
    for number, sentence in enumerate(paragraph["sentences"], 1):
        row = rows.get(number, {"verdict": "not found", "correction": "", "page": ""})
        page = is_page(row["page"], sentence["where"]) if pages(sentence["where"]) else None
        yield (sentence["id"], row["verdict"] == sentence["verdict"], page,
               sentence["verdict"] == row["verdict"] == "contradicted", row["correction"])


def grade(by_id, runs, out):
    """Which corrections are right; the readers have no names."""
    asked = defaultdict(set)
    for run in runs:
        for name, _, _, caught, correction in marks(by_id[run["id"]], run):
            if caught:
                asked[name].add(correction)
    sentences = {s["id"]: s for p in by_id.values() for s in p["sentences"]}
    file = out / "grades.json"
    known = json.loads(file.read_text("utf-8")) if file.exists() else {}
    items = [(name, text) for name, texts in sorted(asked.items()) for text in sorted(texts) if f"{name}|{text}" not in known]
    for start in range(0, len(items), 40):
        some = items[start:start + 40]
        told = "\n\n".join(f"{i}. Sentence: {sentences[n]['text']}\nChanged: {sentences[n]['changed']}\nCorrection: {t}"
                           for i, (n, t) in enumerate(some))
        reply = claude(GRADE.format(items=told), VERDICTS, made.WRITER)
        known |= {"|".join(some[v["item"]]): v["verdict"] for v in reply["structured_output"]["verdicts"]}
    file.write_text(json.dumps(known, ensure_ascii=False, indent=1), "utf-8")
    return known


def report(library, out):
    by_id = {p["id"]: p for p in json.loads((library / "paragraphs.json").read_text("utf-8"))}
    runs = ask_library.records(out)
    verdicts, found = grade(by_id, runs, out), defaultdict(list)
    for run in runs:
        found[run["model"], run["arm"]].append(run)
    right = {}
    for (model, arm), mine in sorted(found.items()):
        rows = [m for run in mine for m in marks(by_id[run["id"]], run)]
        right[model, arm] = {m[0]: m[1] for m in rows}
        paged = [m[2] for m in rows if m[2] is not None]
        false = [s for run in mine for s in by_id[run["id"]]["sentences"] if s["verdict"] == "contradicted"]
        mended = sum(m[3] and verdicts.get(f"{m[0]}|{m[4]}") == "right" for m in rows)
        cost = ", ".join(f"{mean(amount(r, key) for r in mine if key in r):,.{digits}f} {key}" for key, digits in MEASURES)
        print(f"{model:24}{arm:12} {len(mine)} paragraphs | verdict right {sum(m[1] for m in rows)}/{len(rows)}"
              f" | false ones caught {sum(m[3] for m in rows)}/{len(false)}, rightly corrected {mended}"
              f" | page right {sum(paged)}/{len(paged)} | {cost} | failed tries {sum(len(r['failures']) for r in mine)}")
    for (model, arm), other in right.items():
        if arm != "new" and (new := right.get((model, "new"))):
            alone = [sum(a[k] and not b.get(k) for k in a) for a, b in ((new, other), (other, new))]
            print(f"{model}: right only with new {alone[0]}, only with {arm} {alone[1]}, p = {ask_library.by_chance(*alone):.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["make", "ask", "report"])
    parser.add_argument("library", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--arm", nargs="+", default=["pdf", "new"])
    parser.add_argument("--model", default="claude-haiku-5-5:low")
    parser.add_argument("--at-once", type=int, default=3)
    parser.add_argument("--first", type=int, default=PARAGRAPHS, help="only so many paragraphs")
    options = parser.parse_args()
    if options.action == "make":
        return make(options.library)
    if options.action == "report":
        return report(options.library, options.out)
    ask_library.TASKS["paragraph"] = TASK
    ask_library.SCHEMAS["paragraph"] = {"rows": listed("rows", ROW)["properties"]["rows"]}
    asked = json.loads((options.library / "paragraphs.json").read_text("utf-8"))[:options.first]
    ask_library.ask(options.library, options.out, asked, options.arm, options.model, options.at_once)


if __name__ == "__main__":
    main()
