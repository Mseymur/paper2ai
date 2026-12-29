import json

import ask_long
import ask_rows
import long_use_questions as made
import long_use_report
import new_papers

LATEX = (r"\begin{table}\caption{C}\begin{tabular}{lrr} Method & Acc. & F1 \\ \hline Ours & \best{91.5} & $-0.32$ \\ "
         r"\multirow{2}{*}{Old} & 80 & -- \\ \end{tabular}\end{table}")
TABLE = {"id": "1#1", "paper": "1v1", "latex": LATEX, "macros": [], "caption": "C"}


def test_papers_of_earlier_draws_do_not_come_again(tmp_path):
    (tmp_path / "tables.json").write_text(json.dumps([{"paper": "2611.00001v2"}]), "utf-8")
    assert new_papers.papers_of([tmp_path]) == {"2611.00001"}


def test_only_cells_with_a_number_are_drawn():
    assert [(row, column) for row, column, _ in made.cells(TABLE)] == [(1, 1), (1, 2), (2, 1)]


def test_every_paper_gives_two_kinds_and_every_kind_comes_as_often():
    kinds = made.rotation([str(n) for n in range(60)])
    assert all(len(set(two)) == 2 for two in kinds.values())
    assert [sum(kind in two for two in kinds.values()) for kind in made.KINDS] == [40, 40, 40]


def test_a_question_belongs_to_one_conversation():
    groups = made.conversations([{"id": str(n), "paper": str(n // 2)} for n in range(120)])
    assert [len(g) for g in groups] == [40] * 3 and len({q for g in groups for q in g}) == 120


def test_the_key_must_be_the_drawn_cell():
    assert made.is_the_cell("91.5", r"\best{91.5}") and made.is_the_cell("−0.32", "$-0.32$") and not made.is_the_cell("0.32", "$-0.32$")


def test_the_letter_score_wants_the_value_itself():
    assert ask_long.by_letter("91.5 %", "It is 91.5% (Table 2)")
    assert not ask_long.by_letter("91.5", "191.5") and not ask_long.by_letter("-0.32", "0.32")
    assert ask_long.by_letter("the control group", "It was The Control Group.")


def test_what_a_question_took_is_the_growth_of_the_counter():
    turns = [{"tokens": 100, "dollars": 0.1}, {"tokens": 250, "dollars": 0.4}]
    assert ask_long.grown(turns) == [{"tokens": 100, "dollars": 0.1}, {"tokens": 150, "dollars": 0.30000000000000004}]


def test_break_even_counts_the_conversion():
    assert ask_long.break_even(start=30, ours=[1] * 20, other=[3] * 20) == 15
    assert ask_long.break_even(start=1000, ours=[1] * 20, other=[3] * 20) == 500          # beyond the last one: at the same pace
    assert ask_long.break_even(start=10, ours=[3] * 20, other=[1] * 20) is None


def test_a_usage_limit_is_no_answer_of_an_arm():
    assert ask_long.is_limit("You've hit your weekly limit") and ask_long.is_limit("Claude usage limit reached")
    assert not ask_long.is_limit("Prompt is too long: over the limit of images")


def test_only_runs_that_every_arm_finished_count():
    runs = [{"model": "m", "run": r, "arm": a, "talk": t} for r, a, t in ((1, "x", 0), (1, "x", 1), (1, "y", 0), (1, "y", 1), (2, "x", 0), (2, "x", 1), (2, "y", 0))]
    assert {r["run"] for r in long_use_report.complete(runs, 2)} == {1}


def test_a_look_at_the_paper_beats_the_judge():
    grades = {"answers": {"a": {"1": "wrong", "2": "right"}, "b": {"1": "wrong"}}}
    assert long_use_report.corrected(grades, {"drop": {"b": "why"}, "verdicts": {"a": {"1": "right"}}}) == {"a": {"1": "right", "2": "right"}}


def test_the_difference_of_two_arms_and_its_interval():
    lines = [{"paper": str(n), "verdict": "right"} for n in range(20)]
    other = [{"paper": str(n), "verdict": "right" if n % 2 else "wrong"} for n in range(20)]
    (gap, low, high), (times, _, _) = long_use_report.between(lines, other, long_use_report.is_right)
    assert gap == 0.5 and 0.1 < low < 0.5 < high < 0.9 and times == 2


def test_the_right_page_may_stand_among_words():
    assert long_use_report.right_page({"pages": [7]}, "p. 7 (Table 2)") and not long_use_report.right_page({"pages": [7]}, "17")


def test_a_row_can_be_asked_for_when_its_label_is_its_own():
    latex = (r"\begin{tabular}{lrrr} Method & A & B & C \\ \hline Ours & 1 & 2 & 3 \\ Old & 4 & 5 & 6 \\ Old & 7 & 8 & 9 \\ Few & 1 & -- & -- \\"
             r" \multicolumn{4}{c}{Group G} \\ Old & 1 & 2 & 3 \\ \multirow{2}{*}{Two} & 7 & 7 & 7 \\ & 8 & 8 & 8 \\ \end{tabular}")
    table = {"latex": latex, "macros": []}
    assert ask_rows.rows_of(table) == [("Ours", "Ours & 1 & 2 & 3"), ("Group G, Old", "Old & 1 & 2 & 3")] and ask_rows.is_nested(table)
