"""How many tables of new papers come out right? The rules are in PLAN-new-papers.md.

    python evaluation/score_new_papers.py cut    PAPERS_DIR      what each program wrote for each table, as bare grids
    python evaluation/score_new_papers.py judge  PAPERS_DIR      an AI compares them with the printed page, without names
    python evaluation/score_new_papers.py report PAPERS_DIR

PAPERS_DIR comes from new_papers.py; PAPERS_DIR/out/PROGRAM holds the files of each program."""
import argparse
import html
import json
import math
import random
import re
import threading
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pypdfium2
from PIL import Image

from paper2ai import readers, tables

JUDGE, SEED = "claude-opus-5-6:low", 2026
BEGIN = (r"\\begin\{(?:tabular[*x]?|tabulary|longtable\*?|deluxetable\*?|tblr|array)\}(?:\s*\[[^\]]*\])?"
         r"(?:\s*\{(?:[^{}]|\{[^{}]*\})*\}){1,2}")
FOUND = 0.3              # of the table's words and numbers: with fewer, a program has not written it as a table
MORE = 0.1               # a neighbouring table with this much more is the other half of a split one
LONGER = 3               # times as many words as the table has: more is another table, or several in one
ITS_OWN = 0.5            # of a shorter piece's words must be words of the table that were still missing
PAGES = 5                # the longest table, in pages
WARNINGS = ("Doubtful: this table", "Missing: this table", "Unchecked: this table", "exact printed text, line by line, because")
NOTED = "Looked at twice"
CONTROLS = 20            # tables with a planted digit, and as many without, each shown alone
CAPTION = 0.8, 0.9       # of its words: less is not on this page, more is
PRINTED = 0.4            # with fewer on every page, the table is not in the PDF
NUMBER = re.compile(r"[-+]?(?:\d[\d,]*)?\.?\d+")
TOKEN = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]{2,}")
DASHES = str.maketrans(dict.fromkeys("−–—‐‑‒", "-"))
COMMANDS = re.compile(          # with numbers or names in them that nobody sees
    r"\\(?:cite\w*|ref|eqref|autoref|cref|label|vspace\*?|hspace\*?|cmidrule|cline|rule|arraystretch|setlength|resizebox|fontsize"
    r"|cellcolor|rowcolor|color|textcolor|definecolor|addlinespace|specialrule|raisebox|makebox|parbox|includegraphics|h?v?phantom)"
    r"(?:\([^)]*\))?(?:\[[^\]]*\])*(?:\{[^{}]*\})?")
SPAN = re.compile(r"\\multi(?:column|row)\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}\s*(?:\[[^\]]*\])?\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}")
LOCK = threading.Lock()
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["versions"], "properties": {"versions": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["letter", "errors"], "properties": {
        "letter": {"type": "string"}, "errors": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["row", "column", "printed", "written", "misleads"], "properties": {
                "misleads": {"type": "string", "enum": ["yes", "no"]}, **{key: {"type": "string"} for key in ("row", "column", "printed", "written")}}}}}}}}}
QUESTION = """The picture shows a page of a paper. Below is the LaTeX its authors wrote for one table on it, then several versions of that table made by programs. Each line of a version is a row, cells are parted by " | ", and a cell that covers several rows or columns may be repeated in each or stand once.

For every version, list each cell whose value is wrong, missing, or in another row or column than printed: also a lost or added minus sign, star or decimal point, two rows or columns squeezed into one, and a value that stands under a wrong heading. What the page shows counts, not the LaTeX, where they differ.
Do not list: spacing, bold, capitals, LaTeX or plain ways to write the same thing (10^{-3} and 10⁻³, \\alpha and α), a missing caption or note, a heading written in one row instead of two, or citations written as numbers or names.
Say of each whether it misleads (yes or no): would somebody who reads only this version take a wrong value or word, miss one, or give one to the wrong row or column? An empty cell where the page prints a dash for "nothing", or a name that is still clear although a mark in it is lost, does not mislead. 10−9 or 103 for a power of ten does.
If a version is right, give it an empty list. If the same fault runs through a whole version, list it once and say so. Look at every version with the same care, one after the other.

LaTeX:
"""


def plain(value):
    """A cell without the ways in which programs mark it."""
    value = re.sub(r"(?<![*\\])\*\*(?=[^\s*])(.*?[^\s\\])\*\*(?!\*)", r"\1", value)          # bold, and not the stars of "0.004**"
    value = html.unescape(re.sub(r"!\[[^\]]*\]\([^)]*\)|</?(?:b|i|em|strong|u|span)\b[^>]*>|\\(?=[|*_~<>#])", "", value))
    return " ".join(re.sub(r"<br\s*/?>", " / ", value).split())


def grids(text):
    """[(rows of plain cells, where it ends in the text)] of every table in a file, in HTML or Markdown; spans are repeated."""
    found = [(match.end(), _expanded(table)) for match in re.finditer(r"<table.*?</table>", text, re.S | re.I)
             for table in _parsed(match[0])]
    for match in re.finditer(r"(?:^[ >]*\|.*(?:\n|$))+", text, re.M):
        rows = [[plain(c) for c in re.split(r"(?<!\\)\|", line.strip(" >").strip("|"))] for line in match[0].strip().split("\n")]
        found.append((match.end(), [row for row in rows if not all(re.fullmatch(r":?-+:?", c) for c in row)]))
    return [(rows, end) for end, rows in sorted(found, key=lambda pair: pair[0])]


def _parsed(value):
    try:
        return tables.parse(value)
    except tables.TableError:                            # spans that contradict each other: the cells as they stand
        found = (re.findall(r"<t[dh][^>]*>(.*?)(?=<t[dh]|</t[dhr]|</table)", row, re.S | re.I) for row in re.split(r"<tr[^>]*>", value))
        rows = [row for row in found if row]
        cells = tuple(tables.Cell(r, c, 1, 1, cell, False) for r, row in enumerate(rows) for c, cell in enumerate(row))
        return [tables.Table(cells, len(rows), max(map(len, rows)))] if cells else []


def _expanded(table):
    rows = [[""] * table.width for _ in range(table.height)]
    for cell in table.cells:
        for r in range(cell.row, min(cell.row + cell.rowspan, table.height)):
            for c in range(cell.col, min(cell.col + cell.colspan, table.width)):
                rows[r][c] = plain(cell.text)
    return rows


def plain_words(value):
    return unicodedata.normalize("NFKC", value).translate(DASHES).casefold()


def tokens(value):
    return Counter(TOKEN.findall(plain_words(value)))


def share(wanted, value):
    return (wanted & tokens(value)).total() / max(1, wanted.total())


def written(rows):
    return "\n".join(" | ".join(row) for row in rows)


def cut_out(wanted, text, rows_held=lambda version: 0):
    """(what a program wrote for the table, whether as a table, the notes that stand with it)."""
    found = grids(text)
    if found:
        shares = [share(wanted, written(rows)) for rows, _ in found]
        likely = [i for i, some in enumerate(shares) if some >= FOUND]
        if likely:                                       # a much longer table can hold all its small numbers by chance
            size = {i: tokens(written(found[i][0])).total() for i in likely}
            best = max(likely, key=lambda i: (shares[i] * min(1, LONGER * wanted.total() / max(1, size[i])) + rows_held(written(found[i][0])), -size[i]))
            first = last = best
            whole = written(found[best][0])
            for step in (1, -1):                         # a table that goes on over the page, or that was written in halves
                while 0 <= (i := (last if step > 0 else first) + step) < len(found) and _goes_on(wanted, whole, written(found[i][0])):
                    other = written(found[i][0])
                    whole = f"{whole}\n{other}" if step > 0 else f"{other}\n{whole}"
                    first, last = (first, i) if step > 0 else (i, last)
            after = text[found[last][1]:found[last + 1][1] if last + 1 < len(found) else None]
            return whole, True, notes(after.split("\n#")[0])
    lines = [plain(line) for line in text.split("\n") if line.strip()]
    size = max(10, 2 * wanted.total() // 5)
    starts = range(0, max(1, len(lines) - size + 1), max(1, size // 8))
    start = max(starts, key=lambda i: share(wanted, "\n".join(lines[i:i + size])))
    best, near = "\n".join(lines[start:start + size]), "\n".join(lines[max(0, start - 5):start + size + 5])
    return (best if share(wanted, best) >= FOUND else ""), False, notes(near)


def _goes_on(wanted, whole, piece):
    more = (wanted & tokens(f"{whole}\n{piece}")).total() - (wanted & tokens(whole)).total()
    size = max(1, tokens(piece).total())
    return more > MORE * wanted.total() and size < LONGER * wanted.total() or more > ITS_OWN * size


def notes(value):
    return [note for note in (*WARNINGS, NOTED) if note in value]


def body_of(table):
    """The LaTeX between the table's begin and end, without caption and notes, with the authors' own commands filled in."""
    body = re.split(BEGIN, table["latex"], maxsplit=1)[-1]
    body = re.split(r"\\end\{(?:tabular|longtable|deluxetable|tblr|array)|\\enddata", body)[0]
    values = {}
    for line in table["macros"]:
        if (found := re.match(r"\\\w+\*?\s*\{?(\\[A-Za-z]+)\}?\s*\{(.*)\}\s*$", line, re.S)) and "#1" not in line:
            values[found[1]] = found[2]
    for _ in range(3):                                   # one command may stand in another
        body = re.sub(r"\\[A-Za-z]+", lambda m: values.get(m[0], m[0]), body)
    return body


def latex_rows(table):
    """The numbers of each row as its authors wrote them, and others that may stand in a row: of cells over several rows, which a
    program may repeat, and the years of citations."""
    body = body_of(table)
    free = {n for cell in re.findall(r"\\multirow.*?(?=&|\\\\)", body, re.S) for n in numbers(cell)}
    if r"\cite" in body:
        free |= {str(year) for year in range(1900, 2100)}
    return [found for row in re.split(r"\\\\|\\tabularnewline", body) if (found := numbers(row))], free


def words_of(table):
    return tokens(re.sub(r"\\[a-zA-Z]+\*?", " ", SPAN.sub(lambda m: re.sub(r"^.*?\}\s*\{[^{}]*\}", " ", m[0], flags=re.S), COMMANDS.sub(" ", body_of(table)))))


def numbers(value):
    """Every number, its sign with it; a dash between two numbers is a range."""
    value = re.sub(r"\[\d+(?:\s*[,–-]\s*\d+)*\]|</?su[bp]>", "", value)            # a citation, which LaTeX writes as a command
    value = SPAN.sub(" ", COMMANDS.sub(" ", value)) if "\\" in value else value
    value = unicodedata.normalize("NFKC", value).translate(DASHES)
    value = re.sub(r"\\[a-zA-Z]+|[${}\\*†‡^_ ]", lambda m: " " if m[0] != " " else " ", value)
    value = re.sub(r"(?<=\d)\s*-{1,3}\s*(?=\.?\d)", " ", value)
    return [n.replace(",", "").lstrip("+") for n in NUMBER.findall(re.sub(r"-\s+(?=\.?\d)", "-", value))]


def rows_right(table, version):
    """How many rows have all their numbers, in order, in one row of a version that holds no others: (right, all)."""
    rows, free = latex_rows(table)
    lines = [numbers(line) for line in version.split("\n")]
    return sum(any(_holds(line, row, free) for line in lines) for row in rows), len(rows)


def share_of_rows(table, version):
    right, rows = rows_right(table, version)
    return right / max(1, rows)


def _holds(line, row, free):
    """All numbers in order, and no others but the free ones; a cell over several columns may repeat its own."""
    rest = iter(line)
    return all(n in rest for n in row) and all(n in row or n in free for n in line)


def pages_of(wanted, pages):
    """The numbers of the pages a table is printed on. Words that stand on few pages count more: long prose has all the others."""
    held = [tokens(page) for page in pages]
    worth = {word: math.log((1 + len(pages)) / sum(word in page for page in held)) for word in wanted if any(word in page for page in held)}
    def weight(some):
        both = wanted & sum((held[i] for i in some), Counter())
        return sum(worth[word] * n for word, n in both.items())
    all_of_it = sum(worth[word] * wanted[word] for word in worth)
    def together(page):                                  # most of it in a stretch not much longer than the table
        found, size = TOKEN.findall(plain_words(page)), 2 * wanted.total()
        stretches = (wanted & Counter(found[i:i + size]) for i in range(0, max(1, len(found) - size // 2), max(1, size // 8)))
        return max(sum(worth[word] * n for word, n in both.items()) for both in stretches)
    shown = [max(range(len(pages)), key=lambda i: together(pages[i]))]
    while len(shown) < PAGES:
        near = [i for i in (shown[0] - 1, shown[-1] + 1) if 0 <= i < len(pages)]
        best = max(near, key=lambda i: weight([*shown, i]), default=None)
        if best is None or weight([*shown, best]) - weight(shown) < MORE * all_of_it:
            break
        shown = sorted([*shown, best])
    return [i + 1 for i in shown]


def with_the_caption(shown, caption, pages):
    """A table of formulas has hardly a word to find it by: when its caption stands on another page and not here, it is there."""
    held = [share(caption, page) for page in pages] if caption else [0]
    best = max(range(len(held)), key=held.__getitem__)
    return [best + 1] if held[best] > CAPTION[1] and max(held[i - 1] for i in shown) < CAPTION[0] else None


def printed_on(wanted, pdf, caption=None):
    """([page numbers], share of the table's words on them)."""
    pages = [page.get_textpage().get_text_range() for page in pypdfium2.PdfDocument(pdf)]
    shown = pages_of(wanted, pages)
    if better := with_the_caption(shown, caption, pages):
        return better, 1.0
    return shown, share(wanted, "\n".join(pages[i - 1] for i in shown))


def file_of(folder, paper):
    """A program's Markdown for a paper: the longest, if it also wrote others."""
    found = [p for p in (folder / f"{paper}.md", *folder.glob(f"{paper}*/**/*.md"), *folder.glob(f"{paper}*.md")) if p.exists()]
    return max(found, key=lambda p: p.stat().st_size).read_text("utf-8") if found else None


def cut(papers):
    chosen, versions, dropped = json.loads((papers / "tables.json").read_text("utf-8")), [], []
    programs = sorted(p.name for p in (papers / "out").iterdir() if p.is_dir())
    for table in chosen:
        wanted = words_of(table)
        pages, there = printed_on(wanted, papers / "pdf" / f"{table['paper']}.pdf", tokens(plain_words(table["caption"])))
        if there < PRINTED:
            dropped.append({"id": table["id"], "why": f"only {there:.0%} of it on any page"})
            continue
        for program in programs:
            name = table["id"].replace("#", "-table-") if program.startswith("pdf-") else table["paper"]
            text = file_of(papers / "out" / program, name)
            version, is_table, said = cut_out(wanted, text, lambda some: share_of_rows(table, some)) if text else ("", False, [])
            right, rows = rows_right(table, version)
            versions.append({"id": table["id"], "paper": table["paper"], "pages": pages, "program": program, "version": version,
                             "is_table": is_table, "warned": bool({*said} & {*WARNINGS}), "noted": NOTED in said, "failed": text is None, "rows_right": right, "rows": rows})
    save(papers / "versions.json", versions)
    save(papers / "not_printed.json", dropped)
    print(len(versions), "versions of", len(chosen) - len(dropped), "tables;", len(dropped), "tables not printed")


def planted(version, draw):
    """A copy with one digit changed, or None where there is no number."""
    places = [m.start() for m in re.finditer(r"\d", version)]
    if not places:
        return None
    at = draw.choice(places)
    return version[:at] + str((int(version[at]) + draw.randint(1, 9)) % 10) + version[at + 1:]


def judge(papers):
    versions = json.loads((papers / "versions.json").read_text("utf-8"))
    chosen = {t["id"]: t for t in json.loads((papers / "tables.json").read_text("utf-8"))}
    reader, draw, asked = readers.choose("claude", JUDGE), random.Random(SEED), []
    pages = {v["id"]: v["pages"] for v in versions}
    for name in pages:
        mine = [(v["program"], v["version"]) for v in versions if v["id"] == name and v["version"]]
        asked.append((name, draw.sample(mine, len(mine))))
    likely = [v for v in versions if v["rows_right"] == v["rows"] and v["is_table"]]
    for n, v in enumerate(draw.sample(likely, min(2 * CONTROLS, len(likely)))):
        asked.append((v["id"], [(f"planted in {v['program']}", planted(v["version"], draw)) if n % 2 else (f"copy of {v['program']}", v["version"])]))

    def one(name, mine):
        table = chosen[name]
        picture = shown(papers / "pdf" / f"{table['paper']}.pdf", pages[name])
        letters = [chr(65 + i) for i in range(len(mine))]
        text = QUESTION + "\n".join([*table["macros"], table["latex"]]) + "".join(
            f"\n\nVersion {letter}:\n{version}" for letter, (_, version) in zip(letters, mine))
        try:
            reply = {v["letter"].strip()[-1:]: v["errors"] for v in reader.ask(text, picture, SCHEMA)["versions"]}
        except readers.ReaderError as error:
            return [{"id": name, "failed": str(error)}]
        return [{"id": name, "program": program, "letter": letter, "errors": reply.get(letter)}
                for letter, (program, _) in zip(letters, mine)]

    with ThreadPoolExecutor(4) as pool:
        verdicts = [v for some in pool.map(lambda a: one(*a), asked) for v in some]
    if reader.blocked:
        raise SystemExit(f"Run it again later, answers are kept: {reader.blocked}")
    save(papers / "verdicts.json", verdicts)
    print(len(asked), "tables judged,", sum("failed" in v for v in verdicts), "questions failed")
    if any("failed" in v or v["errors"] is None for v in verdicts):
        raise SystemExit("Some versions have no verdict. Run it again; answers are kept.")


def shown(pdf, pages):
    """The pages side by side."""
    with LOCK:                                           # PDFium does one thing at a time
        paper = pypdfium2.PdfDocument(pdf)
        pictures = [paper[page - 1].render(scale=2).to_pil().convert("RGB") for page in pages]
    whole = Image.new("RGB", (sum(p.width for p in pictures), max(p.height for p in pictures)), "white")
    for i, picture in enumerate(pictures):
        whole.paste(picture, (sum(p.width for p in pictures[:i]), 0))
    return whole


def is_right(errors):
    """Nothing in the table would mislead somebody who reads only this version."""
    return not any(e["misleads"] != "no" for e in errors)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), "utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("cut", "judge", "report"))
    parser.add_argument("papers", type=Path)
    args = parser.parse_args()
    if args.step == "report":
        from new_papers_report import report
        print(report(args.papers))
    else:
        {"cut": cut, "judge": judge}[args.step](args.papers)


if __name__ == "__main__":
    main()
