from collections import Counter

import pytest

from paper2ai.assemble import Block, contents, markdown


def test_every_passage_stands_under_the_mark_of_its_own_page():
    """A paragraph runs on past a figure to the next page. The figure goes before it, so the marks never turn back."""
    blocks = [Block("page", 6, ""), Block("text", 6, "This sentence runs"), Block("figure", 6, "> A figure"),
              Block("page", 7, ""), Block("text", 7, "on to the next page."), Block("paragraph_title", 7, "4 Results", 12)]
    assert markdown(blocks, Counter()).split("\n\n") == [
        "<!-- page 6 -->", "> A figure", "This sentence runs <!-- page 7 --> on to the next page.", "## 4 Results\n"]


def test_a_word_split_over_two_pages_stays_whole():
    blocks = [Block("page", 1, ""), Block("text", 1, "A long para-"), Block("page", 2, ""), Block("text", 2, "graph ends.")]
    assert markdown(blocks, Counter({"paragraph": 1})) == "<!-- page 1 -->\n\nA long paragraph <!-- page 2 --> ends.\n"


@pytest.mark.parametrize(("rest", "is_one"), [("Medina, 1997). Literature shows", True), ("Note: ND, not detected (n.d.)", False),
                                              ("a) The first item", False), ("12) The twelfth item", False),
                                              ("B) The second item", False), ("Level 4), Journal of Research (n=3)", True)])
def test_a_bracket_left_open_is_closed_by_the_rest_of_the_paragraph(rest, is_one):
    blocks = [Block("page", 1, ""), Block("text", 1, "what surrounds them (Gentner &"), Block("page", 2, ""), Block("text", 2, rest)]
    assert (f"(Gentner & <!-- page 2 --> {rest}" in markdown(blocks, Counter()).replace("1997).\n", "1997). ")) is is_one


def test_an_empty_page_still_has_its_mark():
    assert markdown([Block("page", 1, ""), Block("page", 2, "")], Counter()) == "<!-- page 1 -->\n\n<!-- page 2 -->\n"


def test_a_figure_between_two_columns_of_one_page_stays_behind_the_paragraph():
    blocks = [Block("page", 1, ""), Block("text", 1, "This sentence runs"), Block("figure", 1, "> A figure"), Block("text", 1, "on here.")]
    assert markdown(blocks, Counter()).split("\n\n")[1:] == ["This sentence runs on here.", "> A figure\n"]


def test_the_contents_name_the_line_and_page_of_every_part():
    blocks = [Block("page", 1, ""), Block("doc_title", 1, "A Paper"), Block("paragraph_title", 1, "1 Introduction", 12),
              Block("text", 1, "It ends here."), Block("page", 2, ""), Block("paragraph_title", 2, "1.1 The H<sub>2</sub>O study", 11),
              Block("table", 2, "Table 1 Means of all\n\n| a | b |", title="Table 1 Means of all"), Block("figure", 2, "> no name")]
    body = markdown(blocks, Counter())
    found = contents(blocks, Counter(), before=10)
    assert [e.split(maxsplit=2) for e in found] == [["13", "p1", "A Paper"], ["15", "p1", "1 Introduction"], ["21", "p2", "1.1 The H2O study"],
                                                    ["23", "p2", "Table 1 Means of all"]]
    lines = ["head"] * 10 + body.split("\n")
    assert lines[14] == "## 1 Introduction" and lines[22] == "Table 1 Means of all"


def test_an_interval_is_no_open_bracket():
    blocks = [Block("text", 1, "Values lie in (0, 1] for all groups"), Block("text", 1, "Participants did 1) rate and 2) rank.")]
    assert "groups\n\nParticipants" in markdown(blocks, Counter())


def test_a_title_holds_nothing_that_breaks_the_head_of_the_file():
    assert contents([Block("paragraph_title", 1, "1 Re\x92sults\u200b")], Counter()) == ["3 p1 1 Results"]


def test_a_printed_page_mark_with_endless_digits_does_no_harm():
    assert "End." in markdown([Block("algorithm", 1, f"<!-- page {'9' * 5000} -->"), Block("text", 1, "End.")], Counter())
