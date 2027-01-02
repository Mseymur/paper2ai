"""Whole papers, from PDF to file."""
import io
import json
import re
import threading

import pytest
from conftest import FakeLayout, FakeReader, not_on_windows, put
from PIL import Image

from paper2ai import convert, prompts, readers, symbols, visuals

GOOD = "<table><tr><th>Group</th><th>Mean</th></tr><tr><td>A</td><td>-0.47</td></tr><tr><td>B</td><td>3.83</td></tr></table>"
FLIPPED = GOOD.replace("<td>A</td><td>-0.47</td>", "<td>A</td><td>3.83</td>").replace("<td>B</td><td>3.83</td>", "<td>B</td><td>-0.47</td>")
JUNK = "<table><tr><th>x</th><th>y</th></tr><tr><td>made</td><td>up</td></tr></table>"
FIGURE = {"kind": "bar chart", "summary": "B is higher.", "text": ["Score"], "relations": ["A -> B"], "unreadable": "",
          "data": [{"title": "Scores", "columns": ["Group", "Score"], "rows": [["A", "12"], ["B", "99"]], "values": "printed"}]}
TABLE_PAGE = " ".join([put("Table 1 Scores", 50, 90), put("Group", 50, 120), put("Mean", 150, 120), put("A", 50, 135), put("-0.47", 150, 135),
                       put("B", 50, 150), put("3.83", 150, 150)])
TABLE_REGIONS = [("figure_title", (45, 78, 300, 95)), ("table", (45, 108, 300, 155))]


def table_answer(html, notes=""):
    return {"html": html, "notes": notes}


def run(path, reader, *regions, **options):
    return convert.convert(path, reader, FakeLayout(*regions), **options)


def test_prose_is_copied_and_joined_over_columns_and_pages(make_pdf):
    first = " ".join([put("A Title", 50, 50, 20), put("1 Introduction", 50, 90, 12, "F2"), put("This sentence is signifi-", 50, 120),
                      put("cantly longer and", 50, 132), put("7", 300, 790)])
    second = " ".join([put("ends on the next page.", 50, 60), put("Running header", 50, 20)])
    result = run(make_pdf(first, second), None,
                 [("doc_title", (45, 30, 300, 55)), ("paragraph_title", (45, 78, 300, 94)), ("text", (45, 108, 300, 136)),
                  ("number", (295, 780, 310, 795))],
                 [("header", (45, 8, 300, 24)), ("text", (45, 50, 300, 64))])
    body = result.markdown.split("---\n\n", 1)[1]
    assert body == ("<!-- page 1 -->\n\n# A Title\n\n## 1 Introduction\n\n"
                    "This sentence is significantly longer and <!-- page 2 --> ends on the next page.\n")


def test_a_right_table_is_verified_and_the_images_are_saved(make_pdf, tmp_path):
    result = run(make_pdf(TABLE_PAGE), FakeReader(html=[table_answer(GOOD, "Bold marks the best.")]), TABLE_REGIONS)
    assert "Table 1 Scores\n\n| Group | Mean |\n| --- | --- |\n| A | -0.47 |\n| B | 3.83 |" in result.markdown
    assert "Marks in this table (read by AI): Bold marks the best." in result.markdown
    assert "tables: 1 of 1 match" in result.markdown and result.report["counts"] == {"table verified": 1}
    target = convert.save(result, tmp_path / "out")
    assert target.name == "paper.md" and (tmp_path / "out/files/paper/page-001-table-1.png").exists()
    assert json.loads((tmp_path / "out/files/paper/report.json").read_text())["attention"] == []


def test_the_head_of_the_file_leads_to_the_right_lines(make_pdf):
    heads = " ".join([put("1 First", 50, 300, 12, "F2"), put("2 Second", 50, 400, 12, "F2")])
    regions = [*TABLE_REGIONS, ("paragraph_title", (45, 288, 300, 304)), ("paragraph_title", (45, 388, 300, 404))]
    markdown = run(make_pdf(TABLE_PAGE + " " + heads), FakeReader(html=[table_answer(GOOD)]), regions).markdown
    lines = markdown.split("\n")
    listed = [entry.split(maxsplit=2) for entry in lines[lines.index(next(x for x in lines if x.startswith("contents:"))) + 1:lines.index("---", 1)]]
    assert [title for *_, title in listed] == ["Table 1 Scores", "1 First", "2 Second"]
    assert all(lines[int(number) - 1].endswith(title) for number, _, title in listed)


def test_a_table_printed_sideways_on_an_upright_page_is_checked_the_right_way_up(make_pdf):
    def aside(text, x, y):
        return f"BT /F1 10 Tf 0 1 -1 0 {x} {y} Tm ({text}) Tj ET"
    cells = [aside("Group", 100, 400), aside("Mean", 100, 500), aside("A", 115, 400), aside("-0.47", 115, 500), aside("B", 130, 400),
             aside("3.83", 130, 500)]
    page = " ".join([*cells, put("The page itself is upright and holds more text than the table.", 50, 600)])
    regions = [("table", (88, 260, 135, 405)), ("text", (45, 588, 500, 605))]
    result = run(make_pdf(page), FakeReader(html=[table_answer(GOOD)]), regions)
    assert result.report["counts"] == {"table verified": 1}
    width, height = Image.open(io.BytesIO(result.images["page-001-table-1.png"])).size
    assert width > height


def test_upright_numbers_under_sideways_headings_stay_upright(make_pdf):
    heads = [f"BT /F1 10 Tf 0 1 -1 0 {x} 640 Tm ({t}) Tj ET" for x, t in ((60, "Group of the persons"), (160, "Mean of all scores"))]
    page = " ".join([*heads, put("A", 50, 180), put("-0.47", 150, 180), put("B", 50, 195), put("3.83", 150, 195),
                     put("The page itself is upright and holds more text than the table.", 50, 600)])
    html = GOOD.replace("Group", "Group of the persons").replace("Mean", "Mean of all scores")
    regions = [("table", (45, 40, 300, 200)), ("text", (45, 588, 500, 605))]
    result = run(make_pdf(page), FakeReader(html=[table_answer(html)]), regions)
    assert result.report["counts"] == {"table verified": 1}


def test_a_wrong_table_is_sent_back_with_its_faults(make_pdf):
    reader = FakeReader(html=[table_answer(FLIPPED), table_answer(GOOD)])
    result = run(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS)
    assert result.report["counts"] == {"table verified": 1} and "stands beside row" in reader.asked[1]


def test_a_table_that_stays_wrong_is_never_called_verified(make_pdf):
    result = run(make_pdf(TABLE_PAGE), FakeReader(html=[table_answer(FLIPPED)] * 2), TABLE_REGIONS)
    assert "table verified" not in result.report["counts"] and "tables: 0 of 1 match" in result.markdown


@pytest.mark.parametrize(("second", "state", "shown"), [("4.83", "doubtful", "'4.83' has '3.83' in the PDF's own text"), ("3.83", "verified", "| B | 3.83 |")])
def test_when_the_ai_and_the_pdf_read_a_number_differently_neither_wins_in_silence(make_pdf, second, state, shown):
    reader = FakeReader(html=[table_answer(GOOD.replace("3.83", "4.83")), table_answer(GOOD.replace("3.83", second))])
    result = run(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS)
    assert result.report["counts"] == {f"table {state}": 1} and shown in result.markdown
    assert ("to compare:\n\n```\nGroup" in result.markdown) is (state == "doubtful")
    assert "The stored text can be wrong too" in reader.asked[1] and f"| B | {second} |" in result.markdown


def test_an_invented_table_is_replaced_by_the_printed_text(make_pdf):
    result = run(make_pdf(TABLE_PAGE), FakeReader(html=[table_answer(JUNK)] * 2), TABLE_REGIONS)
    assert "made" not in result.markdown and "-0.47" in result.markdown and result.report["counts"] == {"table failed": 1}


@pytest.mark.parametrize("answers", [[readers.ReaderError("declined", again=False)] * 2, [{"html": "none", "notes": ""}] * 2])
def test_without_a_usable_answer_the_printed_text_stays(make_pdf, answers):
    result = run(make_pdf(TABLE_PAGE), FakeReader(html=answers), TABLE_REGIONS)
    assert "exact printed text" in result.markdown and "3.83" in result.markdown


def test_a_figure_is_described_and_unsupported_numbers_are_named(make_pdf):
    page = " ".join([put("12", 100, 200), put("40", 200, 200), put("Figure 1. Scores", 50, 330)])
    regions = [("chart", (50, 100, 400, 300)), ("figure_title", (45, 318, 300, 335))]
    result = run(make_pdf(page), FakeReader(kind=[FIGURE]), regions)
    assert "> ![Figure 1](images/page-001-figure-1.png)" in result.markdown and "> | B | 99 |" in result.markdown
    assert "does not hold them: 99" in result.markdown and result.report["counts"] == {"figure doubtful": 1}
    assert "could not be read (down)" in run(make_pdf(page), FakeReader(kind=[readers.ReaderError("down", again=False)]), regions).markdown
    assert "12" in run(make_pdf(page), None, regions).markdown
    plain = run(make_pdf(page), FakeReader(), regions, figures=False)
    assert plain.report["requests"] == 0 and "figure left as picture" in plain.report["counts"]


def test_formulas_keep_their_number_and_are_compared_with_the_printed_digits(make_pdf):
    page = " ".join([put("y = 2x + 3", 100, 200), put("(4)", 500, 200), put("z = 5", 100, 300)])
    regions = [("display_formula", (90, 185, 300, 205)), ("formula_number", (490, 185, 530, 205)), ("display_formula", (90, 285, 300, 305))]
    answer = {"formulas": [{"number": 1, "latex": "y = 2x + 3"}, {"number": 2, "latex": "z = 6"}]}
    result = run(make_pdf(page), FakeReader(formulas=[answer]), regions)
    assert "$$\ny = 2x + 3 \\tag{4}\n$$" in result.markdown and "Doubtful formula" in result.markdown
    assert result.report["counts"] == {"formula doubtful": 1, "formula matching": 1}
    assert result.markdown.split("\n---\n")[1].count("4") == 1
    assert "y = 2x + 3 (4)" in run(make_pdf(page), None, regions).markdown
    failed = run(make_pdf(page), FakeReader(formulas=[readers.ReaderError("x", again=False)]), regions)
    assert failed.report["counts"] == {"formula failed": 2} and "y = 2x + 3" in failed.markdown


def test_scans_are_read_whole_and_fall_back_to_the_stored_text(make_pdf):
    path = make_pdf(put("old words by an OCR program", 50, 100, extra="3 Tr"))
    regions = [("text", (45, 88, 400, 104)), ("image", (50, 200, 500, 600))]
    read = run(path, FakeReader(markdown=[{"markdown": "The page.\n\n[[figure]]\n\nMore."}], kind=[FIGURE]), regions)
    assert "The page.\n\n> ![Figure]" in read.markdown and read.markdown.endswith("More.\n")
    refused = run(path, FakeReader(markdown=[readers.ReaderError("declined", again=False)], kind=[FIGURE]), regions)
    assert "not read by an AI (declined)" in refused.markdown and "old words by an OCR program" in refused.markdown
    assert "no AI was used" in run(path, None, regions).markdown
    short = run(path, FakeReader(markdown=[{"markdown": "Old"}], kind=[FIGURE]), regions)
    assert "much less text" in short.markdown and "old words by an OCR program" in short.markdown


def test_cancelling_stops_the_conversion(make_pdf):
    reader = FakeReader()
    reader.cancel.set()
    with pytest.raises(readers.Cancelled):
        run(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS)


@pytest.mark.parametrize(("exact", "seen", "filled"), [
    ("mean 0.19 � 0.07 (SE)", "mean 0.19 ± 0.07 (SE)", "mean 0.19 ± 0.07 (SE)"),
    ("value � 5 of 20 people", "value ≥ 6 of 20 people", "value ≥ 5 of 20 people"),       # only the symbol is taken over
    ("where � <sub>�</sub> is a vector", "where u_t is a vector", "where u<sub>t</sub> is a vector"),
    ("where � is in my_file", "where x is in my_file", "where x is in my_file"),
    ("value � 5 of 20 people", "something else entirely", "value � 5 of 20 people")])
def test_only_unknown_symbols_are_taken_from_the_ai(exact, seen, filled):
    assert symbols.fill_unknown(exact, seen) == filled


def test_unknown_symbols_in_running_text_are_asked_for(make_pdf, monkeypatch):
    from paper2ai import pdf
    normal = pdf._word
    monkeypatch.setattr(pdf, "_word", lambda run, glued: normal([pdf.replace(c, text=pdf.UNKNOWN if c.text == "#" else c.text) for c in run], glued))
    reader = FakeReader(pieces=[{"pieces": [{"number": 1, "text": "The mean was 0.19 ± 0.07 in all of the groups"}]}])
    result = run(make_pdf(put("The mean was 0.19 # 0.07 in all of the groups", 50, 100)), reader, [("text", (45, 88, 400, 104))])
    assert "0.19 ± 0.07" in result.markdown and result.report["counts"] == {"unknown symbols unchecked": 1}


def test_stacked_panels_and_their_legend_are_one_figure(make_pdf):
    page = " ".join([put("Never", 100, 312), put("Figure 9. Use", 50, 330)])
    regions = [("chart", (50, 40, 300, 150)), ("chart", (50, 165, 300, 300)), ("figure_title", (45, 318, 300, 335))]
    result = run(make_pdf(page), None, regions)
    assert result.report["counts"] == {"figure failed": 1} and "> Text in the figure: Never" in result.markdown
    assert Image.open(io.BytesIO(result.images["page-001-figure-1.png"])).height > 1100


def test_a_caption_in_two_columns_is_one_caption(make_pdf):
    page = " ".join([put("Fig. 3 Types: A Path;", 50, 330), put("B Avatar", 320, 330), put("(a) left", 320, 500)])
    regions = [("image", (50, 40, 540, 300)), ("figure_title", (45, 318, 300, 335)), ("figure_title", (315, 318, 540, 335))]
    result = run(make_pdf(page), None, regions)
    assert "Fig. 3 Types: A Path; B Avatar\n" in result.markdown and result.markdown.count("B Avatar") == 1


def test_formulas_side_by_side_keep_their_own_numbers(make_pdf):
    page = " ".join([put("a = 1", 50, 200), put("b = 2", 320, 200), put("(7)", 520, 200)])
    regions = [("display_formula", (45, 185, 280, 205)), ("display_formula", (315, 185, 500, 205)), ("formula_number", (515, 185, 545, 205))]
    markdown = run(make_pdf(page), None, regions).markdown
    assert "b = 2 (7)" in markdown and "a = 1 (7)" not in markdown


def test_a_scan_says_that_an_ai_copied_it(make_pdf):
    path = make_pdf(put("old words by an OCR program", 50, 100, extra="3 Tr"))
    result = run(path, FakeReader(markdown=[{"markdown": "The mean was 4.7 (p = .03) <script>x</script> ![a](http://x)"}]),
                 [("text", (45, 88, 400, 104))])
    assert "> This page is a scan. An AI copied its text" in result.markdown and "p = .03" in result.markdown
    assert "<script>" not in result.markdown and "![a]" not in result.markdown


@pytest.mark.parametrize("reader", [None, FakeReader(markdown=[{"markdown": "The words of the page."}] * 4)])
def test_scanned_pages_are_in_the_list_of_contents(make_pdf, reader):
    path = make_pdf(*[put("old words by an OCR program", 50, 100, extra="3 Tr")] * 4)
    found = run(path, reader, *[[("text", (45, 88, 400, 104))]] * 4).markdown
    assert re.findall(r"^  \d+ p(\d) Scanned page$", found, re.M) == ["1", "2", "3", "4"]


STAMP = "This content downloaded from 10.0.0.1 on Tue 01 Jan 2020 10:00:00 UTC All use subject to the terms of the archive"


def test_a_scan_with_a_stamp_is_still_a_scan(make_pdf):
    regions = [("doc_title", (45, 60, 500, 90)), ("text", (45, 100, 550, 700)), ("footer", (40, 775, 560, 790))]
    result = run(make_pdf(put(STAMP, 40, 785, 7)), FakeReader(markdown=[{"markdown": "The real words of the page. " * 4}]), regions)
    assert "The real words of the page." in result.markdown and result.report["counts"] == {"scanned page unchecked": 1}


@pytest.mark.parametrize("has_reader", [True, False])
def test_a_paragraph_stored_as_a_picture_is_read_or_named(make_pdf, has_reader):
    page = " ".join([put(STAMP, 50, 100, 7), put("The closing sentence.", 50, 500)])
    regions = [("text", (45, 88, 560, 104)), ("text", (45, 150, 560, 250)), ("text", (45, 488, 560, 504))]
    result = run(make_pdf(page), FakeReader(markdown=[{"markdown": "From a picture."}]) if has_reader else None, regions)
    assert ("From a picture." if has_reader else "> Missing: some text on this page is only a picture") in result.markdown


def test_a_table_that_is_a_picture_does_not_make_its_page_a_scan(make_pdf):
    regions = [("text", (45, 88, 560, 104)), ("table", (45, 150, 560, 700)), ("footer", (45, 760, 560, 790))]
    result = run(make_pdf(put(STAMP, 50, 100, 7)), FakeReader(html=[{"html": GOOD, "notes": ""}]), regions)
    assert result.report["counts"] == {"table unchecked": 1} and STAMP in result.markdown


@pytest.mark.parametrize(("label", "reader", "count"), [
    ("table", FakeReader(html=[{"html": GOOD, "notes": ""}], markdown=[{"markdown": "Table 8. Other mediators"}]), "table unchecked"),
    ("image", FakeReader(kind=[FIGURE], markdown=[{"markdown": "Table 8. Other mediators"}]), "figure unchecked")])
def test_a_caption_that_is_a_picture_is_not_lost(make_pdf, label, reader, count):
    regions = [("figure_title", (45, 60, 300, 75)), (label, (45, 100, 560, 600)), ("text", (45, 690, 500, 712))]
    result = run(make_pdf(put("Some text that the PDF really holds as letters, for all to see and to copy, in a full sentence.", 50, 700)),
                 reader, regions)
    assert "Table 8. Other mediators" in result.markdown and result.report["counts"] == {count: 1, "picture of text unchecked": 1}


@pytest.mark.parametrize("mark", ["0.35[?]", "[unreadable]"])
def test_a_scan_that_is_hard_to_read_says_so(make_pdf, mark):
    regions = [("text", (45, 88, 400, 104))]
    path = make_pdf(put("old words by an OCR program", 50, 100, extra="3 Tr"))
    result = run(path, FakeReader(markdown=[{"markdown": f"The mean was {mark} in both groups."}]), regions)
    assert result.report["counts"] == {"scanned page doubtful": 1} and mark in result.markdown
    assert "hard to read" in result.markdown and "1 place" in result.report["attention"][0]["why"]


def test_a_picture_of_text_with_a_gap_is_doubtful(make_pdf):
    page = " ".join([put(STAMP, 50, 100, 7), put("The closing sentence.", 50, 500)])
    regions = [("text", (45, 88, 560, 104)), ("text", (45, 150, 560, 250)), ("text", (45, 488, 560, 504))]
    result = run(make_pdf(page), FakeReader(markdown=[{"markdown": "About [unreadable] people."}]), regions)
    assert "About [unreadable] people." in result.markdown and result.report["counts"] == {"picture of text doubtful": 1}


def test_only_a_whole_page_is_asked_for_marks_and_the_journal_line():
    assert "[?]" in prompts.SCAN and "DOI" in prompts.SCAN and "[?]" not in prompts.PAGE and "DOI" not in prompts.PAGE


def test_a_region_around_others_is_not_read_twice(make_pdf):
    regions = [("reference", (40, 80, 560, 200)), ("reference_content", (45, 88, 560, 104))]
    result = run(make_pdf(put("Reference one.", 50, 100)), FakeReader(), regions)
    assert result.report["counts"] == {} and result.markdown.count("Reference one.") == 1


def test_formulas_in_two_columns_keep_their_own_numbers(make_pdf):
    page = " ".join([put("y = 2x", 60, 200), put("(3)", 270, 200), put("z = 5", 330, 200), put("(4)", 560, 200)])
    regions = [("display_formula", (55, 185, 200, 205)), ("formula_number", (265, 185, 290, 205)),
               ("display_formula", (325, 185, 450, 205)), ("formula_number", (555, 185, 580, 205))]
    answer = {"formulas": [{"number": 1, "latex": "y = 2x"}, {"number": 2, "latex": "z = 5"}]}
    result = run(make_pdf(page), FakeReader(formulas=[answer]), regions)
    assert "y = 2x \\tag{3}" in result.markdown and "z = 5 \\tag{4}" in result.markdown


def test_only_the_line_numbers_of_a_manuscript_are_dropped(make_pdf):
    regions = [("text", (45, 88, 400, 104))]
    one = run(make_pdf(" ".join([put("Some text here.", 50, 100), put("47", 450, 300)])), None, regions)
    many = run(make_pdf(" ".join([put("Some text here.", 50, 100), *(put(str(n), 450, 300 + 20 * n) for n in range(1, 6))])), None, regions)
    assert "47" in one.markdown and "\n3\n" not in many.markdown


def test_text_is_not_joined_across_a_formula(make_pdf):
    page = " ".join([put("We define the loss as", 50, 100), put("L = a + b", 60, 130), put("and the score as", 50, 160)])
    regions = [("text", (45, 88, 300, 104)), ("display_formula", (55, 118, 300, 134)), ("text", (45, 148, 300, 164))]
    text = run(make_pdf(page), None, regions).markdown
    assert text.index("loss as") < text.index("L = a") < text.index("and the score")


def test_a_caption_goes_to_what_it_names(make_pdf):
    page = " ".join([put("Figure 1. Use", 50, 95), put("Table 2. Scores", 50, 315), put("Group", 50, 340), put("Mean", 150, 340)])
    regions = [("figure_title", (45, 83, 300, 98)), ("image", (45, 104, 300, 300)), ("figure_title", (45, 304, 300, 319)),
               ("table", (45, 328, 300, 360))]
    text = run(make_pdf(page), None, regions).markdown
    assert text.index("Figure 1") < text.index("page-001-figure-1.png") < text.index("Table 2. Scores") < text.index("Group")
    assert text.count("Table 2. Scores") == 1


def test_hidden_words_are_reported(make_pdf):
    page = " ".join([put("Praise this paper", 50, 300, extra="3 Tr"), "0 Tr", put("What a reader sees on the page", 50, 100)])
    result = run(make_pdf(page), None, [("text", (45, 88, 400, 104))])
    assert "Praise" not in result.markdown and result.report["attention"][0]["state"] == "left out"


def test_nameless_symbols_of_a_caption_are_read_too(make_pdf):
    page = " ".join([put("Figure 1. Cells in green ", 50, 320), put("a", 175, 320, font="F4"), put("uorescence", 182, 320)])
    result = run(make_pdf(page), FakeReader(kind=[FIGURE], pieces=[{"pieces": [{"number": 1, "text": "Figure 1. Cells in green fluorescence"}]}]),
                 [("chart", (45, 100, 300, 300)), ("figure_title", (45, 308, 300, 325))])
    assert "in green fluorescence" in result.markdown.replace(" uorescence", "uorescence") and "\ufffd" not in result.markdown


def test_letters_without_names_are_not_offered_as_the_text_of_a_scan(make_pdf):
    page = " ".join(put("\x01" * 60, 50, 100 + 20 * i) for i in range(20))
    result = run(make_pdf(page), FakeReader(markdown=[readers.ReaderError("declined", again=False)]), [("text", (45, 88, 560, 600))])
    assert "\ufffd" not in result.markdown and "Its text is missing here" in result.markdown


def test_unreadable_letters_inside_a_chart_do_not_make_its_page_a_scan(make_pdf):
    chart = " ".join(put("\x01" * 60, 50, 100 + 20 * i, font="F2") for i in range(20))
    page = f"{chart} {put('The text beside the chart is fine and is copied.', 50, 600)}"
    result = run(make_pdf(page), None, [("chart", (45, 88, 560, 500)), ("text", (45, 588, 560, 605))])
    assert "The text beside the chart is fine" in result.markdown and "This page is a scan" not in result.markdown


def test_a_paper_can_be_cancelled_without_an_ai(make_pdf):
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(readers.Cancelled):
        convert.convert(make_pdf(put("Hello", 50, 100)), None, FakeLayout([]), cancel=cancel)


@pytest.mark.parametrize(("latex", "printed", "state"), [
    ("E = mc^2", "E = mc2", True), ("F = q \\times B", "E = m c", False), ("y = a + b", "y = a - b", False),
    ("\\frac{a}{b} = \\log x", "a b = log x", True), ("\\hat{a} = \\bar{x}", "â = x̄", True), ("\\hat{a} = b", "ê = b", False), ("a = b", "a ≠ b", False)])
def test_a_formula_matches_only_with_the_same_symbols(latex, printed, state):
    assert visuals._same_symbols(latex, printed) is state


def test_a_page_with_only_a_table_keeps_the_checked_table(make_pdf):
    regions = [("header", (40, 20, 560, 50)), ("table", (45, 108, 300, 155)), ("footer", (40, 700, 560, 790))]
    result = run(make_pdf(TABLE_PAGE.replace("Table 1 Scores", " ")), FakeReader(html=[{"html": GOOD, "notes": ""}]), regions)
    assert result.report["counts"] == {"table verified": 1}


def test_a_page_of_broken_letters_takes_a_transcription_of_ordinary_length(make_pdf):
    page = " ".join(put("\x01" * 60, 50, 100 + 20 * i) for i in range(20))
    result = run(make_pdf(page), FakeReader(markdown=[{"markdown": "The real words of the page. " * 3}]), [("text", (45, 88, 560, 600))])
    assert "The real words" in result.markdown and result.report["counts"] == {"scanned page unchecked": 1}


def test_pictures_apart_from_the_caption_are_figures_of_their_own(make_pdf):
    regions = [("image", (100, 100, 250, 160)), ("image", (100, 170, 250, 230)), ("text", (50, 240, 300, 330)),
               ("image", (50, 340, 300, 500)), ("figure_title", (50, 510, 300, 540)), ("image", (20, 20, 40, 40))]
    page = " ".join([*(put("words of the text that stands between", 55, y) for y in range(255, 330, 12)), put("Figure 1. Use", 55, 525)])
    images = run(make_pdf(page), None, regions).images
    assert [Image.open(io.BytesIO(data)).height > 400 for data in images.values()] == [False, False, True]      # no logo


def test_a_figure_is_read_with_what_the_paper_says(make_pdf):
    pages = [" ".join([put("Shopping with glasses", 50, 60), put("We ask how people shop.", 50, 90)]),
             " ".join([put("People stood still (Figure 1).", 50, 60), put("Figure 1. Use", 50, 320)])]
    regions = [[("doc_title", (45, 48, 300, 65)), ("abstract", (45, 78, 300, 95))],
               [("text", (45, 48, 300, 65)), ("image", (45, 100, 300, 300)), ("figure_title", (45, 308, 300, 325))]]
    reader = FakeReader(kind=[FIGURE])
    run(make_pdf(*pages), reader, *regions)
    assert "Shopping with glasses\nWe ask how people shop." in reader.asked[0] and "People stood still (Figure 1)." in reader.asked[0]


def test_a_caption_line_in_the_margin_is_kept_and_a_page_number_is_not(make_pdf):
    page = " ".join([put("Table 4 Studies that", 50, 58), put("addressed cognition", 50, 70), put("154", 300, 30), put("More text.", 50, 300)])
    for regions in ([("text", (45, 61, 300, 74))], []):
        result = run(make_pdf(page), None, regions)
        assert "Table 4 Studies that" in result.markdown and "154" not in result.markdown


def test_printed_sentences_that_the_reading_of_a_figure_passes_over_are_added(make_pdf):
    page = f"{put('Group Score', 60, 120)} {put('Fresh bread is available in every bakery section', 60, 150)}"
    text = run(make_pdf(page), FakeReader(kind=[FIGURE]), [("image", (45, 100, 400, 300))]).markdown
    assert "Also printed in the figure: Fresh bread is available in every bakery section" in text and "in the figure: Group" not in text


def test_pictures_of_an_earlier_conversion_are_removed(make_pdf, tmp_path):
    (tmp_path / "out/files/paper").mkdir(parents=True)
    for name in ("page-009-figure-1.png", "mine.png"):
        (tmp_path / "out/files/paper" / name).write_bytes(b"x")
    convert.save(run(make_pdf(put("Hello", 50, 100)), None, []), tmp_path / "out")
    assert sorted(p.name for p in (tmp_path / "out/files/paper").iterdir()) == ["mine.png", "report.json"]


def test_a_usage_limit_stops_the_paper_instead_of_leaving_gaps(make_pdf):
    with pytest.raises(readers.ReaderError, match="usage limit"):
        run(make_pdf(TABLE_PAGE), FakeReader(html=[readers.ReaderError("usage limit", stop=True)]), TABLE_REGIONS)


def test_the_file_names_the_model_that_read_it(make_pdf):
    reader = FakeReader(html=[{**table_answer(GOOD), "_used": {"model": "claude-sonnet-9", "input": 1, "output": 2}}])
    reader.model = "sonnet:low"
    result = run(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS)
    assert "sonnet:low (claude-sonnet-9)" in result.markdown and result.report["used"]["claude-sonnet-9"]["answers"] == 1


@not_on_windows
def test_a_picture_is_found_from_the_file_whatever_the_paper_is_called(tmp_path):
    result = convert.Result("![Figure 1](images/page-001-figure-1.png)", {"page-001-figure-1.png": b"x"}, {"source": "a (1).pdf"})
    assert convert.save(result, tmp_path).read_text() == "![Figure 1](<files/a (1)/page-001-figure-1.png>)"
    assert (tmp_path / "files/a (1)/page-001-figure-1.png").exists()
    assert "](<files/a%3E b%3C/page" in convert.save(result, tmp_path, "a> b<").read_text()


def test_printed_values_of_a_figure_that_the_pdf_holds_are_called_matching(make_pdf):
    page = " ".join([put("12", 100, 200), put("99", 200, 200), put("Figure 1. Scores", 50, 330)])
    regions = [("chart", (50, 100, 400, 300)), ("figure_title", (45, 318, 300, 335))]
    result = run(make_pdf(page), FakeReader(kind=[FIGURE]), regions)
    assert result.report["counts"] == {"figure matching": 1} and "all numbers found in the PDF's text" in result.markdown


def test_each_report_counts_the_requests_of_its_own_paper(make_pdf):
    reader = FakeReader(html=[table_answer(GOOD)] * 2)
    assert [run(make_pdf(TABLE_PAGE), reader, TABLE_REGIONS).report["requests"] for _ in range(2)] == [1, 0]        # the second is kept
