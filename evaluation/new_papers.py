"""Takes new arXiv papers by the rule in PLAN-new-papers.md, with the authors' LaTeX of their tables.

    python evaluation/new_papers.py OUT_DIR

OUT_DIR/pdf holds the papers, OUT_DIR/tables.json the drawn tables, OUT_DIR/left_out.json what did not fit the rule and why."""
import argparse
import gzip
import hashlib
import io
import json
import random
import re
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pypdfium2

FIELDS = ("astro-ph.GA cond-mat.mtrl-sci hep-ex physics.med-ph physics.ao-ph quant-ph q-bio.QM q-fin.ST econ.GN stat.AP "
          "math.NA eess.SP cs.CL cs.HC cs.CV").split()
UNTIL, PAPERS, TABLES, PAGES, SEED = "202612222359", 4, 4, (2, 40), 2026
INCLUDED = re.compile(r"\\(?:input|include|subfile)\s*(?:\{([^}]+)\}|([\w./-]+))")
SWITCHED_OFF = re.compile(r"\\iffalse\b.*?\\fi\b|\\begin\{comment\}.*?\\end\{comment\}", re.S)
WAIT = 3                 # seconds between two requests, as arXiv asks
BIGGEST = 80_000_000     # bytes of one download or one file in it
ATOM = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
TABLE = re.compile(r"\\begin\{((?:sideways|deluxe|wrap)?table\*?|longtable\*?)\}.*?\\end\{\1\}", re.S)
GRID = re.compile(r"\\begin\{(tabular[*x]?|tabulary|longtable\*?|deluxetable\*?|tblr|array)\}.*?\\end\{\1\}", re.S)
MACRO = re.compile(r"\\(?:(?:re)?newcommand|providecommand|def|DeclareMathOperator|DeclareRobustCommand)\*?\s*\{?(\\[A-Za-z]+)\}?"
                   r"(?:\s*\[[^\]]*\]|#\d)*\s*\{")
LONGEST_MACRO = 2000     # letters: a longer one draws pictures or sets the page


def fetch(url):
    """What the address holds; kept for a day or so, so that a stopped draw does not ask arXiv for everything again."""
    kept = Path(tempfile.gettempdir()) / "new-papers" / hashlib.sha256(url.encode()).hexdigest()
    if kept.exists():
        return kept.read_bytes()
    time.sleep(WAIT)
    request = urllib.request.Request(url, headers={"User-Agent": "table-test/1.0"})
    with urllib.request.urlopen(request, timeout=90) as reply:
        data = reply.read(BIGGEST)
    kept.parent.mkdir(exist_ok=True)
    kept.write_bytes(data)
    return data


def newest(field, start, until=UNTIL):
    """(id, title) of the papers that have this field as their first, newest first."""
    query = urllib.parse.urlencode({"search_query": f"cat:{field} AND submittedDate:[202601010000 TO {until}]", "start": start,
                                    "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 25})
    for entry in ET.fromstring(fetch(f"https://export.arxiv.org/api/query?{query}")).iterfind("a:entry", ATOM):
        if entry.find("x:primary_category", ATOM).get("term") == field:
            yield entry.findtext("a:id", "", ATOM).rsplit("/", 1)[-1], " ".join(entry.findtext("a:title", "", ATOM).split())


def tex_files(data):
    """{name: text} of the LaTeX in a source download, read in memory: nothing is unpacked to the disk."""
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as box:
            return {m.name: box.extractfile(m).read().decode("utf-8", "replace") for m in box
                    if m.isfile() and m.name.lower().endswith((".tex", ".sty", ".cls")) and m.size < BIGGEST}
    except tarfile.ReadError:
        try:
            return {"main.tex": gzip.decompress(data).decode("utf-8", "replace")}
        except (OSError, EOFError):
            return {}                                    # a paper handed in as PDF only


def whole(files):
    """The main file with those it takes in, without comments."""
    clean = {name.removesuffix(".tex"): re.sub(r"(?<!\\)%.*", "", value) for name, value in files.items()}
    clean = {name: SWITCHED_OFF.sub("", value) for name, value in clean.items()}
    mains = [v for v in clean.values() if "\\begin{document}" in v] or [""]
    for _ in range(4):
        mains = [INCLUDED.sub(lambda m: clean.get(re.sub(r"^\./|\.tex$", "", (m[1] or m[2]).strip()), ""), v) for v in mains]
    styles = [value for name, value in clean.items() if name.lower().endswith((".sty", ".cls"))]
    return "\n".join([*styles, max(mains, key=len)])     # a source can hold a letter or an earlier version too


def tables_of(source):
    """The LaTeX of every table with 3 rows and 2 columns or more, with the authors' own commands it uses."""
    macros, found = {m[1]: m[0] + braced(source, m.end()) + "}" for m in MACRO.finditer(source)}, []
    macros = {name: line for name, line in macros.items() if len(line) < LONGEST_MACRO}
    body = source.partition("\\begin{document}")[2]
    for match in TABLE.finditer(body):
        grid = GRID.search(match[0])
        rows = [r for r in re.split(r"\\\\|\\tabularnewline", grid[0]) if "&" in r] if grid else []
        if len(rows) >= 3 and "\\includegraphics" not in grid[0]:
            used = [line for name, line in macros.items() if re.search(re.escape(name) + r"(?![A-Za-z])", match[0])]
            found.append({"latex": match[0], "macros": used, "rows": len(rows), "caption": caption(match[0])})
    return found


def caption(latex):
    start = re.search(r"\\(?:table)?caption(?:\[[^\]]*\])?\s*\{", latex)
    return " ".join(braced(latex, start.end()).split()) if start else ""


def braced(source, start):
    """What stands from `start` to the brace that closes the one before it."""
    depth = 1
    for i in range(start, len(source)):
        depth += (source[i] == "{") - (source[i] == "}")
        if not depth:
            return source[start:i]
    return source[start:]


def take(paper, out):
    """The tables of one paper and its PDF on the disk, or the reason why it does not fit."""
    found = tables_of(whole(tex_files(fetch(f"https://export.arxiv.org/e-print/{paper}"))))
    if not found:
        return "no LaTeX table of 3 rows"
    data = fetch(f"https://export.arxiv.org/pdf/{paper}")
    pages = len(pypdfium2.PdfDocument(data))
    if not PAGES[0] <= pages <= PAGES[1]:
        return f"{pages} pages"
    (out / "pdf" / f"{paper}.pdf").write_bytes(data)
    return found


def papers_of(folders):
    """The papers of earlier draws, without their version."""
    return {t["paper"].partition("v")[0] for folder in folders for t in json.loads((folder / "tables.json").read_text("utf-8"))}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--fields", nargs="+", default=FIELDS)          # these two only for a rehearsal on older papers
    parser.add_argument("--until", default=UNTIL, help="handed in up to YYYYMMDDhhmm")
    parser.add_argument("--without", type=Path, nargs="*", default=[], help="earlier draws, whose papers are passed over")
    args = parser.parse_args()
    out, known = args.out, papers_of(args.without)
    (out / "pdf").mkdir(parents=True)                    # never over an earlier draw
    draw, chosen, left_out = random.Random(SEED), [], []
    for field in args.fields:
        taken = 0
        for paper, title in (p for start in (0, 25, 50, 75) for p in newest(field, start, args.until)):
            if paper.partition("v")[0] in known:
                continue
            try:
                found = take(paper, out)
            except (OSError, EOFError, pypdfium2.PdfiumError) as error:          # EOFError: a source cut off or damaged
                found = f"{type(error).__name__}: {error}"
            if isinstance(found, str):
                left_out.append({"field": field, "paper": paper, "why": found})
                continue
            numbers = sorted(draw.sample(range(len(found)), min(TABLES, len(found))))
            chosen += [{"id": f"{paper}#{n + 1}", "field": field, "paper": paper, "title": title, **found[n]} for n in numbers]
            taken += 1
            if taken == PAPERS:
                break
        print(field, taken, "papers", flush=True)
    (out / "tables.json").write_text(json.dumps(chosen, ensure_ascii=False, indent=1), "utf-8")
    (out / "left_out.json").write_text(json.dumps(left_out, ensure_ascii=False, indent=1), "utf-8")
    print(len({t["paper"] for t in chosen}), "papers,", len(chosen), "tables,", len(left_out), "left out")


if __name__ == "__main__":
    main()
