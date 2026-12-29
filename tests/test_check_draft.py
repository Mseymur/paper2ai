import check_draft


def test_damage_that_a_converter_really_does():
    found = list(check_draft.false_values(r"Ours & $-0.32$ & 0.41 & --", [r"Old & 0.50 & 0.60 & --"]))
    assert found == [("$-0.32$", "$0.32$", "lost minus"), ("$-0.32$", "0.41", "neighbouring column"), ("$-0.32$", "0.50", "another row"), ("0.41", "0.60", "another row")]


def test_a_draft_has_five_sentences_on_five_papers():
    facts = [{"id": f"{p} {n}", "paper": str(p)} for p in range(10) for n in range(3)]
    groups = check_draft.grouped(facts)
    assert len(groups) == 6 and all(len({f["paper"] for f in g}) == 5 for g in groups)


def test_a_table_over_two_pages_may_be_cited_by_either():
    assert check_draft.number_in("p. 8 (Table 2)", "pp. 7-8") and not check_draft.number_in("9", "pp. 7-8")
