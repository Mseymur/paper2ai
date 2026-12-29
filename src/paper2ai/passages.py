"""What an AI needs to answer a question, in one step: first the papers that the question is about, then their best passages, each
whole: a paragraph, a figure with its description, a table with its headings. Free and local, no AI."""
import math
import re
import unicodedata
from collections import Counter
from contextlib import closing
from pathlib import Path

from . import index

BUDGET = 16000           # characters: about 4,000 tokens; one more step of an AI costs about 17,000
PLACES = 12              # passages at most
CAPTION_SHOWN, AUTHORS_SHOWN, PUBLISHED_SHOWN = 90, 150, 60
PAPERS = 3               # that are looked through
CLEAR = 1.2              # so much better than the next, the best paper is taken alone
IN_TITLE = 2.0           # a word of the title counts so much more
WHOLE_TABLE = 40         # rows: of a longer table only the headings and the rows that fit are shown
ROWS = 12
SATURATED, LENGTH = 1.2, 0.5         # of BM25: how soon a repeated word stops to count, and how much a long passage is held back
NAMED = 3                # a figure or table that the question names by its number
FOR_TEXT = 0.25         # of the budget and the places: else long figures would push out the text, or the introduction the figures
MARK = re.compile(r"<!-- page (\d+)(?:, printed ([^>]*?))? -->")
CAPTION = re.compile(r"\W*(fig(?:ure|\.)?|table|tab\.|scheme|algorithm)\s*([\dIVXA-Z][\w.]*)", re.I)
WORD = re.compile(r"[^\W_]+(?:[.,]\d+)*")
ENDING = re.compile(r"(?:ations?|ings?|ed|es|s|ly)$")
FILE_NUMBER = re.compile(r"\d{4}")            # "2611.28219v1", not "robots"
TAG = re.compile(r"<!--.*?-->|</?[a-zA-Z][^<>]{0,80}>")


def words(text):
    """Words as they are compared: without accents, tags and the commonest endings."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", TAG.sub("", text)) if not unicodedata.combining(c)).casefold()
    found = [w for w in WORD.findall(plain) if w not in index.STOPWORDS]
    return [w if len(w) < 5 or w[0].isdigit() else ENDING.sub("", w) for w in found]


def blocks(lines):
    """[(first line, last line, page, printed page, kind)] of a converted paper; a caption belongs to what follows it."""
    out, i, page, printed = [], index._frontmatter_end(lines), 1, ""
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        start = i
        while i < len(lines) and lines[i].strip():
            i += 1
        marks = MARK.findall("\n".join(lines[start:i]))
        first = MARK.match(lines[start])
        if first:
            page, printed = int(first[1]), first[2] or ""
        kind = "table" if lines[start].startswith("|") else "figure" if lines[start].startswith(">") else "text"
        if not MARK.sub("", "".join(lines[start:i])).strip():
            continue
        before = out[-1] if out else None
        if before and kind != "text" and (before[4] != "text" or CAPTION.match(lines[before[0]])):
            out[-1] = (before[0], i, before[2], before[3], kind if before[4] == "text" else before[4])
        else:
            out.append((start, i, page, printed, kind))
        if marks:
            page, printed = int(marks[-1][0]), marks[-1][1]
    return out


def _cut(text, longest):
    """What was cut off is said: an AI took a missing co-author for a fault of the text it checked."""
    return text if len(text) <= longest else text[:longest].rsplit(" ", 1)[0] + " … (more in the file)"


def _papers(conn, asked):
    """[(name, title with authors and place, score)], best first: papers with the rare words of the question."""
    known = {r["name"]: " | ".join(filter(None, (r["title"], _cut(r["authors"], AUTHORS_SHOWN),
                                                 _cut(r["published"], PUBLISHED_SHOWN))))
             for r in conn.execute("SELECT name, title, authors, published FROM papers")}
    titles, scores = {name: set(words(title)) for name, title in known.items()}, Counter()
    for word in dict.fromkeys(asked):
        rows = conn.execute("SELECT DISTINCT c.paper FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid "
                            "WHERE chunks_fts MATCH ? AND c.in_references = 0", [f'"{word}"*']).fetchall()
        rare = math.log(1 + len(known) / (1 + len(rows)))
        for row in rows:
            scores[row["paper"]] += rare * (IN_TITLE if word in titles[row["paper"]] else 1)
    return [(name, known[name], score) for name, score in scores.most_common()]


def _ranked(lines, found, asked, numbers):
    """The blocks of one paper with their scores (BM25 inside the paper)."""
    bags = [Counter(words("\n".join(lines[a:b]))) for a, b, *_ in found]
    usual, total = sum(map(sum, (b.values() for b in bags))) / max(1, len(bags)), len(bags)
    rare = {w: math.log(1 + total / (1 + sum(w in b for b in bags))) for w in asked}
    out = []
    for block, bag in zip(found, bags):
        long = 1 - LENGTH + LENGTH * sum(bag.values()) / max(1, usual)
        score = sum(rare[w] * bag[w] * (SATURATED + 1) / (bag[w] + SATURATED * long) for w in rare if bag[w])
        named = CAPTION.match(lines[block[0]])
        if block[4] != "text":
            score *= NAMED if named and (named[1][0].lower(), named[2].strip(".").lower()) in numbers else 1
        if score:
            out.append((score, block))
    return out


def _text(lines, block, asked):
    a, b, *_, kind = block
    rows = [i for i in range(a, b) if lines[i].startswith("|")]
    if kind != "table" or len(rows) <= WHOLE_TABLE:
        return "\n".join(line for line in lines[a:b] if line.strip())
    fit = sorted(rows[2:], key=lambda i: -len(set(words(lines[i])) & set(asked)))[:ROWS]
    keep = {*(i for i in range(a, b) if i not in rows and lines[i].strip()), *rows[:2], *fit}
    shown = "\n".join(lines[i] for i in sorted(keep))
    return f"{shown}\n({len(rows) - 2 - ROWS} more rows in lines {rows[2] + 1} to {rows[-1] + 1})"


def find(folder, query, *, paper="", budget=BUDGET):
    """{"papers": the best papers, "hits": their best passages}, within `budget` characters."""
    index.sync(folder)
    asked = list(dict.fromkeys(words(query)))
    numbers = {(m[1][0].lower(), m[2].strip(".").lower()) for m in CAPTION.finditer(query)} | {
        (kind[0].lower(), n.lower()) for kind, n in re.findall(r"\b(fig(?:ure|\.)?|table)\s*([\dIVX]+)", query, re.I)}
    with closing(index._connect(folder, readonly=True)) as conn:
        ranked = _papers(conn, asked)
    if not paper:                           # an AI writes the number or name of a file it knows into its question
        paper = next((name for name, *_ in ranked if FILE_NUMBER.search(name)
                      and re.sub(r"v\d+$", "", name).casefold() in query.casefold()), "")
    wanted = paper.removesuffix(".md")
    chosen = [p for p in ranked if p[0] == wanted] or ([(wanted, "", 1)] if wanted else ranked[:PAPERS])
    if len(chosen) > 1 and chosen[0][2] > CLEAR * chosen[1][2]:
        chosen = chosen[:1]
    best = []
    for name, _, score in chosen:
        lines = (Path(folder) / f"{name}.md").read_text("utf-8", "replace").split("\n")
        share = score / chosen[0][2]
        best += [(points * share, name, lines, block) for points, block in _ranked(lines, blocks(lines), asked, numbers)]
    text = _fitting([x for x in best if x[3][4] == "text"], asked, round(PLACES * FOR_TEXT), budget * FOR_TEXT)
    used = sum(len(hit["text"]) for hit in text)
    visuals = _fitting([x for x in best if x[3][4] != "text"], asked, PLACES - len(text), budget - used)
    hits = sorted(visuals + text, key=lambda hit: -hit["score"])
    papers = {name: title for name, title, _ in [*chosen, *ranked[:PAPERS]]}
    return {"query": query, "papers": [{"file": f"{n}.md", "title": t} for n, t in papers.items()][:PAPERS], "hits": hits,
            "others": _others(folder, chosen[:1], hits)}


def _others(folder, chosen, hits):
    """[(line, page, caption)] of the figures and tables of the best paper that are not among the hits."""
    shown, out = {(h["paper"], h["line_start"]) for h in hits}, []
    for name, *_ in chosen:
        lines = (Path(folder) / f"{name}.md").read_text("utf-8", "replace").split("\n")
        out += [(a + 1, page, TAG.sub("", lines[a])[:CAPTION_SHOWN]) for a, _, page, _, kind in blocks(lines)
                if kind != "text" and CAPTION.match(lines[a]) and (name, a + 1) not in shown]
    return out


def _fitting(best, asked, places, left):
    """The best of these passages, as many as fit; the first one always does."""
    hits = []
    for points, name, lines, block in sorted(best, key=lambda x: -x[0])[:places * 3]:
        text = _text(lines, block, asked)
        if len(hits) == places or len(text) > left and hits:
            continue
        hits.append({"paper": name, "page_pdf": block[2], "page_printed": block[3] or str(block[2]), "line_start": block[0] + 1,
                     "line_end": block[1], "kind": block[4], "text": text, "score": round(points, 2)})
        left -= len(text)
    return hits
