"""The exam must not tell the grader where an answer comes from, and must count right answers for the right file."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
import ask_papers  # noqa: E402

QUESTIONS = [{"id": i, "paper": "p", "kind": "table", "question": f"Q{i}?"} for i in range(1, 9)]


def runs():
    return [{"kind": kind, "model": "m", "paper": "p", "dollars": 1, "answers": [{"id": i, "answer": f"{word} {i}"} for i in range(1, 9)]}
            for kind, word in (("pdf", "bad"), ("md", "good"))]


def test_the_order_of_answers_changes_from_question_to_question():
    given = ask_papers.shuffled(runs(), QUESTIONS)
    assert len({tuple(run for _, run, _ in answers) for answers in given.values()}) == 2


def test_grades_reach_the_file_they_belong_to_and_the_grader_never_sees_it(tmp_path, monkeypatch, capsys):
    for run in runs():
        (tmp_path / f"{run['kind']}.json").write_text(json.dumps(run))
    seen = []

    def grader(prompt, *_):
        seen.append(prompt)
        verdicts, number = [], 0
        for line in prompt.splitlines():
            number = int(line.split()[-1]) if line.startswith("## Question") else number
            if line.startswith("Given "):
                verdicts.append({"id": number, "letter": line[6], "right": "good" in line})
        return {"structured_output": {"verdicts": verdicts}}

    monkeypatch.setattr(ask_papers, "claude", grader)
    ask_papers.grade(QUESTIONS, [{"id": i, "answer": "x", "accept": "y"} for i in range(1, 9)], tmp_path, "m")
    ask_papers.report(QUESTIONS, tmp_path)
    shown = capsys.readouterr().out
    assert "| md m | 8 | 8 |" in shown and "| pdf m | 0 | 0 |" in shown
    assert "pdf" not in seen[0] and "md" not in seen[0]
