"""Free, instant local search and deterministic verification over a folder of converted papers (SQLite FTS5)."""
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote

DB_NAME = "library.db"
MANY = 20                # papers from which on search is used: with 6 it cost as much as reading, with 20 and 72 a quarter less
SCHEMA_VERSION = 4
SAMPLE_HINT = re.compile(r"\b(?:participants?|subjects?|volunteers?|users?|patients?|students?)\b|\bN\s*=\s*\d+", re.I)
PAGE_MARK = re.compile(r"<!--\s*page\s+(\d+)(?:,\s*printed\s+([^\s>]+(?:\s+[^\s>]+)*?))?\s*-->")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
REF_HEADING = re.compile(r"^(?:[\dIVX]+(?:\.\d+)*\.?\s+)?(references|bibliography|works cited|literature cited)$", re.I)
ABSTRACT_HEADING = re.compile(r"^(?:[\dIVX]+(?:\.\d+)*\.?\s+)?(abstract|summary)$", re.I)
TABLE_SEP = re.compile(r"^\|\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?$")
TABLE_CAPTION = re.compile(r"^(?:table|tab\.?)\s+[\dIVXA-Z]", re.I)
FIGURE_CAPTION = re.compile(r"^(?:figure|fig\.?)\s+[\dIVXA-Z]", re.I)
IMAGE_REF = re.compile(r"!\[[^\]]*\]\(<?([^>)]+\.png)>?\)")
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s,;)>\]\"']+|arXiv:\d{4}\.\d{4,5}(?:v\d+)?)\b", re.I)
YEAR = re.compile(r"\b((?:19|20)\d\d)\b")
ESTIMATE = re.compile(r"(?:^|[\s(|])~\s*[-−+]?\d")
NUMBER = re.compile(
    r"(?<![A-Za-z0-9_])([−–-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?|[−–-]?\.\d+%?)(?:[eE][−–+-]?\d+)?(?![A-Za-z0-9_])"
)
LABEL_NUMBER = re.compile(
    r"\b(?:study|experiment|exp\.?|task|table|tab\.?|figure|fig\.?|section|sec\.?|part|phase|step|group)\s+$", re.I
)
QUOTED_PHRASE = re.compile(r'"([^"]+)"|(\S+)')
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "by", "did", "do", "does", "for", "from", "had", "has", "have",
    "how", "in", "into", "is", "it", "its", "of", "on", "or", "paper", "papers", "report", "reported", "show", "showed",
    "studies", "study", "that", "the", "their", "them", "these", "they", "this", "to", "was", "were", "what", "which", "with",
})

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS papers (
    name TEXT PRIMARY KEY, file TEXT NOT NULL, title TEXT NOT NULL, authors TEXT NOT NULL,
    published TEXT NOT NULL, year TEXT NOT NULL, doi TEXT NOT NULL, pages INTEGER NOT NULL,
    printed_pages TEXT NOT NULL, abstract TEXT NOT NULL, sha256 TEXT NOT NULL,
    mtime_ns INTEGER NOT NULL, size INTEGER NOT NULL,
    tables_verified INTEGER NOT NULL, tables_doubtful INTEGER NOT NULL,
    figures_count INTEGER NOT NULL, warnings_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper TEXT NOT NULL, kind TEXT NOT NULL, section TEXT NOT NULL,
    page_pdf INTEGER NOT NULL, page_printed TEXT NOT NULL,
    line_start INTEGER NOT NULL, line_end INTEGER NOT NULL,
    status TEXT NOT NULL, warning TEXT NOT NULL,
    context TEXT NOT NULL, text TEXT NOT NULL, image TEXT NOT NULL,
    in_references INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_chunks_paper ON chunks(paper);
CREATE INDEX IF NOT EXISTS idx_chunks_kind ON chunks(kind);
CREATE INDEX IF NOT EXISTS idx_chunks_page ON chunks(paper, page_printed, page_pdf);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    title, context, text,
    content='', tokenize='porter unicode61'
);
CREATE TABLE IF NOT EXISTS visuals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper TEXT NOT NULL, kind TEXT NOT NULL, caption TEXT NOT NULL,
    page_pdf INTEGER NOT NULL, page_printed TEXT NOT NULL,
    line_start INTEGER NOT NULL, line_end INTEGER NOT NULL,
    status TEXT NOT NULL, warning TEXT NOT NULL,
    headers TEXT NOT NULL, markdown TEXT NOT NULL, image TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_visuals_paper ON visuals(paper, kind);
"""


def db_path(folder):
    """Where the local index lives: inside `files/`, so the folder itself still lists only the papers."""
    return Path(folder) / "files" / DB_NAME


def _connect(folder, readonly=False):
    path = db_path(folder).resolve()
    if readonly and path.is_file():
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.OperationalError:
            conn = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
            conn.row_factory = sqlite3.Row
            return conn
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA synchronous=NORMAL")
        _ensure_schema(conn)
        return conn
    except (sqlite3.OperationalError, OSError):
        if path.is_file():
            conn = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
            conn.row_factory = sqlite3.Row
            return conn
        raise


def _ensure_schema(conn):
    try:
        row = conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
        if row and int(row["value"]) == SCHEMA_VERSION:
            return
    except sqlite3.OperationalError:
        pass
    for table in ("chunks_fts", "chunks", "visuals", "papers", "meta"):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.executescript(SCHEMA)
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
    conn.commit()


# ---- Parsing converted Markdown into structured chunks, tables and figures ----

def _frontmatter_end(lines):
    if not lines or lines[0].strip() != "---":
        return 0
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return i + 1
    return 0


def _table_images(folder, name):
    """Map PDF page number -> ordered list of table PNG file names on disk."""
    files = Path(folder) / "files" / name
    found = {}
    if not files.is_dir():
        return found
    for png in sorted(files.glob("page-[0-9][0-9][0-9]-table-*.png")):
        match = re.match(r"page-(\d{3})-table-(\d+)\.png$", png.name)
        if match:
            found.setdefault(int(match[1]), []).append(png.name)
    return found


def _note_status(notes):
    """Status and warning string from blockquote notes right below a table."""
    joined = "\n".join(notes)
    if re.search(r"^Doubtful:", joined, re.M):
        idx = next((i for i, line in enumerate(notes) if line.startswith("Doubtful:")), 0)
        details = [line.lstrip("- ").strip() for line in notes[idx + 1:idx + 3] if line.startswith("-")]
        head = notes[idx] + (" " + "; ".join(details) if details else "")
        return "doubtful", head
    if re.search(r"^Unchecked:", joined, re.M):
        first = next((line for line in notes if line.startswith("Unchecked:")), "Unchecked")
        return "unchecked", first
    if re.search(r"^(?:Missing:|The table's exact printed text)", joined, re.M):
        return "failed", notes[0]
    warn = next((line for line in notes if line.startswith(("Looked at twice", "The PDF's own text is unclear"))), "")
    return "verified", warn


def _consume_notes(lines, i):
    """Consume contiguous blockquote note lines (`> ...`) after a table, allowing single blank lines between notes."""
    notes, end = [], i
    while i < len(lines):
        if not lines[i].strip():
            if i + 1 < len(lines) and lines[i + 1].startswith(">") and not IMAGE_REF.search(lines[i + 1]):
                i += 1
                continue
            break
        if lines[i].startswith(">") and not IMAGE_REF.search(lines[i]):
            notes.append(lines[i][1:].strip())
            i += 1
            end = i
            continue
        break
    return notes, end


def _table_cells(row_line):
    return [c.strip() for c in row_line.strip().strip("|").split("|")]


def _group_label(cells):
    """Detect a table group/section subheader row (e.g. '| **Study 2** | | | |' or repeated full-width colspan)."""
    non_empty = [re.sub(r"\*\*|__", "", c).strip() for c in cells if c.strip()]
    if not non_empty:
        return ""
    # Single non-empty first cell with remaining cells empty (classic Markdown group header row)
    if len(non_empty) == 1 and len(cells) >= 2 and cells[0].strip() and not any(c.strip() for c in cells[1:]):
        return non_empty[0]
    # Repeated identical label across all cells (full-width colspan rendered as plain Markdown)
    if len(cells) >= 2 and len(set(non_empty)) == 1 and len(non_empty) == len(cells):
        return non_empty[0]
    return ""


def _is_sub_header(cells):
    """True for a second header row right below the separator (all non-empty cells bold, e.g. '**M** | **SD**')."""
    non_empty = [c.strip() for c in cells if c.strip()]
    return len(non_empty) >= 2 and all(c.startswith("**") and c.endswith("**") for c in non_empty)


def _table_context(caption, headers, group):
    parts = [p for p in (caption, *headers, f"Group: {group}" if group else "") if p]
    return "\n".join(parts)
def _is_table_start(lines, i):
    return (i + 1 < len(lines) and lines[i].startswith("|") and "|" in lines[i][1:]
            and bool(TABLE_SEP.match(lines[i + 1].strip())))


def _parse_paper(folder, name):
    """Parse `<folder>/<name>.md` and `files/<name>/report.json` into (paper_meta, chunks, visuals)."""
    md_path = Path(folder) / f"{name}.md"
    report_path = Path(folder) / "files" / name / "report.json"
    text_body = md_path.read_text("utf-8", errors="replace")
    lines = text_body.splitlines()
    stat = md_path.stat()
    report = json.loads(report_path.read_text("utf-8")) if report_path.is_file() else {}
    about = report.get("about") or {}
    counts = report.get("counts") or {}
    published = str(about.get("published") or "")
    doi_match = DOI.search(published) or DOI.search("\n".join(lines[:120]))
    year_match = YEAR.search(published) or YEAR.search("\n".join(lines[:80]))
    title = str(about.get("title") or Path(report.get("source") or name).stem)
    meta = {
        "name": name, "file": f"{name}.md", "title": title,
        "authors": str(about.get("below the title") or ""),
        "published": published, "year": year_match[1] if year_match else "",
        "doi": doi_match[1].rstrip(".,;)") if doi_match else "",
        "pages": int(report.get("pages") or 0),
        "printed_pages": str(report.get("printed pages") or ""),
        "abstract": str(about.get("abstract") or about.get("opening") or ""),
        "sha256": str(report.get("sha256") or ""),
        "mtime_ns": stat.st_mtime_ns, "size": stat.st_size,
        "tables_verified": int(counts.get("table verified") or 0),
        "tables_doubtful": int(counts.get("table doubtful") or 0) + int(counts.get("table failed") or 0),
        "figures_count": sum(int(v) for k, v in counts.items() if k.startswith("figure ")),
        "warnings_count": sum(1 for c in report.get("attention") or () if c.get("state") in ("doubtful", "failed", "left out")),
    }
    chunks, visuals_out = _parse_lines(lines, name, _table_images(folder, name))
    return meta, chunks, visuals_out


class _Parser:
    """Line-by-line parser of one paper2ai Markdown file into indexed chunks and visual records."""

    def __init__(self, lines, name, table_imgs):
        self.lines, self.name, self.table_imgs = lines, name, table_imgs
        self.chunks, self.visuals = [], []
        self.page_pdf, self.page_printed = 1, "1"
        self.section, self.in_refs, self.in_abstract = "", False, False
        self.page_scan, self.scan_doubt, self.pending_caption = False, False, ""
        self.table_seen = {}

    def add(self, kind, line_start, line_end, body, *, status="copied", warning="", context="", image=""):
        body = body.strip()
        if body:
            self.chunks.append((self.name, kind, self.section, self.page_pdf, self.page_printed, line_start, line_end,
                                status, warning, context, body, image, int(self.in_refs)))

    def parse(self):
        i, n = _frontmatter_end(self.lines), len(self.lines)
        while i < n:
            stripped = self.lines[i].strip()
            if not stripped:
                i += 1
            elif mark := PAGE_MARK.fullmatch(stripped):
                self.page_pdf, self.page_printed = int(mark[1]), (mark[2] or mark[1]).strip()
                self.page_scan, self.scan_doubt = False, False
                i += 1
            elif heading := HEADING.match(stripped):
                i = self._heading(i, len(heading[1]), heading[2].strip())
            elif _is_table_start(self.lines, i):
                i = self._table(i)
            elif stripped.startswith(">") and IMAGE_REF.search(stripped):
                i = self._figure(i)
            elif stripped.startswith(">"):
                i = self._quote_note(i, stripped[1:].strip())
            elif stripped.startswith("$$"):
                i = self._formula(i, stripped)
            else:
                i = self._text_line(i, stripped)
        return self.chunks, self.visuals

    def _heading(self, i, level, text):
        self.section = text
        if REF_HEADING.match(text):
            self.in_refs, self.in_abstract = True, False
        elif ABSTRACT_HEADING.match(text):
            self.in_refs, self.in_abstract = False, True
        else:
            if level <= 2:
                self.in_refs = False
            self.in_abstract = False
        self.pending_caption = ""
        self.add("title" if level == 1 else "text", i + 1, i + 1, text, context=text)
        return i + 1

    def _table(self, start):
        header, rows, i, n = self.lines[start].strip(), [], start + 2, len(self.lines)
        while i < n and self.lines[i].startswith("|") and "|" in self.lines[i][1:]:
            rows.append((i + 1, self.lines[i].strip()))
            i += 1
        notes, i = _consume_notes(self.lines, i)
        status, warning = _note_status(notes) if notes else ("verified", "")
        caption, self.pending_caption = self.pending_caption, ""
        idx = self.table_seen.get(self.page_pdf, 0)
        self.table_seen[self.page_pdf] = idx + 1
        imgs = self.table_imgs.get(self.page_pdf, ())
        image = imgs[idx] if idx < len(imgs) else ""
        full_md = "\n".join(self.lines[start:i]).strip()
        self.visuals.append((self.name, "table", caption or f"Table on p. {self.page_printed}", self.page_pdf,
                             self.page_printed, start + 1, i, status, warning, header, full_md, image))
        if caption:
            self.add("table_row", start + 1, start + 1, caption, status=status, warning=warning, context=header, image=image)
        headers, group, saw_data = [header], "", False
        for line_no, row_text in rows:
            cells = _table_cells(row_text)
            if label := _group_label(cells):
                group = label
                continue
            if not saw_data and _is_sub_header(cells):
                headers.append(row_text)
                continue
            saw_data = True
            ctx = _table_context(caption, headers, group)
            self.add("table_row", line_no, line_no, row_text, status=status, warning=warning, context=ctx, image=image)
        return i

    def _figure(self, start):
        block, i, n = [], start, len(self.lines)
        while i < n and self.lines[i].startswith(">"):
            block.append(self.lines[i][1:].strip())
            i += 1
        img_match = IMAGE_REF.search(block[0])
        image = Path(unquote(img_match[1])).name if img_match else ""
        body = "\n".join(line for line in block[1:] if line).strip()
        alt = re.search(r"!\[([^\]]*)\]", block[0])
        caption, self.pending_caption = self.pending_caption or (alt[1] if alt else "Figure"), ""
        has_est = bool(ESTIMATE.search(body)) or "estimated" in body.lower()
        status = "estimated" if has_est else "described"
        warning = "Values with ~ are read off an axis" if has_est else ""
        self.visuals.append((self.name, "figure", caption, self.page_pdf, self.page_printed,
                             start + 1, i, status, warning, "", "\n".join(block), image))
        self.add("figure", start + 1, i, body or caption, status=status, warning=warning, context=caption, image=image)
        return i

    def _quote_note(self, i, note):
        if note.startswith("This page is a scan"):
            self.page_scan, self.scan_doubt = True, "hard to read" in note.lower()
            return i + 1
        if note.startswith(("Missing:", "The table's exact printed text")):
            start, block, i, n = i, [note], i + 1, len(self.lines)
            while i < n and (self.lines[i].startswith(">") or self.lines[i].startswith("```")):
                block.append(self.lines[i].lstrip(">").strip())
                i += 1
            self.add("table_row", start + 1, i, "\n".join(block), status="failed", warning=note, context=self.pending_caption)
            self.pending_caption = ""
            return i
        return i + 1

    def _formula(self, start, stripped):
        block, i, n = [stripped], start + 1, len(self.lines)
        if not (stripped.endswith("$$") and len(stripped) > 2):
            while i < n:
                block.append(self.lines[i])
                if self.lines[i].strip().endswith("$$"):
                    i += 1
                    break
                i += 1
        self.add("formula", start + 1, i, "\n".join(block), status="matching", context=self.section)
        self.pending_caption = ""
        return i

    def _text_line(self, i, stripped):
        inline = PAGE_MARK.findall(stripped)
        clean = PAGE_MARK.sub(" ", stripped).strip()
        self.pending_caption = clean if TABLE_CAPTION.match(clean) or FIGURE_CAPTION.match(clean) else ""
        kind = ("reference" if self.in_refs else "footnote" if clean.startswith("[Footnote]")
                else "abstract" if self.in_abstract else "text")
        has_q = "[?]" in clean or "[unreadable]" in clean
        status = "doubtful" if (has_q or self.scan_doubt) else "unchecked" if self.page_scan else "copied"
        warning = "Scanned page: verify against PDF" if (self.page_scan or has_q) else ""
        self.add(kind, i + 1, i + 1, clean, status=status, warning=warning, context=self.section)
        if inline:
            last_pdf, last_printed = inline[-1]
            self.page_pdf, self.page_printed = int(last_pdf), (last_printed or last_pdf).strip()
        return i + 1


def _parse_lines(lines, name, table_imgs):
    return _Parser(lines, name, table_imgs).parse()


# ---- Sync & Cross-paper Citations ----

def sync(folder):
    """Incrementally update `files/library.db` for all converted papers in `folder`. Returns summary stats."""
    folder = Path(folder)
    start = time.monotonic()
    disk = {}
    for report in folder.glob("files/*/report.json"):
        name = report.parent.name
        md = folder / f"{name}.md"
        if md.is_file():
            st = md.stat()
            disk[name] = (st.st_mtime_ns, st.st_size)
    with closing(_connect(folder)) as conn:
        known = {r["name"]: (r["mtime_ns"], r["size"]) for r in conn.execute("SELECT name, mtime_ns, size FROM papers")}
        removed = sorted(set(known) - set(disk))
        updated = sorted(name for name, sig in disk.items() if known.get(name) != sig)
        if removed or updated:
            try:
                for name in removed + updated:
                    _delete_paper(conn, name)
                for name in updated:
                    meta, chunks, visuals_out = _parse_paper(folder, name)
                    _insert_paper(conn, meta, chunks, visuals_out)
                conn.commit()
            except sqlite3.OperationalError:
                pass
        totals = conn.execute(
            "SELECT (SELECT COUNT(*) FROM papers) AS papers, (SELECT COUNT(*) FROM chunks) AS chunks, "
            "(SELECT COUNT(*) FROM visuals) AS visuals"
        ).fetchone()
        return {**dict(totals), "updated": len(updated), "removed": len(removed),
                "ms": round((time.monotonic() - start) * 1000, 1)}


def _delete_paper(conn, name):
    rows = conn.execute("SELECT id, (SELECT title FROM papers WHERE papers.name = chunks.paper) AS title, "
                        "context, text FROM chunks WHERE paper = ?", (name,)).fetchall()
    for row in rows:
        conn.execute(
            "INSERT INTO chunks_fts(chunks_fts, rowid, title, context, text) VALUES('delete', ?, ?, ?, ?)",
            (row["id"], row["title"] or "", row["context"], row["text"]),
        )
    conn.execute("DELETE FROM chunks WHERE paper = ?", (name,))
    conn.execute("DELETE FROM visuals WHERE paper = ?", (name,))
    conn.execute("DELETE FROM papers WHERE name = ?", (name,))


def _insert_paper(conn, meta, chunks, visuals_out):
    conn.execute(
        "INSERT INTO papers(name, file, title, authors, published, year, doi, pages, printed_pages, abstract, sha256, "
        "mtime_ns, size, tables_verified, tables_doubtful, figures_count, warnings_count) "
        "VALUES (:name, :file, :title, :authors, :published, :year, :doi, :pages, :printed_pages, :abstract, :sha256, "
        ":mtime_ns, :size, :tables_verified, :tables_doubtful, :figures_count, :warnings_count)",
        meta,
    )
    title = meta["title"]
    for chunk in chunks:
        cur = conn.execute(
            "INSERT INTO chunks(paper, kind, section, page_pdf, page_printed, line_start, line_end, "
            "status, warning, context, text, image, in_references) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            chunk,
        )
        conn.execute(
            "INSERT INTO chunks_fts(rowid, title, context, text) VALUES (?, ?, ?, ?)",
            (cur.lastrowid, title, chunk[9], chunk[10]),
        )
    conn.executemany(
        "INSERT INTO visuals(paper, kind, caption, page_pdf, page_printed, line_start, line_end, "
        "status, warning, headers, markdown, image) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        visuals_out,
    )


# ---- Querying & Deterministic Verification ----

def _fts_tokens(raw):
    tokens = []
    for phrase, word in QUOTED_PHRASE.findall(raw):
        if phrase:
            clean = phrase.replace('"', "").strip()
            if clean:
                tokens.append((f'"{clean}"', True))
        else:
            clean = word.replace('"', "").strip(",.;:!?()[]{}")
            if not clean:
                continue
            safe = f'"{clean}"' if re.search(r"[^A-Za-z0-9_]", clean) else clean
            tokens.append((safe, clean.lower() not in STOPWORDS))
    return tokens


def _fts_queries(raw):
    """Build strict AND query first, then content-word OR fallback so natural questions still return ranked hits."""
    tokens = _fts_tokens(raw)
    if not tokens:
        return []
    strict = " ".join(tok for tok, _ in tokens)
    content = [tok for tok, keep in tokens if keep] or [tok for tok, _ in tokens]
    queries = [strict]
    if len(content) > 1:
        and_content = " ".join(content)
        if and_content != strict:
            queries.append(and_content)
        queries.append(" OR ".join(content))
    return queries


def _kind_filter(kind):
    if not kind or kind == "all":
        return None
    mapping = {"table": ("table_row",), "tables": ("table_row",), "figure": ("figure",), "figures": ("figure",),
               "text": ("text", "abstract", "title", "footnote"), "formula": ("formula",), "reference": ("reference",)}
    return mapping.get(kind.lower(), (kind.lower(),))


def _rank_key(hit, q_terms=()):
    """Prefer data-bearing table rows, figures, and substantive sentences over bare 2-word headings.
    On multi-term queries, reward hits that match more distinct query terms."""
    kind, body = hit["kind"], hit["text"]
    is_bare = kind in ("text", "title") and len(body) < 35 and not any(c.isdigit() for c in body)
    kind_boost = 1.6 if kind == "table_row" else 1.4 if kind == "figure" else 0.25 if is_bare else 1.0
    num_boost = 1.15 if any(c.isdigit() for c in body) else 1.0
    score = -hit.get("rank", 0.0) * kind_boost * num_boost
    if len(q_terms) >= 3:
        hay = f"{hit.get('context', '')} {body}".lower()
        matched = sum(1 for t in q_terms if t in hay)
        score *= (1.0 + 0.35 * matched)
    return score


def _diversify(rows, limit, max_per_paper, q_terms=()):
    """Rerank candidates so one thesis/paper cannot crowd out all other matching papers."""
    ranked = sorted(rows, key=lambda r: _rank_key(r, q_terms), reverse=True)
    if not max_per_paper:
        return ranked[:limit]
    out, seen = [], {}
    for row in ranked:
        n = seen.get(row["paper"], 0)
        if n < max_per_paper:
            out.append(row)
            seen[row["paper"]] = n + 1
            if len(out) >= limit:
                break
    return out


def search(folder, query, *, kind="all", paper="", include_refs=False, limit=12, max_per_paper=0):
    """Instant local BM25 search across all converted papers in `folder` (0 AI tokens)."""
    t0 = time.monotonic()
    sync(folder)
    queries = _fts_queries(query)
    if not queries:
        return {"query": query, "hits": [], "ms": round((time.monotonic() - t0) * 1000, 1), "total_papers": 0}
    kinds = _kind_filter(kind)
    paper_stem = paper.removesuffix(".md") if paper else ""
    per_paper = max_per_paper if max_per_paper else (0 if paper_stem else 2)
    fetch_limit = max(limit * 10, 80) if per_paper else max(limit * 3, 24)
    where = []
    params = []
    if kinds:
        where.append(f"c.kind IN ({','.join('?' * len(kinds))})")
        params.extend(kinds)
    if paper_stem:
        where.append("(c.paper = ? OR p.file = ?)")
        params.extend([paper_stem, paper])
    if not include_refs and kind != "reference":
        where.append("c.in_references = 0 AND c.kind != 'reference'")
    extra_sql = (" AND " + " AND ".join(where)) if where else ""
    sql = (
        "SELECT c.id, c.paper, p.file, p.title, p.authors, p.year, c.kind, c.section, "
        "c.page_pdf, c.page_printed, c.line_start, c.line_end, c.status, c.warning, "
        "c.context, c.text, c.image, bm25(chunks_fts, 1.5, 1.4, 1.2) AS rank "
        "FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid JOIN papers p ON p.name = c.paper "
        f"WHERE chunks_fts MATCH ?{extra_sql} ORDER BY rank LIMIT ?"
    )
    hits = []
    q_terms = tuple({w for w in re.findall(r"[a-z0-9]{2,}", query.lower()) if w not in STOPWORDS})
    with closing(_connect(folder, readonly=True)) as conn:
        total_papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
        for fts_q in queries:
            try:
                rows = conn.execute(sql, [fts_q, *params, fetch_limit]).fetchall()
            except sqlite3.OperationalError:
                continue
            if rows:
                hits = _diversify([dict(r) for r in rows], limit, per_paper, q_terms)
                break
        if not hits:
            # Literal substring fallback (handles symbols like "−0.34", "p < 0.05", "χ²" that tokenizers split)
            needle = query.strip().strip('"')
            if needle:
                like_sql = (
                    "SELECT c.id, c.paper, p.file, p.title, p.authors, p.year, c.kind, c.section, "
                    "c.page_pdf, c.page_printed, c.line_start, c.line_end, c.status, c.warning, "
                    "c.context, c.text, c.image, -1.0 AS rank "
                    "FROM chunks c JOIN papers p ON p.name = c.paper "
                    f"WHERE (c.text LIKE ? OR c.context LIKE ?){extra_sql} LIMIT ?"
                )
                pat = f"%{needle}%"
                rows = [dict(r) for r in conn.execute(like_sql, [pat, pat, *params, fetch_limit]).fetchall()]
                hits = _diversify(rows, limit, per_paper, q_terms)
    return {"query": query, "hits": hits, "ms": round((time.monotonic() - t0) * 1000, 1), "total_papers": total_papers}


def survey(folder, query, *, max_papers=25):
    """Exhaustive paper-grouped digest of EVERY matching paper in `folder` in one $0 local call.
    Returns all matching paper files (`all_files`) and limits only the detailed cards (`papers`) to `max_papers`."""
    t0 = time.monotonic()
    sync(folder)
    with closing(_connect(folder, readonly=True)) as conn:
        total_papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    res = search(folder, query, limit=max(total_papers * 4, 200), max_per_paper=4)
    q_terms = {w for w in re.findall(r"[a-z0-9]{3,}", query.lower()) if w not in STOPWORDS}
    grouped = {}
    for hit in res["hits"]:
        grouped.setdefault(hit["paper"], []).append(hit)

    def _paper_score(pair):
        hits = pair[1]
        hay = " ".join(f"{h['title']} {h['context']} {h['text']}" for h in hits).lower()
        distinct = sum(1 for t in q_terms if t in hay)
        best_rank = max(_rank_key(h) for h in hits)
        return (distinct, best_rank)

    ranked_papers = sorted(grouped.items(), key=_paper_score, reverse=True)
    all_files, papers_out = [], []
    with closing(_connect(folder, readonly=True)) as conn:
        meta_by_name = {r["name"]: dict(r) for r in conn.execute("SELECT * FROM papers")}
        for stem, _ in ranked_papers:
            meta = meta_by_name[stem]
            all_files.append({"file": meta["file"], "year": meta["year"], "title": meta["title"]})
        for stem, hits in ranked_papers[:max_papers]:
            meta = meta_by_name[stem]
            sample = conn.execute(
                "SELECT page_printed, text FROM chunks WHERE paper = ? AND in_references = 0 "
                "AND kind IN ('abstract', 'text') AND (LOWER(text) LIKE '%participant%' OR LOWER(text) LIKE '%subject%' "
                "OR text LIKE '%N =%' OR text LIKE '%n =%') LIMIT 8",
                (stem,),
            ).fetchall()
            sample_line = next((f"(p. {r['page_printed']}) {r['text'][:180]}" for r in sample
                                if SAMPLE_HINT.search(r["text"]) and any(c.isdigit() for c in r["text"])), "")
            best_table = next((h for h in hits if h["kind"] == "table_row"), None)
            best_fig = next((h for h in hits if h["kind"] == "figure"), None)
            best_text = next((h for h in hits if h["kind"] in ("text", "abstract") and len(h["text"]) >= 35), hits[0])
            papers_out.append({
                "file": meta["file"], "title": meta["title"], "year": meta["year"], "pages": meta["pages"],
                "tables_verified": meta["tables_verified"], "tables_doubtful": meta["tables_doubtful"],
                "figures_count": meta["figures_count"], "sample": sample_line,
                "table_hit": best_table, "figure_hit": best_fig, "text_hit": best_text,
            })
    return {"query": query, "matched_papers": len(ranked_papers), "shown_papers": len(papers_out),
            "total_papers": total_papers, "all_files": all_files, "papers": papers_out,
            "ms": round((time.monotonic() - t0) * 1000, 1)}


def _read_visuals_slice(conn, stem, kind, page):
    vkind = "table" if kind.startswith("table") else "figure"
    v_clauses, v_params = ["paper = ?", "kind = ?"], [stem, vkind]
    if page:
        v_clauses.append("(page_printed = ? OR CAST(page_pdf AS TEXT) = ?)")
        v_params.extend([str(page), str(page)])
    rows = conn.execute(f"SELECT * FROM visuals WHERE {' AND '.join(v_clauses)} ORDER BY line_start", v_params).fetchall()
    blocks = []
    for r in rows:
        block = f"### {r['caption']} (printed p. {r['page_printed']}, status: {r['status']})\n{r['markdown']}"
        if vkind == "table":
            notes = conn.execute(
                "SELECT text FROM chunks WHERE paper = ? AND page_pdf = ? AND line_start > ? "
                "AND line_start <= ? AND kind IN ('text', 'footnote') ORDER BY line_start LIMIT 3",
                (stem, r["page_pdf"], r["line_end"], r["line_end"] + 4),
            ).fetchall()
            note_lines = [n["text"] for n in notes
                          if re.match(r"^(?:Note[s.: ]|\[Footnote\]|[*†‡§¶]|\([a-z]\)|[a-z]\s)", n["text"], re.I)]
            if note_lines:
                block += "\n" + "\n".join(f"Note: {line}" for line in note_lines)
        blocks.append(block)
    return {"paper": f"{stem}.md", "count": len(blocks), "content": "\n\n".join(blocks)}


def read_slice(folder, paper, *, page="", section="", kind="", lines=""):
    """Read only the requested page, section, tables/figures, or line range of a paper (keeps AI token usage tiny)."""
    sync(folder)
    stem = paper.removesuffix(".md")
    md_path = Path(folder) / f"{stem}.md"
    if not md_path.is_file():
        raise FileNotFoundError(f"No converted paper {stem}.md in {folder}")
    if lines:
        start_s, _, end_s = lines.partition(":")
        start = max(1, int(start_s))
        all_lines = md_path.read_text("utf-8", errors="replace").splitlines()
        end = min(len(all_lines), int(end_s) if end_s else start + 40)
        return {"paper": f"{stem}.md", "lines": f"{start}-{end}",
                "content": "\n".join(f"{n}: {all_lines[n - 1]}" for n in range(start, end + 1))}
    with closing(_connect(folder, readonly=True)) as conn:
        if kind in ("table", "tables", "figure", "figures"):
            return _read_visuals_slice(conn, stem, kind, page)
        clauses, params = ["paper = ?"], [stem]
        if page:
            clauses.append("(page_printed = ? OR CAST(page_pdf AS TEXT) = ?)")
            params.extend([str(page), str(page)])
        if section:
            clauses.append("LOWER(section) LIKE ?")
            params.append(f"%{section.lower()}%")
        rows = conn.execute(
            f"SELECT page_printed, section, kind, status, warning, context, text, image, line_start FROM chunks "
            f"WHERE {' AND '.join(clauses)} ORDER BY line_start",
            params,
        ).fetchall()
        out, last_page, last_ctx = [], None, ""
        for r in rows:
            if r["page_printed"] != last_page:
                out.append(f"<!-- printed p. {r['page_printed']} -->")
                last_page = r["page_printed"]
            if r["kind"] == "table_row" and r["context"] != last_ctx:
                out.append(r["context"])
                if r["warning"]:
                    out.append(f"[WARNING: {r['warning']}]")
                last_ctx = r["context"]
            elif r["kind"] == "figure":
                img = f" | image: files/{stem}/{r['image']}" if r["image"] else ""
                out.append(f"[Figure: {r['context']} | status: {r['status']}{img}]")
                last_ctx = ""
            elif r["kind"] != "table_row":
                last_ctx = ""
            out.append(f"L{r['line_start']}: {r['text']}")
        return {"paper": f"{stem}.md", "chunks": len(rows), "content": "\n".join(out)}


# ---- On and off, for each folder ----

def is_on(folder):
    return db_path(folder).is_file()


def is_wanted(folder):
    """Without being asked: from many papers on, unless somebody turned it off here."""
    return not _refused(folder).exists() and sum(1 for _ in Path(folder).glob("files/*/report.json")) >= MANY


def _refused(folder):
    return Path(folder) / "files" / "search-is-off"


def allow(folder):
    """Let the number of papers decide again."""
    _refused(folder).unlink(missing_ok=True)


def turn_on(folder):
    allow(folder)
    return sync(folder)


def turn_off(folder):
    db_path(folder).unlink(missing_ok=True)
    if _refused(folder).parent.is_dir():
        _refused(folder).touch()
