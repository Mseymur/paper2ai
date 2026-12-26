from paper2ai import numbering, pdf


def page(number, *margin, height=800):
    """A page whose words stand in its top margin, but for the last one, in the middle."""
    words = [pdf.Word(w, (60 * i, 20, 60 * i + 40, 30), 10, 0, False, False, False) for i, w in enumerate(margin)]
    body = pdf.Word(str(700 + number), (50, 400, 90, 410), 10, 0, False, False, False)
    return pdf.Page(number, 600, height, (*words, body), 0, False)


def printed(*margins):
    return numbering.printed([page(n, *margin) for n, margin in enumerate(margins, 1)])


def test_the_pages_of_a_journal_are_known_by_its_own_numbers():
    found = printed(["27:2117–2120"], ["2118", "Virtual", "2023"], ["2023", "Reality", "2119"], ["2120"])
    assert found == {1: "2117", 2: "2118", 3: "2119", 4: "2120"}


def test_a_journal_can_have_more_than_100_000_pages():
    assert printed(["VOLUME", "9"], ["112818", "VOLUME"], ["VOLUME", "112819"], ["112820", "VOLUME"]) == {2: "112818", 3: "112819", 4: "112820"}


def test_an_article_number_belongs_to_the_page():
    assert printed(["15:2", "S.", "Iqbal"], ["Oasis", "15:3"], ["15:4", "S.", "Iqbal"]) == {1: "15:2", 2: "15:3", 3: "15:4"}
    assert printed(["27:2117–2120"], ["12:30"], ["9:15"]) == {}


def low(number, *top, gap=30):
    """A page with wide white borders whose first line stands `gap` above the text."""
    words = [pdf.Word(w, (60 * i, 120, 60 * i + 40, 130), 10, 0, False, False, False) for i, w in enumerate(top)]
    body = [pdf.Word(w, (0, 120 + gap + 14 * i, 40, 130 + gap + 14 * i), 10, 0, False, False, False) for i, w in enumerate("abcdef")]
    return pdf.Page(number, 600, 800, (*words, *body), 0, False)


def test_a_page_with_wide_white_borders_has_its_number_in_the_first_line():
    assert numbering.printed([low(n, "Oasis", f"15:{n}") for n in (1, 2, 3)]) == {1: "15:1", 2: "15:2", 3: "15:3"}


def test_the_first_line_of_the_text_itself_holds_no_page_number():
    assert numbering.printed([low(n, "Total", str(40 + n), gap=14) for n in (1, 2, 3, 4)]) == {}


def test_a_page_without_a_number_between_two_others_counts_too():
    assert printed(["51"], ["52"], [], ["54"], ["Report"]) == {1: "51", 2: "52", 3: "53", 4: "54"}


def test_a_thesis_counts_its_first_pages_in_roman_numbers():
    found = printed([], ["ii"], ["iii"], ["iv"], ["1"], ["2"], ["3"], ["4"])
    assert found == {2: "ii", 3: "iii", 4: "iv", 5: "1", 6: "2", 7: "3", 8: "4"}


def test_numbers_that_do_not_count_the_pages_are_no_page_numbers():
    assert printed(["2023"], ["2023"], ["2023"], ["2023"]) == {}                # a year
    assert printed(["7"], ["12"], ["9"], ["31"]) == {}
    assert printed(["11"], ["12"]) == {}                                        # too few to tell
    assert printed(["11"], ["12"], [], [], [], [], ["17"]) == {}               # most pages do not agree


def test_the_marks_carry_the_printed_number_where_it_differs():
    text = "<!-- page 1 -->\n\na <!-- page 2 --> b"
    assert numbering.shown(text, {1: "51", 2: "52"}) == "<!-- page 1, printed 51 -->\n\na <!-- page 2, printed 52 --> b"
    assert numbering.shown(text, {1: "1", 2: "2"}) == text


def test_the_head_of_the_file_tells_how_the_numbers_run():
    assert numbering.summary({1: "ii", 2: "iii", 3: "1", 4: "2"}) == (
        "ii to iii are pages 1 to 2, 1 to 2 are pages 3 to 4 of the PDF; cite the printed number")
    assert numbering.summary({2: "2", 3: "3"}) == "" and numbering.summary({}).startswith("none found")


def words(number, *placed, height=800):
    """A page with words at (text, x, y), each letter 6 wide."""
    found = tuple(pdf.Word(w, (x, y, x + 6 * len(w), y + 10), 10, 0, False, False, False) for w, x, y in placed)
    return pdf.Page(number, 600, height, found, 0, False)


def test_a_label_is_kept_as_printed():
    assert printed(["D412"], ["D413"], ["D414"]) == {1: "D412", 2: "D413", 3: "D414"}
    assert printed(["25,181"], ["25,182"], [], ["25,184"]) == {1: "25,181", 2: "25,182", 3: "25,183", 4: "25,184"}
    assert printed(["1-1"], ["1-2"], ["1-3"], ["2-1"], ["2-2"], ["2-3"])[5] == "2-2"
    mixed = printed(["101"], ["102"], ["103"], ["S1"], ["S2"], ["S3"])
    assert list(mixed.values()) == ["101", "102", "103", "S1", "S2", "S3"]
    assert numbering.summary(mixed).startswith("101 to 103 are pages 1 to 3, S1 to S3 are pages 4 to 6")


def test_an_article_bound_into_a_thesis_keeps_its_own_numbers():
    own = [[str(n)] for n in range(1, 13)]
    found = printed(*own, *([str(n)] for n in range(455, 461)), *([str(n)] for n in range(19, 41)))
    assert found[13] == "455" and found[18] == "460" and found[19] == "19" and found[12] == "12"
    assert 13 not in printed(*own, ["455"], ["456"], *([str(n)] for n in range(15, 30)))   # shows another number: nothing is claimed


def test_footnotes_and_line_numbers_are_no_page_numbers():
    notes = [words(n, *([(str(n - 1), 50, 760), ("See", 60, 760), ("Smith", 84, 760)] if 2 <= n <= 4 else [])) for n in range(1, 7)]
    assert numbering.printed(notes) == {}
    lines = [words(n, *((str(i), 20, 20 + 14 * i) for i in range(1, 5))) for n in range(1, 5)]
    assert numbering.printed(lines) == {}


def test_a_number_in_a_running_head_or_beside_page_counts():
    heads = [words(n, ("Page", 400, 20), (str(n + 4), 427, 20), ("of", 440, 20), ("30", 456, 20)) for n in range(1, 5)]
    assert numbering.printed(heads)[1] == "5"


def test_the_number_of_the_journal_goes_before_the_count_of_the_pdf():
    both = [words(n, (str(n), 300, 770), *([(str(500 + n), 540, 20)] if n > 1 else [])) for n in range(1, 7)]
    assert numbering.printed(both)[4] == "504"


def test_a_number_elsewhere_in_the_margin_does_not_hide_the_page():
    pages = [words(n, *([(str(n + 6), 300, 770)] if n != 3 else [("0.5", 200, 700), ("41", 300, 735)])) for n in range(1, 7)]
    assert numbering.printed(pages)[3] == "9"
    insert = [words(n, (str(n), 300, 770)) if n not in (4, 5) else words(n, (str(450 + n), 540, 20)) for n in range(1, 10)]
    assert not {4, 5} & numbering.printed(insert).keys()


def test_a_sideways_page_keeps_its_number():
    pages = [words(n, (str(n + 6), 300, 770) if n != 3 else ("9", 40, 700)) for n in range(1, 7)]
    assert numbering.printed(pages)[3] == "9"


def test_numbers_before_a_text_need_more_pages_than_those_that_stand_alone():
    """Footnotes and lists of references with a wide gap after the number."""
    notes = [words(n, *([(str(n - 1), 50, 760), ("See", 76, 760)] if 2 <= n <= 4 else [])) for n in range(1, 7)]
    assert numbering.printed(notes) == {}
    cited = [words(n, (f"[{n + 2}]", 50, 760), ("Smith", 90, 760)) for n in range(1, 4)]
    assert numbering.printed(cited) == {}
    heads = [words(n, (str(n + 100), 50, 20), ("F.", 88, 20), ("Author", 102, 20)) for n in range(1, 7)]
    assert numbering.printed(heads)[6] == "106"


def test_a_number_that_stays_the_same_from_page_to_page_is_no_page_number():
    pages = [words(n, ("1", 50, 20), ("2", 150, 20), ("3", 250, 20)) for n in range(1, 9)]
    assert numbering.printed(pages) == {}
