import json
import re
from pathlib import Path

from paper2ai import commands, index, overview
from paper2ai.assemble import Block


def paper(folder, name, **report):
    (folder / "files" / name).mkdir(parents=True)
    (folder / f"{name}.md").write_text("text")
    (folder / "files" / name / "report.json").write_text(json.dumps({"source": f"{name}.pdf", "pages": 9, **report}))


def test_what_a_paper_says_of_itself_is_copied():
    blocks = [Block("header", 1, "Virtual Reality (2023) 27:2117–2128 https://doi.org/10.1007/s10055-023-00792-1"), Block("doc_title", 1, "Food <sup>1</sup>"),
              Block("text", 1, "Ann Lee<sup>1</sup> · Bo Ray"), Block("abstract", 1, "We ask."), Block("text", 1, "Seen in (Ray, 2001) https://doi.org/10.1/x")]
    assert overview.about(blocks) == {"title": "Food", "below the title": "Ann Lee · Bo Ray", "abstract": "We ask.",
                                      "published": "Virtual Reality (2023) 27:2117–2128 https://doi.org/10.1007/s10055-023-00792-1"}
    assert overview.about([Block("text", 1, "Just text.")]) == {}
    thesis = [Block("doc_title", 1, "T"), Block("paragraph_title", 2, "Thanks"), Block("abstract", 2, "To my mother."),
              Block("paragraph_title", 4, "Abstract"), Block("text", 4, "We study.")]
    assert overview.about(thesis)["abstract"] == "We study."
    long = overview.about([Block("doc_title", 1, "T"), Block("abstract", 1, "word " * 400)])["abstract"]
    assert len(long) <= overview.LONGEST and long.endswith("word …")


def test_all_papers_of_a_folder_are_listed_once(tmp_path):
    paper(tmp_path, "b", about={"title": "Second | or not", "published": "J. 2021"})
    paper(tmp_path, "a", about={"title": "First", "below the title": "Ann Lee", "abstract": "We ask."})
    paper(tmp_path, "old")
    (tmp_path / "files/broken").mkdir()
    (tmp_path / "files/broken/report.json").write_text("{")
    assert overview.write(tmp_path) == tmp_path / overview.NAME
    text = (tmp_path / overview.NAME).read_text()
    assert "| a.md | First | Ann Lee |  |\n| old.md | old.pdf |  |  |\n| b.md | Second \\| or not |  | J. 2021 |\n" in text
    assert "We ask." not in text                     # the list is read whole and carried along: the abstracts stand apart
    assert (tmp_path / overview.ABSTRACTS).read_text().endswith("## First\n- file: a.md (9 pages)\n- abstract: We ask.\n")
    paper(tmp_path, "c", about={"title": "Third"})
    overview.write(tmp_path)
    assert (tmp_path / overview.NAME).read_text().count("| Third |") == 1


def test_the_list_says_where_its_lines_are_and_comes_first_in_the_folder(tmp_path):
    for name in ("A paper", "1949 Williams", "b"):
        paper(tmp_path, name, about={"title": name})
    lines = overview.write(tmp_path).read_text().split("\n")
    first, last = map(int, re.search(r"lines (\d+) to (\d+)", "\n".join(lines)).groups())
    assert [line.count("|") for line in lines[first - 1:last]] == [5, 5, 5] and "---" in lines[first - 2] and not lines[last]
    assert sorted(p.name for p in tmp_path.iterdir())[0] == overview.NAME


def test_the_list_names_each_file_as_it_is_called(tmp_path):
    long = "A very long name " * 11 + "end"
    paper(tmp_path, long, about={"title": 7})
    paper(tmp_path, "b", about=None)
    (tmp_path / "files/deep").mkdir()
    (tmp_path / "files/deep/report.json").write_text("[" * 100_000)
    paper(tmp_path, "c", about={"title": "\ud800"})
    text = overview.write(tmp_path).read_text()
    assert f"| {long}.md | 7 |" in text and "| c.md | ? |" in text


def test_one_paper_needs_no_overview_and_a_file_of_the_user_stays(tmp_path):
    paper(tmp_path, "a")
    assert overview.write(tmp_path) is None and not (tmp_path / overview.NAME).exists()
    paper(tmp_path, "b")
    (tmp_path / overview.NAME).write_text("my notes")
    assert overview.write(tmp_path) is None and (tmp_path / overview.NAME).read_text() == "my notes"


def abstract(*blocks):
    return overview.about([Block("doc_title", 1, "T"), *blocks]).get("abstract")


def test_small_print_does_not_change_a_number():
    assert abstract(Block("abstract", 1, "10<sup>6</sup> cells (p < 10<sup>-5</sup>), CO<sub>2</sub>")) == "10^6 cells (p < 10^-5), CO_2"


def test_a_late_summary_is_not_the_abstract():
    late = [Block("paragraph_title", 9, "Summary"), Block("text", 9, "In sum.")]
    assert abstract(Block("abstract", 1, "We ask."), *late) == "We ask." and abstract(*late) is None
    assert abstract(Block("paragraph_title", 1, "Summary"), Block("text", 1, "In short.")) == "In short."


def test_a_sentence_with_a_year_does_not_tell_where_a_paper_was_published():
    def published(text):
        return overview.about([Block("doc_title", 1, "On Sleep"), Block("text", 1, "Ann Lee"), Block("text", 1, text)]).get("published")

    assert published("Since the review of Smith (1998), sleep has been studied.") is None
    assert published("The data of Ray et al. are at https://doi.org/10.1234/abc, collected in 2001 by hand.") is None
    assert published("February 2023") == "February 2023"
    cite = "To cite this article: Ann Lee (2023): On Sleep, Journal of Rest, DOI: 10.1080/1044731. Published by the society for rest."
    assert published(cite) == cite


def test_a_paper_cannot_put_active_html_into_the_list():
    found = overview.about([Block("doc_title", 1, "Sleep <<sup></sup>img src=x onerror=alert(1)>"),
                            Block("content", 1, "2023 <img src=x onerror=alert(1)> ![a](https://evil.example)")])
    assert not any("<img" in value or "![" in value for value in found.values())


def test_a_long_text_without_spaces_is_cut_not_lost():
    found = abstract(Block("abstract", 1, "睡" * 900))
    assert found.startswith("睡睡") and len(found) <= overview.LONGEST


def test_a_note_mark_leaves_the_title_but_an_exponent_stays():
    def title(text):
        return overview.about([Block("doc_title", 1, text)])["title"]

    assert title("Sleep<sup>*†</sup>") == "Sleep" and title("Reading R<sup>2</sup>") == "Reading R^2"


def test_a_file_name_cannot_put_active_html_into_the_list(tmp_path):
    for name in ("a", "b"):
        (tmp_path / "files" / name).mkdir(parents=True)
        report = {"source": f"{name} <img src=x>.pdf", "pages": 1, "about": {}}
        (tmp_path / "files" / name / "report.json").write_text(json.dumps(report), "utf-8")
    assert "<img" not in overview.write(tmp_path).read_text("utf-8")


def test_stray_signs_are_not_taken_for_the_title():
    assert overview.about([Block("doc_title", 1, "( )"), Block("doc_title", 1, "Extended Reality")])["title"] == "Extended Reality"


def test_we_never_send_an_ai_to_the_pictures_by_ourselves(tmp_path):
    """Our search once said "check image before quoting" at every figure: each picture opened costs several steps, and the
    description under it is what the converter is for."""
    for name in "ab":
        paper(tmp_path, name, about={"title": name})
    said = overview.write(tmp_path).read_text()
    source = (Path(index.__file__).read_text("utf-8") + Path(commands.__file__).read_text("utf-8")).lower()
    assert "Answer from that" in said and "check image" not in source and "check the image" not in source
