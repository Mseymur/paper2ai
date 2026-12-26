from dataclasses import replace

from paper2ai.assemble import Block
from paper2ai.continued import NO_CAPTION, name_columns


def table(page, *rows, title=NO_CAPTION, sides=(0.1, 0.9), has_names=False):
    lines = ["| " + " | ".join(row) + " |" for row in rows]
    return Block("table", page, "\n".join([lines[0], "|" + " --- |" * len(rows[0]), *lines[1:]]), title=title, sides=sides,
                 has_names=has_names)


FIRST = table(8, ["", "Phone", "Phone"], ["**ID**", "**Age**", "**Role**"], ["P21", "28", "Nurse"], title="Table 1. People",
              has_names=True)
NEXT = table(9, ["P22", "30", "Clerk"], ["P23", "41", "Driver"])
PAGE = Block("page", 9, "")


def noted(blocks):
    return [b.page for b in name_columns(blocks) if "goes on from page" in b.text]


def test_the_next_page_learns_the_columns_and_so_does_the_page_after():
    out = name_columns([FIRST, PAGE, NEXT, Block("page", 10, ""), replace(NEXT, page=10)])
    assert out[2].text.startswith("> This table goes on from page 8, where its columns are: ID | Phone / Age | Phone / Role.")
    assert out[2].text.endswith(NEXT.text) and "page 9, where its columns are: ID" in out[4].text


def test_other_tables_are_left_alone():
    text = Block("text", 9, "Results follow.")
    for blocks in ([FIRST, PAGE, replace(NEXT, title="Table 2. Tasks")], [FIRST, PAGE, replace(NEXT, sides=(0.1, 0.5))], [FIRST, text, PAGE, NEXT],
                   [FIRST, PAGE, text, NEXT], [FIRST, PAGE, replace(NEXT, page=10)], [FIRST, PAGE, table(9, ["P22", "30"])],
                   [FIRST, PAGE, replace(FIRST, page=9, title=NO_CAPTION)], [replace(FIRST, page=9), NEXT]):
        assert noted(blocks) == []


def test_a_table_with_names_of_its_own_is_another_table():
    assert noted([FIRST, PAGE, table(9, ["Model", "Recall", "Loss"], ["Ours", "91", "88"], has_names=True)]) == []


def test_a_first_row_of_data_is_not_taken_for_names():
    assert noted([table(8, ["P20", "19", "Cook"], ["P21", "28", "Nurse"]), PAGE, NEXT]) == []
    for row in (["", "", "and higher overload."], ["", "A09", "Users can see a far wider range of products, " * 3]):
        assert noted([table(8, row, ["P21", "28", "Nurse"], has_names=True), PAGE, NEXT]) == []


def test_a_piece_that_says_continued_needs_no_same_place():
    assert noted([FIRST, PAGE, replace(NEXT, title="Table 1 (cont.)", sides=(0.2, 0.6))]) == [9]
