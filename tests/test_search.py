"""Search in a folder of converted papers, its switch, and a cheaper model that reads first."""
import http.client
import json
import re
import threading

import pytest
from conftest import FakeReader
from PIL import Image

from paper2ai import app, cli, convert, index, library, overview, pdf, readers, visuals
from paper2ai.visuals import Reading

SAMPLE_A_MD = """---
source: "alpha2023.pdf"
pages: 3
converter: paper2ai 0.1.0, reader claude
printed pages: 2121–2123
---

<!-- page 1, printed 2121 -->

# Cognitive Load in AR Interfaces

Ada Lovelace, Alan Turing

Journal of Cognition 2023 · 10.1000/j.cog.2023.001

## Abstract

We recruited 64 participants to test cognitive load across two conditions.
The experimental group showed a correlation of −0.34 and rated package quantity higher (U = 202.5, p = 0.03).

<!-- page 2, printed 2122 -->

## 2. Results

Table 1. Choices by group and nutritional level

| Product | Level | Group | Count |
| --- | --- | --- | --- |
| **Task 3** |  |  |  |
| Granola bars | High | Experimental | 22 |
| Granola bars | High | Control | 9 |
| Correlation | Overall | All | −0.34 |

Table 2. Noisy sensor readings

| Sensor | Mean | SD |
| --- | --- | --- |
| Eye tracker | 41.2 | 5.1 |

> Doubtful: this table does not fully match the PDF's own text:
> - row 2, column 2: printed '41.8' differs from '41.2'

Figure 1. Reaction time across trials

> ![Figure 1](<files/alpha2023/page-002-figure-1.png>)
>
> Grouped bar chart comparing reaction times.
> | Trial | Time (ms) |
> | --- | --- |
> | Baseline | ~420 |

<!-- page 3, printed 2123 -->

## 3. Limitations

A key limitation is the small sample size of 64 university students.

## References

- Grace Hopper (2022). Memory Systems for Academic Reading. 10.1000/j.mem.2022.009
"""

SAMPLE_B_MD = """---
source: "hopper2022.pdf"
pages: 2
converter: paper2ai 0.1.0, reader claude
printed pages: 10–11
---

<!-- page 1, printed 10 -->

# Memory Systems for Academic Reading

Grace Hopper

Annual Review of Reading 2022 · 10.1000/j.mem.2022.009

## Abstract

We evaluated persistent research ledgers across 120 researchers and observed a 42% reduction in re-reading time.

<!-- page 2, printed 11 -->

## 2. Findings

Participants retrieved verified citations in 8.5 seconds on average.
"""


def _write_library(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for stem, md, about, counts, pngs in (
        ("alpha2023", SAMPLE_A_MD,
         {"title": "Cognitive Load in AR Interfaces", "below the title": "Ada Lovelace, Alan Turing",
          "published": "Journal of Cognition 2023 · 10.1000/j.cog.2023.001",
          "abstract": "We recruited 64 participants to test cognitive load across two conditions. "
                      "The experimental group showed a correlation of −0.34 and rated package quantity higher (U = 202.5, p = 0.03)."},
         {"table verified": 1, "table doubtful": 1, "figure unchecked": 1},
         ["page-002-table-1.png", "page-002-table-2.png", "page-002-figure-1.png"]),
        ("hopper2022", SAMPLE_B_MD,
         {"title": "Memory Systems for Academic Reading", "below the title": "Grace Hopper",
          "published": "Annual Review of Reading 2022 · 10.1000/j.mem.2022.009",
          "abstract": "We evaluated persistent research ledgers across 120 researchers and observed a 42% reduction in re-reading time."},
         {}, []),
    ):
        (folder / f"{stem}.md").write_text(md, "utf-8")
        fdir = folder / "files" / stem
        fdir.mkdir(parents=True, exist_ok=True)
        report = {"source": f"{stem}.pdf", "sha256": stem * 8, "pages": 3 if stem == "alpha2023" else 2,
                  "version": "0.1.0", "reader": "claude", "counts": counts, "attention": [], "about": about,
                  "printed pages": "2121–2123" if stem == "alpha2023" else "10–11"}
        (fdir / "report.json").write_text(json.dumps(report), "utf-8")
        for png in pngs:
            Image.new("RGB", (20, 20), "white").save(fdir / png, "PNG")
    return folder


def test_index_sync_search_headers_and_warnings(tmp_path):
    lib = _write_library(tmp_path / "lib")
    stats = index.sync(lib)
    assert stats["papers"] == 2 and stats["updated"] == 2
    # Second sync with no file changes does zero re-parsing
    again = index.sync(lib)
    assert again["updated"] == 0 and again["removed"] == 0

    # Searching for a table value preserves column headers, group header, printed page, and cropped PNG link
    res = index.search(lib, "Granola bars Experimental")
    assert res["hits"]
    top = res["hits"][0]
    assert top["file"] == "alpha2023.md" and top["page_printed"] == "2122" and top["kind"] == "table_row"
    assert top["status"] == "verified" and "| Product | Level | Group | Count |" in top["context"]
    assert "Group: Task 3" in top["context"]
    assert top["image"] == "page-002-table-1.png"

    # Doubtful table warning is preserved on search hits
    doubt = index.search(lib, "Eye tracker 41.2", kind="table")["hits"][0]
    assert doubt["status"] == "doubtful" and "41.8" in doubt["warning"]

    # Figure hits preserve ~ estimated status and image link
    fig = index.search(lib, "Reaction time Baseline", kind="figure")["hits"][0]
    assert fig["status"] == "estimated" and fig["image"] == "page-002-figure-1.png"

    # References are excluded by default, included when include_refs=True
    assert not any(h["paper"] == "alpha2023" for h in index.search(lib, "10.1000/j.mem.2022.009")["hits"])
    assert any(h["paper"] == "alpha2023" and h["kind"] == "reference"
               for h in index.search(lib, "10.1000/j.mem.2022.009", include_refs=True)["hits"])

    # Survey returns exact total matched count, all_files list, and detailed cards limited by max_papers
    surv = index.survey(lib, "Granola bars")
    assert surv["matched_papers"] == 1 and surv["shown_papers"] == 1 and len(surv["all_files"]) == 1
    assert surv["papers"][0]["file"] == "alpha2023.md" and surv["papers"][0]["table_hit"]["page_printed"] == "2122"
    surv_cap = index.survey(lib, "participants", max_papers=1)
    assert surv_cap["matched_papers"] == 2 and surv_cap["shown_papers"] == 1 and len(surv_cap["all_files"]) == 2


def test_read_slice_by_page_section_tables_and_lines(tmp_path):
    lib = _write_library(tmp_path / "lib")
    page_slice = index.read_slice(lib, "alpha2023", page="2123")
    assert "small sample size of 64" in page_slice["content"] and "Granola bars" not in page_slice["content"]
    tables_slice = index.read_slice(lib, "alpha2023", kind="tables")
    assert tables_slice["count"] == 2 and "Granola bars" in tables_slice["content"]
    # --tables and --figures combine cleanly with --page, and --page includes figure headers & table warnings
    figs_p2 = index.read_slice(lib, "alpha2023", kind="figures", page="2122")
    assert figs_p2["count"] == 1 and "Reaction time" in figs_p2["content"]
    page2 = index.read_slice(lib, "alpha2023", page="2122")
    assert "[Figure:" in page2["content"] and "[WARNING:" in page2["content"]
    sec_slice = index.read_slice(lib, "alpha2023", section="Limitations")
    assert "64 university students" in sec_slice["content"]


# ---- The switch ----

def test_the_first_file_speaks_of_search_only_while_it_is_on(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(index, "MANY", 2)
    lib = _write_library(tmp_path / "lib")
    first = overview.write(lib)
    assert "find ." not in first.read_text("utf-8")

    assert cli.main(["index", str(lib)]) == 0
    words = first.read_text("utf-8")
    assert "find ." in words and "read the paragraph" in words and "| File |" not in words          # short: every step reads it again
    listed = (lib / overview.PAPERS).read_text("utf-8")
    start, end = map(int, re.search(r"lines (\d+) to (\d+)", listed).groups())
    assert len(rows := listed.splitlines()[start - 1:end]) == 2 and all(r.startswith("| ") and ".md" in r for r in rows)
    assert cli.main(["index", str(lib), "--off"]) == 0
    assert "find ." not in first.read_text("utf-8") and "| File |" in first.read_text("utf-8") and not index.is_on(lib)


def test_ai_apps_are_told_of_search_in_the_files_they_read_by_themselves(tmp_path, monkeypatch):
    monkeypatch.setattr(index, "MANY", 2)
    lib = _write_library(tmp_path / "lib")
    (lib / "AGENTS.md").write_text("My own rules", "utf-8")
    cli.main(["index", str(lib)])
    assert "find ." in (lib / "CLAUDE.md").read_text("utf-8") and "ask the search" in (lib / "CLAUDE.md").read_text("utf-8")
    assert (lib / "AGENTS.md").read_text("utf-8") == "My own rules"

    cli.main(["index", str(lib), "--off"])
    assert not (lib / "CLAUDE.md").exists() and (lib / "AGENTS.md").read_text("utf-8") == "My own rules"


def test_a_search_in_a_folder_without_it_says_how_to_turn_it_on(tmp_path, capsys):
    lib = _write_library(tmp_path / "lib")
    assert cli.main(["find", str(lib), "Granola"]) == 2
    assert "paper2ai index" in capsys.readouterr().err and not index.is_on(lib)


def test_find_survey_and_read_in_the_terminal(tmp_path, capsys):
    lib = _write_library(tmp_path / "lib")
    cli.main(["index", str(lib)])
    assert cli.main(["find", str(lib), "Granola", "bars"]) == 0
    assert "alpha2023.md" in capsys.readouterr().out
    assert cli.main(["survey", str(lib), "participants"]) == 0
    assert "hopper2022.md" in capsys.readouterr().out
    assert cli.main(["read", str(lib), "alpha2023.md", "--lines", "1:3"]) == 0
    assert "alpha2023.pdf" in capsys.readouterr().out


def test_the_switch_of_the_page_reaches_all_folders_and_later_papers(tmp_path, monkeypatch):
    monkeypatch.setattr(index, "MANY", 2)
    monkeypatch.setenv("PAPER2AI_HOME", str(tmp_path / "home"))
    one, two = _write_library(tmp_path / "one"), _write_library(tmp_path / "two")
    library.note(one)
    library.set_search(True)
    library.note(two)
    library.list_all(two)
    assert library.has_search() and index.is_on(one) and index.is_on(two)

    library.set_search(False)
    assert not library.has_search() and not index.is_on(one) and not index.is_on(two)


def test_the_switch_leaves_small_folders_without_a_search(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER2AI_HOME", str(tmp_path / "home"))
    small = _write_library(tmp_path / "small")
    library.note(small)
    library.set_search(False)
    library.set_search(True)
    assert library.has_search() and not index.is_on(small)


def test_the_page_turns_search_on_and_off(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER2AI_HOME", str(tmp_path / "home"))
    server, jobs, address = app.make_server(tmp_path, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    root = "/" + address.split("/", 3)[3]

    def send(method, path):
        link = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        link.request(method, root + path, headers={"X-Paper2AI": "1"})
        reply = link.getresponse()
        return reply.status, json.loads(reply.read())
    try:
        assert send("POST", "api/search/on")[0] == 200 and send("GET", "api/papers")[1]["has_search"] is True
        assert send("POST", "api/search/off")[0] == 200 and send("GET", "api/papers")[1]["has_search"] is False
        assert send("POST", "api/search/maybe")[0] == 404
    finally:
        jobs.stop()
        server.shutdown()
        server.server_close()


# ---- A cheaper model first ----

def test_the_stronger_model_reads_a_table_only_when_the_check_finds_a_fault():
    words = [pdf.Word("Group", (10, 10, 60, 22), 10, 0, False, False, False),
             pdf.Word("N", (90, 10, 105, 22), 10, 0, False, False, False),
             pdf.Word("AR", (10, 30, 35, 42), 10, 0, False, False, False),
             pdf.Word("22", (90, 30, 108, 42), 10, 0, False, False, False)]
    good_html = "<table><tr><th>Group</th><th>N</th></tr><tr><td>AR</td><td>22</td></tr></table>"
    bad_html = "<table><tr><th>Group</th><th>N</th></tr><tr><td>AR</td><td>27</td></tr></table>"

    # Case 1: Cheap reader gets table right
    cheap = FakeReader(html=[{"html": good_html, "notes": ""}])
    strong = FakeReader(html=[{"html": good_html, "notes": ""}])
    reading = visuals.read_table(cheap, Image.new("RGB", (200, 100), "white"), words, set(), then=strong)
    assert reading.state == "verified" and cheap.calls == 1 and strong.calls == 0

    # Case 2: Cheap reader makes a digit mistake (27 instead of 22)
    cheap2 = FakeReader(html=[{"html": bad_html, "notes": ""}])
    strong2 = FakeReader(html=[{"html": good_html, "notes": ""}])
    reading2 = visuals.read_table(cheap2, Image.new("RGB", (200, 100), "white"), words, set(), then=strong2)
    assert reading2.state == "verified" and cheap2.calls == 1 and strong2.calls == 1 and "| 22 |" in reading2.markdown


def _paper_with(first, reader):
    paper = object.__new__(convert._Paper)
    paper.first, paper.reader = first, reader
    return paper


@pytest.mark.parametrize(("state", "asked"), [("matching", ["cheap"]), ("unchecked", ["cheap"]), ("doubtful", ["cheap", "strong"]),
                                              ("failed", ["cheap", "strong"])])
def test_the_stronger_model_reads_again_only_what_is_in_doubt(state, asked):
    seen = []

    def read(reader, _picture):
        seen.append(reader)
        return Reading(reader, state if reader == "cheap" else "matching")
    reading = _paper_with("cheap", "strong").twice(read, None)
    assert seen == asked and reading.markdown == asked[-1]


def test_a_figure_goes_to_the_stronger_model_at_once(monkeypatch):
    monkeypatch.setattr(visuals, "read_figure", lambda reader, _picture: Reading(reader, "unchecked"))
    assert _paper_with("cheap", "strong").twice(visuals.read_figure, None).markdown == "strong"


def test_only_the_formulas_in_doubt_are_read_again_and_stay_in_their_place():
    def read(reader, pictures, _printed):
        return [Reading(f"{reader} {p}", "doubtful" if reader == "cheap" and p == 2 else "matching") for p in pictures]
    found = _paper_with("cheap", "strong").twice(read, [1, 2, 3], ["", "", ""])
    assert [reading.markdown for reading in found] == ["cheap 1", "strong 2", "cheap 3"]


def test_a_second_answer_that_failed_does_not_replace_the_first():
    paper = _paper_with("cheap", "strong")
    reading = paper.twice(lambda reader, _: Reading(reader, "doubtful" if reader == "cheap" else "failed"), None)
    assert reading.markdown == "cheap"


def test_the_cheaper_model_is_always_of_the_same_company():
    claude = readers.APPS["claude"]()
    first = readers.beside(claude)
    assert type(first) is type(claude) and first.model == "claude-haiku-5-5:low" and first.cancel is claude.cancel
    assert readers.beside(readers.APPS["codex"]()) is None


def test_what_two_models_used_is_added_up():
    assert convert._together([{"a": {"answers": 1, "input": 5}}, {"a": {"answers": 2, "input": 1}, "b": {"answers": 1}}]) \
        == {"a": {"answers": 3, "input": 6}, "b": {"answers": 1}}


def test_with_few_papers_an_ai_is_not_sent_to_the_search(tmp_path):
    """With six papers it cost as much as reading, and a small AI was a little less right."""
    lib = _write_library(tmp_path / "lib")
    assert cli.main(["index", str(lib)]) == 0 and index.is_on(lib)
    told = (lib / "CLAUDE.md").read_text("utf-8")
    assert "find ." not in (lib / overview.NAME).read_text("utf-8") and "find ." not in told
    assert "need not read that file too" in told and "alpha2023.md" in told            # but it is told how to read them
    assert index.search(lib, "participants")["hits"]          # whoever wants it can still use it


def test_search_comes_on_by_itself_with_many_papers_and_stays_off_when_refused(tmp_path, monkeypatch):
    lib = _write_library(tmp_path / "lib")
    assert not index.is_wanted(lib)                              # two papers are few
    monkeypatch.setattr(index, "MANY", 2)
    assert index.is_wanted(lib)
    assert cli.main(["index", str(lib), "--off"]) == 0 and not index.is_wanted(lib) and not index.is_on(lib)
    library.list_all(lib)
    assert not index.is_on(lib)                                  # a later conversion does not turn it on again
    assert cli.main(["index", str(lib)]) == 0 and index.is_on(lib) and index.is_wanted(lib)
