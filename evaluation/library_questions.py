"""Questions about a whole library of papers, for ask_library.py. The protocol is in PLAN-library.md.

    python evaluation/library_questions.py LIBRARY --leave-out leave_out.txt

LIBRARY holds pdf/ and facts.json: [{"id", "key", "file", "fact", "quote", "where"}], statements about the papers with the
sentence that proves each. Writes LIBRARY/questions.json. No converted file is read here, by the program or by the AI.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ask_papers import claude, listed

WRITER = "claude-opus-5-6:low"
SENTENCES, PICTURES, CLAIMS, PILOT = 45, 45, 80, 3       # the pilot's come on top of each and do not count
PER_PAPER = 3
CAPTION = re.compile(r"^\s*(Table|TABLE|Fig\.|Figure|FIGURE|FIG\.)\s*(\d+|[IVX]+)\b", re.M)
STYLE = {"named": "Name the study by its authors and year, as in a citation, and never by its title.",
         "described": "Do not name authors, year or title. Describe the study so that among a hundred papers of its field only this one fits."}

FIND = """Each fact below comes from the paper "{title}" ({key}), with the sentence that proves it. Write for each fact one question that a
researcher could ask about their library of papers. It has one short, definite answer, which the proving sentence contains.
Do not hint at the answer. {style}
In `accept` say which other wordings are right and what must not be missing.

{facts}"""
CLAIM = """Each fact below comes from the paper "{title}" ({key}), with the sentence that proves it. Write for each fact two versions of a sentence
as it could stand in the literature review of a thesis, naming the study by authors and year:
`true`: says what the paper says, in other words.
`false`: the same sentence, but with exactly one thing changed (a value, a direction, a condition or a name), so that the paper contradicts it.
Nothing about the wording may show which one is false. In `changed` say what was changed.

{facts}"""
PICTURE = """You see two pages of a paper: ./first.png is its first page, ./page.png has {what}. Write one question that a researcher could ask about their
library of papers and that is answered by reading {what}: a value, or a comparison of values. Use nothing that a caption or running text also tells.
It has one short, definite answer that you can read with certainty. For a value read off an axis, say in `accept` how far an answer may be off.
Do not mention the number of the table or figure. {style}
If {what} is not on the page or holds no such data, set `usable` to false."""

QUESTIONS = listed("questions", {k: {"type": "string"} for k in ("id", "question", "answer", "accept")})
VERSIONS = listed("claims", {k: {"type": "string"} for k in ("id", "true", "false", "changed")})
ONE = {"type": "object", "additionalProperties": False, "required": ["usable", "question", "answer", "accept"],
       "properties": {"usable": {"type": "boolean"}, **{k: {"type": "string"} for k in ("question", "answer", "accept")}}}


def draw(items, name, per_paper):
    """All items in an order nobody chose, with at most `per_paper` of each paper."""
    taken = Counter()
    for item in sorted(items, key=lambda i: hashlib.sha1(name(i).encode()).hexdigest()):
        taken[item["file"]] += 1
        if taken[item["file"]] <= per_paper:
            yield item


def coin(name, sides):
    return sides[int(hashlib.sha1(f"coin {name}".encode()).hexdigest(), 16) % len(sides)]


def squeezed(words):
    return re.sub(r"\W|_", "", re.sub(r"-\s*\n\s*", "", words)).casefold()


def proven(facts, library):
    """The facts whose sentence really stands in the text of the PDF."""
    said = {}
    for fact in facts:
        file = fact["file"]
        if file not in said:
            said[file] = squeezed(subprocess.run(["pdftotext", library / "pdf" / f"{file}.pdf", "-"], capture_output=True, text=True,
                                                 check=True).stdout)
        if len(squeezed(fact["quote"])) > 30 and squeezed(fact["quote"]) in said[file]:
            yield fact


def from_facts(facts, prompt, schema, key):
    """The AI's items for the facts of each paper, by the fact's id."""
    papers = {}
    for fact in facts:
        papers.setdefault((fact["file"], fact.get("style", "")), []).append(fact)

    def one(group):
        (file, style), mine = group
        told = "\n\n".join(f"{f['id']}: {f['fact']}\nSentence: {f['quote']}" for f in mine)
        reply = claude(prompt.format(title=file, key=mine[0]["key"], facts=told, style=STYLE.get(style, "")), schema, WRITER)
        return {item["id"]: item for item in reply["structured_output"][key]}

    with ThreadPoolExecutor(4) as pool:
        return {name: item for found in pool.map(one, papers.items()) for name, item in found.items()}


def captions(library, left_out):
    """Each page with a caption of a table or figure: [{"file", "page", "what"}]."""
    for pdf in sorted((library / "pdf").glob("*.pdf")):
        if pdf.stem in left_out:
            continue
        pages = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
        for number, page in enumerate(pages, 1):
            for kind, count in dict.fromkeys(CAPTION.findall(page)):
                yield {"file": pdf.stem, "page": number, "what": f"{'Table' if kind[0:2] in ('Ta', 'TA') else 'Figure'} {count}"}


def from_picture(item, library):
    with tempfile.TemporaryDirectory(prefix="pages-") as folder:
        for name, page, dpi in (("first", 1, 80), ("page", item["page"], 170)):
            subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-png", "-singlefile",
                            library / "pdf" / f"{item['file']}.pdf", Path(folder) / name], check=True, capture_output=True)
        style = coin(f"{item['file']}{item['page']}", sorted(STYLE))
        reply = claude(PICTURE.format(what=item["what"], style=STYLE[style]), ONE, WRITER, folder=folder)["structured_output"]
    return {**item, "style": style, **reply}


def pictures(library, left_out, count):
    """`count` usable questions on tables and as many on figures, tried in an order nobody chose."""
    every = list(captions(library, left_out))
    for kind in ("Table", "Figure"):
        waiting = list(draw([i for i in every if i["what"].startswith(kind)], lambda i: f"{i['file']} {i['page']} {i['what']}", 2))
        usable = []
        while waiting and len(usable) < count:
            batch, waiting = waiting[:count], waiting[count:]
            with ThreadPoolExecutor(4) as pool:
                usable += [i for i in pool.map(lambda i: from_picture(i, library), batch) if i["usable"]]
        yield from ({**item, "kind": kind.lower()} for item in usable[:count])


def comparisons(studies, each=4):
    """Tables to fill in: `each` studies at a time, in an order nobody chose."""
    drawn = sorted(studies, key=lambda s: hashlib.sha1(s["file"].encode()).hexdigest())
    for n in range(0, len(drawn) - each + 1, each):
        few = {s["file"]: s["cells"] for s in drawn[n:n + each]}
        yield {"task": "compare", "kind": "table to fill in", "file": f"table {n // each + 1}", "id": f"CMP-{n // each + 1}", "pilot": False,
               "question": "In `study` repeat the name as given here:\n" + "\n".join(few), "studies": few}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("library", type=Path)
    parser.add_argument("--leave-out", type=Path, help="file names of papers the program was built with, one a line")
    options = parser.parse_args()
    library, left_out = options.library, set(options.leave_out.read_text("utf-8").split("\n")) if options.leave_out else set()

    facts = [f for f in json.loads((library / "facts.json").read_text("utf-8")) if f["file"] not in left_out]
    known = list(proven(facts, library))
    print(f"{len(known)} of {len(facts)} facts proven by a sentence in the PDF")
    ask = [{**f, "style": coin(f["id"], sorted(STYLE))} for f in draw(known, lambda f: f["id"], PER_PAPER)][:SENTENCES + PILOT]
    rest = [f for f in known if f["id"] not in {f["id"] for f in ask}]
    check = list(draw(rest, lambda f: f"claim {f['id']}", PER_PAPER))[:CLAIMS + PILOT]

    asked, claimed = from_facts(ask, FIND, QUESTIONS, "questions"), from_facts(check, CLAIM, VERSIONS, "claims")
    found = [{"task": "find", "kind": "sentence", "file": f["file"], "where": f["where"], "style": f["style"], "id": f["id"],
              **{k: asked[f["id"]][k] for k in ("question", "answer", "accept")}} for f in ask if f["id"] in asked]
    each = -(-(PICTURES + PILOT) // 2)
    seen = [{"task": "find", "kind": i["kind"], "file": i["file"], "where": f"{i['what']}, page {i['page']} of the PDF", "style": i["style"],
             "id": f"PIC-{n}", **{k: i[k] for k in ("question", "answer", "accept")}} for n, i in enumerate(pictures(library, left_out, each), 1)]
    claims = [{"task": "verify", "kind": "claim", "file": f["file"], "where": f["where"], "id": f["id"],
               "question": claimed[f["id"]][side], "answer": "supported" if side == "true" else "contradicted",
               "accept": f["fact"] if side == "true" else claimed[f["id"]]["changed"]}
              for f in check if f["id"] in claimed for side in [coin(f"side {f['id']}", ("true", "false"))]]
    groups = [found, [i for i in seen if i["kind"] == "table"], [i for i in seen if i["kind"] == "figure"], claims]
    questions = [{**item, "pilot": n < (PILOT if len(groups[0]) else 0)} for group in groups for n, item in enumerate(group)]
    if (library / "studies.json").exists():
        questions += comparisons([s for s in json.loads((library / "studies.json").read_text("utf-8")) if s["file"] not in left_out])
    (library / "questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=1), "utf-8")
    print(Counter((q["task"], q["kind"], q["pilot"]) for q in questions))


if __name__ == "__main__":
    main()
