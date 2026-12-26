from collections import Counter

import pytest

from paper2ai import pdf, text


def word(value, x, y=100, size=10, glued=False, width=None):
    return pdf.Word(value, (x, y - size, x + (width or 5 * len(value)), y), size, 0, False, False, glued)


@pytest.mark.parametrize(("first", "second", "known", "joined"), [
    ("the signifi-", "cance level", {}, "the significance level"),
    ("a self-", "report scale", {"self-report": 2}, "a self-report scale"),
    ("AR-", "supported shopping", {}, "AR-supported shopping"),
    ("reality-", "enabled carts", {"reality": 3}, "reality-enabled carts"),
    ("the effect-", "iveness", {"effect": 3, "effectiveness": 1}, "the effectiveness"),
    ("in Anglo-", "Saxon times", {}, "in Anglo-Saxon times"),
    ("pp. 644–", "656", {}, "pp. 644–656"),
    ("two", "words", {}, "two words"),
    ("漢字", "漢字", {}, "漢字漢字"),
    ("", "alone", {}, "alone"),
    ("doi: 10.1186/", "s12968-023-00950-z.", {}, "doi: 10.1186/s12968-023-00950-z."),
    ("https://doi.org/10.", "5194/gmd-13", {}, "https://doi.org/10.5194/gmd-13"),
    ("doi:10.1109/TWC.2021.", "3054977.", {}, "doi:10.1109/TWC.2021.3054977."),
    ("doi:10.1038/s41591-", "018-0213-5.", {}, "doi:10.1038/s41591-018-0213-5."),
    ("doi:10.1038/x1.", "12. Smith, A.", {}, "doi:10.1038/x1. 12. Smith, A."),
    ("doi:10.1038/x1.", "arXiv:2204.11285", {}, "doi:10.1038/x1. arXiv:2204.11285"),
    ("see https://a.org/", "for more", {}, "see https://a.org/ for more")])
def test_lines_are_joined_the_way_a_person_reads_them(first, second, known, joined):
    assert text.join(first, second, Counter(known)) == joined


def test_vocabulary_ignores_the_pieces_of_split_words():
    page = pdf.Page(1, 600, 800, (word("effect-", 0), word("iveness", 0, 112), word("shown", 50, 112)), 0, False)
    after = pdf.Page(2, 600, 800, (word("imal", 0), word("cost", 50)), 0, False)              # "min-" ended the page before
    assert text.vocabulary([page, after]) == {"shown": 1, "cost": 1}


def test_small_raised_and_lowered_print_is_marked():
    row = [word("x", 0), word("2", 5, 95, 6, True, 3), word("H", 20), word("2", 25, 103, 6, True, 3), word("O", 28, glued=True)]
    assert text.line_text(row) == "x<sup>2</sup> H<sub>2</sub>O"
    assert text.line_text(row, marks=False) == "x2 H2O"


def test_a_letter_of_a_lower_font_on_the_same_line_is_not_raised():
    """The box of a formula font is lower than that of the text beside it; the line both stand on tells."""
    size, letter, small = (pdf.Word(value, box, high, 0, False, False, glued, drop) for value, box, high, glued, drop in (
        ("size", (0, 89, 20, 100), 11, False, 3), ("L", (24, 90.3, 29, 97.1), 6.8, False, 0.1), ("m", (29, 95, 35, 98.7), 3.7, True, 0.1)))
    assert text.line_text([size, letter, small]) == "size L<sub>m</sub>"
    lowered = [pdf.Word("H", (0, 91, 8, 102.3), 11.3, 0, False, False, False, 2.5), pdf.Word("1", (8, 94.5, 12, 102), 7.5, 0, False, False, True, 1.7)]
    assert text.line_text(lowered) == "H<sub>1</sub>"
    power = [pdf.Word("10", (0, 90, 10, 100), 10, 0, False, False, False, 2), pdf.Word("3", (10, 93.5, 13, 98.5), 5, 0, False, False, True, 0.5)]
    assert text.line_text(power) != "103"               # small and off the middle: kept apart from the number


def test_a_drop_capital_belongs_to_the_first_line():
    words = [word("I", 0, 120, 30, width=13), word("t", 16), word("happened in the summer", 25), word("a", 16, 112), word("year", 25, 112)]
    assert [text.line_text(row) for row in text.lines(words)] == ["It happened in the summer", "a year"]


def test_unfinished_sentences_are_recognised():
    assert text.is_unfinished("and then the") and not text.is_unfinished("The end.<sup>3</sup>")


def test_contents_pages_keep_their_indentation_but_not_their_dots():
    rows = [word("1", 0), word("Methods", 10), word(". . . . . . .", 50), word("4", 130), word("1.1", 20, 115), word("Data", 40, 115)]
    assert text.verbatim(rows) == "1 Methods ... 4\n    1.1 Data"


def test_a_paper_cannot_smuggle_in_html_or_pictures():
    kept = 'a < b, p<0.05, x<sup>2</sup> <td colspan="2">c</td>'
    assert text.defused(kept) == kept
    for bad in ("<script>x", "<img src=//x>", '<td onclick="x">', "<IFRAME>", "<!-- x"):
        assert text.defused(bad) == "&lt;" + bad[1:]
    assert not text.defused("![](http://x)").startswith("![")
    assert text.fenced("a ``` b").startswith("````\n")


@pytest.mark.parametrize(("line", "lines"), [
    ("One ends. Two ends [3]. (Three) is here.", 3), ("Shown by Lee et al. The rest", 1), ("See Fig. 3 and J. Smith. Next.", 2),
    ("It holds.<sup>12</sup> Then more", 2), ("a value of 0.35 here", 1), ("where $a. B$ is one", 1), ("- a point. Its rest", 1)])
def test_each_sentence_stands_on_its_own_line(line, lines):
    found = text.sentences(line)
    assert found.count("\n") == lines - 1 and found.replace("\n", " ") == line


def test_a_lone_label_is_not_the_start_of_the_next_paragraph():
    assert not any(text.is_unfinished(label) for label in ("TABLE 1", "Fig. 2a", "Tabelle 3:", "TABLE IV"))
    assert text.is_unfinished("as shown in Table 1") and text.is_unfinished("the cat")


def test_a_soft_hyphen_is_seen_at_the_end_of_a_line_only():
    assert text.tidy("co\u00adoperation max\u00ad ") == "cooperation max-"
