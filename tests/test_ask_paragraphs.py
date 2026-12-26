import ask_paragraphs as a


def test_the_pages_of_a_range_are_both_right_and_other_numbers_are_not():
    assert a.pages("§4.2, pp. 12-13 [web: x-2004-p271.pdf]") == {"12", "13"}
    assert a.is_page("p. 13", "pp. 12–13") and not a.is_page("112", "p. 12") and not a.pages("Table 3")


def test_paragraphs_never_cite_a_paper_twice():
    claims = [{"file": f"paper {n % 7}", "id": n} for n in range(100)]
    groups = a.paragraphs(claims)
    assert len(groups) == a.PARAGRAPHS and all(len({c["file"] for c in g}) == a.SENTENCES for g in groups)
    assert len({c["id"] for g in groups for c in g}) == a.PARAGRAPHS * a.SENTENCES


def test_a_missing_row_counts_as_not_found():
    paragraph = {"sentences": [{"id": "A", "verdict": "contradicted", "where": "p. 3"}, {"id": "B", "verdict": "supported", "where": "Abstract"}]}
    record = {"rows": [{"number": 1, "verdict": "contradicted", "correction": "it is 5", "page": "3"}]}
    assert list(a.marks(paragraph, record)) == [("A", True, True, True, "it is 5"), ("B", False, None, False, "")]
