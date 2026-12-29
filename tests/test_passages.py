"""The search that answers in one step: the right paper, then whole passages."""
import json

import pytest

from paper2ai import commands, index, passages

ROBOTS = """---
source: "robots.pdf"
---

<!-- page 1 -->

# Robots in the operating room

Ann Lee

We study knee fractures.
Surgeons used a robot.

<!-- page 2, printed 118 -->

Figure 1. Accuracy of the robot by distance.

> ![Figure 1](<files/robots/page-002-figure-1.png>)
>
> **Line chart.** Accuracy falls with distance.
>
> | Distance (cm) | Accuracy (%) |
> | --- | --- |
> | 10 | 97 |

Table 1. Patients by group.

| Group | Patients |
| --- | --- |
| Robot | 41 |
| Hand | 39 |

> Doubtful: check 41.

Navigation frames were fixed to the femur.
They stayed there during the operation.
"""


@pytest.fixture
def folder(tmp_path):
    for name, text in {"robots": ROBOTS, "whales": ROBOTS.replace("robot", "sonar").replace("Robots in the operating room", "Whales at night"),
                       "2611.28219v1": "---\n---\n\n<!-- page 1 -->\n\n# Codes\n\nShots were counted.\n"}.items():
        (tmp_path / f"{name}.md").write_text(text)
        (tmp_path / "files" / name).mkdir(parents=True)
        (tmp_path / "files" / name / "report.json").write_text(json.dumps({"source": f"{name}.pdf", "pages": 2, "sha256": name, "counts": {}, "attention": []}))
    index.sync(tmp_path)
    return tmp_path


def test_a_figure_comes_with_its_whole_description_and_page(folder):
    best = passages.find(folder, "operating room robots accuracy by distance")["hits"][0]
    assert (best["paper"], best["kind"], best["page_printed"]) == ("robots", "figure", "118")
    assert best["text"].startswith("Figure 1.") and "| 10 | 97 |" in best["text"]


def test_a_table_comes_with_caption_headings_and_its_note(folder):
    hit = next(h for h in passages.find(folder, "robots operating room patients by group")["hits"] if h["kind"] == "table")
    assert hit["text"].startswith("Table 1.") and "| Hand | 39 |" in hit["text"] and "Doubtful: check 41" in hit["text"]


def test_a_paragraph_is_not_torn_into_sentences(folder):
    hits = passages.find(folder, "robots operating room navigation frames femur")["hits"]
    assert any("fixed to the femur.\nThey stayed there" in h["text"] for h in hits)


def test_the_number_of_a_file_in_the_question_names_the_paper(folder):
    found = passages.find(folder, "2611.28219 robots accuracy distance shots")
    assert {h["paper"] for h in found["hits"]} == {"2611.28219v1"}


def test_what_is_not_shown_is_listed_and_nothing_goes_over_the_budget(folder):
    found = passages.find(folder, "robots operating room femur", budget=200)
    assert [caption[:8] for _, _, caption in found["others"]] and sum(len(h["text"]) for h in found["hits"][1:]) <= 200


def test_the_command_prints_paper_page_and_lines(folder, capsys):
    assert commands.dispatch("find", [str(folder), "robots operating room accuracy distance"]) == 0
    said = capsys.readouterr().out
    assert "Best paper: robots.md" in said and "robots.md, page 118, lines" in said and "check image" not in said
    assert commands.dispatch("find", [str(folder), "zzzz"]) == 0 and "Nothing found" in capsys.readouterr().out


def test_several_questions_in_one_command_stay_short_enough_to_be_shown_whole(folder, capsys):
    asked = ["robots operating room accuracy by distance", "whales at night patients by group", "2611.28219 shots counted"]
    assert commands.dispatch("find", [str(folder), *asked]) == 0
    said = capsys.readouterr().out
    assert all(f"===== {question}" in said for question in asked) and "Best paper: whales.md" in said and "Best paper: robots.md" in said
    assert commands._questions(["robots", "accuracy"]) == ["robots accuracy"]           # the words of one question
    assert len(short := commands._shortened("a line\n" * 900, 700)) < 800 and "ask this question alone" in short


def test_a_list_of_authors_that_was_cut_says_so():
    assert passages._cut("Ann Lee and Bo Li", 60) == "Ann Lee and Bo Li" and "…" in passages._cut("Ann Lee, " * 20, 60)


def test_a_fourth_question_is_put_off_and_named(folder, capsys):
    commands.dispatch("find", [str(folder), "robots accuracy distance", "whales at night", "patients by group", "navigation frames femur"])
    said = capsys.readouterr().out
    assert said.count("Best paper:") == 3 and 'Ask these next: "navigation frames femur"' in said
