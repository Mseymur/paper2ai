import score_new_papers as s
from new_papers_report import report

LATEX = {"macros": [r"\newcommand{\best}[1]{\textbf{#1}}", r"\newcommand{\ours}{Net 3}"], "latex": r"""\begin{table}\caption{x 9}
\begin{tabular}{l|cc} \toprule Model & \multicolumn{2}{c}{Error} \\ \cmidrule(lr){2-3} & A & B \\ \midrule
\multirow{2}{*}{Set 7} & $-0.5$ & \best{1,200} \\ & 0.12--0.30 & 4 \\ \ours & .5$^{*}$ & 2 \\ \bottomrule \end{tabular}\end{table}"""}
MARKDOWN = """Text\n\n| Model | Error | Error |\n| --- | --- | --- |\n| | **A** | **B** |
| Set 7 | −0.5 | **1,200** |\n| Set 7 | 0.12–0.30 | 4 |\n| Net 3 | .5\\* | 2 |\n\n> Doubtful: this table\n"""
HTML = """<table><tr><td></td><td colspan=2>Error</td></tr><tr><td rowspan=2>Set 7</td><td>-0.5</td><td>1200</td></tr>
<tr><td>0.12-0.30</td><td>4</td></tr><tr><td>Net 3</td><td>.5*</td><td>2</td></tr></table>"""


def cut(text):
    return s.cut_out(s.tokens("Model Error Set 7 0.5 1,200 0.12 0.30 4 2 Net 3"), text)


def test_the_same_table_in_markdown_and_html_counts_the_same():
    (one, is_table, warned), (two, _, unwarned) = cut(MARKDOWN), cut("Text" + HTML)
    assert is_table and warned == ["Doubtful: this table"] and not unwarned and "Set 7 | 0.12–0.30 | 4" in one and "Set 7 | 0.12-0.30 | 4" in two
    assert s.latex_rows(LATEX)[0] == [["7", "-0.5", "1200"], ["0.12", "0.30", "4"], ["3", ".5", "2"]]
    assert s.rows_right(LATEX, one) == s.rows_right(LATEX, two) == (3, 3)
    assert not {"9", "x"} & {*s.words_of(LATEX)} and {"3", "error"} <= {*s.words_of(LATEX)}


def test_lost_signs_and_squeezed_rows_are_wrong_rows():
    assert s.rows_right(LATEX, "Set 7 | 0.5 | 1200\nSet 7 | 0.12-0.30 | 4\nNet 3 | .5 | 2") == (2, 3)
    assert s.rows_right(LATEX, "Set 7 | -0.5 0.12-0.30 | 1200 4\nNet 3 | .5 | 2") == (1, 3)


def test_a_table_in_two_halves_is_put_together_and_lines_are_taken_where_there_is_none():
    first, second = MARKDOWN.split("| Set 7 | 0.12")
    halves = first + "\n\nMore text\n\n| | | |\n| --- | --- | --- |\n| Set 7 | 0.12" + second
    assert s.rows_right(LATEX, cut(halves)[0]) == (3, 3)
    text, is_table, _ = cut("Intro\n\nModel Error\n\nSet 7 -0.5 1,200\n\n0.12–0.30 4\n\nNet 3 .5* 2")
    assert not is_table and "1,200" in text and cut("Nothing here")[0] == ""


def test_a_planted_error_changes_one_digit():
    bad = s.planted("Set | 12", s.random.Random(1))
    assert len(bad) == len("Set | 12") and sum(a != b for a, b in zip(bad, "Set | 12")) == 1 and s.planted("Set", s.random.Random(1)) is None


def test_the_report_counts_right_tables_warnings_and_the_judges_own_mistakes(tmp_path):
    ours, other = "ours-claude-sonnet-5-6-low", "other"
    versions, verdicts = [], []
    for n in range(8):
        name = f"p{n // 2}#{n}"
        for program, is_right in ((ours, n != 0), (other, n > 5)):
            versions.append({"id": name, "paper": name[:2], "page": 1, "program": program, "version": "1", "is_table": True, "warned": program == ours and n < 2,
                             "failed": False, "rows_right": 2 if is_right else 1, "rows": 2})
            verdicts.append({"id": name, "program": program, "letter": "A", "errors": [{"misleads": "no" if is_right else "yes"}] if n % 2 or not is_right else []})
    verdicts += [{"id": "p1#3", "program": f"planted in {ours}", "letter": "C", "errors": [{"misleads": "yes"}]}, {"id": "p1#3", "program": f"copy of {ours}", "letter": "D", "errors": []}]
    s.save(tmp_path / "versions.json", versions)
    s.save(tmp_path / "verdicts.json", verdicts)
    text = report(tmp_path)
    assert "right 7 (87.5%), without any difference 3, wrong without a warning 0, right with a warning 1" in text and "right 2 (25.0%), without any difference 1, wrong without a warning 6" in text
    assert "judged: ours leads other by 62.5 points" in text and "only ours 5, only there 0" in text
    assert "saw 1 of 1 planted digits" in text and "gave 1 of 1 copies" in text
    s.save(tmp_path / "by_eye.json", {"versions": {f"p0#0 {ours}": {"right": True, "why": "looked"}}, "drop": {"p3#7": "not printed"}})
    assert "7 tables" in report(tmp_path) and "right 7 (100.0%)" in report(tmp_path)


def test_a_table_our_parser_refuses_is_still_read_and_a_missing_one_with_a_note_was_warned_of():
    broken = '<table><tr><td rowspan="x">Set 7</td><td>-0.5</td><td>1200</td></tr><tr><td>0.12-0.30</td><td>4</td></tr></table>'
    assert s.grids(broken)[0][0] == [["Set 7", "-0.5", "1200"], ["0.12-0.30", "4", ""]]
    raw = "### Table 1\n\n> The table's exact printed text, line by line, because it did not match:\n\nModel Error\nSet 7 -0.5 1,200\n0.12 0.30 4\nNet 3 .5 2"
    text, is_table, said = cut(raw)
    assert text and not is_table and said == ["exact printed text, line by line, because"]


def test_every_piece_of_a_long_table_is_taken_and_a_look_alike_is_not():
    rows = [f"| field{chr(97 + i)} kind{chr(97 + i)} | {i}.5 |" for i in range(24)]
    head = "| Field | Value |\n| --- | --- |\n"
    pieces = [head + "\n".join(rows[a:b]) for a, b in ((0, 2), (2, 12), (12, 23), (23, 24))]
    other = head + "\n".join(f"| other{chr(97 + i)} thing | {i}.9 |" for i in range(3))
    wanted = s.tokens("Field Value " + " ".join(rows))
    whole = s.cut_out(wanted, "\n\ntext\n\n".join([other, *pieces, other]))[0]
    assert "fielda" in whole and "fieldx" in whole and "other" not in whole


def test_the_page_of_a_table_is_found_by_its_rare_words_and_long_ones_have_more_than_two():
    prose = "the heat of the ball in the air and the time of the bees " * 20
    pages = [prose, prose + "alpha 1.5 beta 2.5", "gamma 3.5 delta 4.5 the of", "epsilon 6.5 zeta 7.5", prose]
    wanted = s.tokens("the of the of the in the and time bees alpha 1.5 beta 2.5 gamma 3.5 delta 4.5 epsilon 6.5 zeta 7.5")
    assert s.pages_of(wanted, pages) == [2, 3, 4]


def test_of_two_pages_with_all_the_words_the_table_is_where_they_stand_together():
    apart = " filler text ".join(f"{w} " + "more prose about it " * 5 for w in "copper silver spinel tetrahedral octahedral".split())
    assert s.pages_of(s.tokens("copper silver spinel tetrahedral octahedral"), [apart, "copper spinel silver octahedral tetrahedral " + "prose " * 90]) == [2]


def test_a_long_list_that_happens_to_hold_the_same_numbers_is_not_the_table():
    table = "| Field | M | X |\n| --- | --- | --- |\n| time | 1 | 2 |\n| pair | 3 | 1 |"
    long = "| No | Group |\n| --- | --- |\n" + "\n".join(f"| {i} | group {i % 7} field pair time symmetry order {i % 4} |" for i in range(60))
    whole = s.cut_out(s.tokens("Field time 1 2 pair 3 1 symmetry order"), f"{long}\n\ntext\n\n{table}\n")[0]
    assert whole.startswith("Field | M")


def test_bold_marks_go_and_stars_stay():
    assert [s.plain(v) for v in ("**0.5**", "0.004**", "0.5481***", "**0.5**\\*\\*", "10**(-8)Jy", "0.5\\*\\*\\*", "**a** and **b**", "**0.31***")] \
        == ["0.5", "0.004**", "0.5481***", "0.5**", "10**(-8)Jy", "0.5***", "a and b", "0.31*"]


def test_a_table_of_formulas_is_on_the_page_of_its_caption():
    pages, caption = ["Parts of the vertical flux", "vertical power laws", "nothing"], s.tokens("Parts of the vertical flux")
    assert s.with_the_caption([2], caption, pages) == [1]
    assert not s.with_the_caption([1], caption, [pages[0]] * 3)
    assert not s.with_the_caption([2], None, pages) and not s.with_the_caption([2], s.tokens("quite other words"), pages)
