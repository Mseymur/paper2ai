from dataclasses import replace

import pytest

from paper2ai import tables


def test_a_simple_table_becomes_markdown():
    table = tables.parse("<table><tr><th>A</th><th>B|C</th></tr><tr><td>*3.83</td><td>1<sup>a</sup></td></tr></table>")[0]
    assert tables.render(table) == "| A | B\\|C |\n| --- | --- |\n| *3.83 | 1<sup>a</sup> |"

    def cell(text):
        return tables.render(tables.parse(f"<table><tr><th>A</th><th>B</th></tr><tr><td>{text}</td><td>x</td></tr></table>")[0]) \
            .split("\n")[2][2:-6]

    assert cell("0.039***") == "0.039***" and cell("p &lt; .05, &gt; 3") == "p < .05, > 3"      # as people search for it
    assert cell("*0.2 (1.1)*") == "\\*0.2 (1.1)\\*" and cell("** a **b") == "\\*\\* a \\*\\*b"      # stars that would vanish
    assert cell("a &lt;img src=x&gt;") == "a &lt;img src=x>" and cell("&lt;b&gt;x&lt;/b&gt;") == "&lt;b>x&lt;/b>"


def test_a_merged_cell_stands_in_every_row_and_column_it_covers():
    source = ("<table><tr><th rowspan=2>Name</th><th colspan=2>Score</th></tr><tr><th>Mean</th><th>SD</th></tr>"
              "<tr><td rowspan=2>x</td><td>1</td><td>2</td></tr><tr><td>3</td><td>4</td></tr></table>")
    table = tables.parse(source)[0]
    assert [(c.text, c.row, c.col) for c in table.cells][2:4] == [("Mean", 1, 1), ("SD", 1, 2)]
    assert tables.render(table) == ("| Name | Score | Score |\n| --- | --- | --- |\n| **Name** | **Mean** | **SD** |\n"
                                    "| x | 1 | 2 |\n| x | 3 | 4 |")


def test_tables_of_a_transcribed_page_are_written_like_all_others():
    page = "Text.\n\n<table><tr><th colspan=2>S</th></tr><tr><td>1</td><td>2</td></tr></table>\n\nMore."
    assert tables.flattened(page) == "Text.\n\n| S | S |\n| --- | --- |\n| 1 | 2 |\n\nMore."
    broken = "<table><tr><td>a</td><td rowspan=2>b</td></tr><tr><td colspan=2>c</td></tr></table>"
    assert tables.flattened(broken) == broken


def test_markup_inside_cells_is_text():
    table = tables.parse("<table><tr><td>p &lt; .05<script>x</script></td><td>a<br>b<br></td></tr></table>")[0]
    assert [c.text for c in table.cells] == ["p &lt; .05x", "a<br>b"]
    assert tables.plain(table.cells[0].text) == "p < .05x"


@pytest.mark.parametrize("source", ["no table", "<table></table>", "<table><tr><td colspan=0>x</td></tr></table>",
                                    "<table><tr><td rowspan=x>x</td></tr></table>", "<table><tr><td colspan=999>x</td></tr></table>",
                                    "<table><tr><td><table></table></td></tr></table>",
                                    "<table><tr><td>a</td><td rowspan=2>b</td></tr><tr><td colspan=2>c</td></tr></table>"])
def test_unusable_replies_are_refused(source):
    with pytest.raises(tables.TableError):
        tables.parse(source)


def test_a_group_heading_over_the_full_width_stays_simple():
    table = tables.parse("<table><tr><th>A</th><th>B</th></tr><tr><td colspan=2>Group</td></tr><tr><td>1</td><td>2</td></tr></table>")[0]
    assert "| **Group** |  |" in tables.render(table)


def test_a_heading_over_the_whole_table_keeps_its_width():
    table = tables.parse('<table><tr><th colspan="2">Action Items</th></tr><tr><td>1</td><td>a</td></tr></table>')[0]
    assert tables.render(table).startswith("| Action Items | Action Items |")


def test_a_group_row_further_down_does_not_need_html():
    table = tables.parse('<table><tr><th>A</th><th>B</th></tr><tr><td colspan="2">Group</td></tr>'
                         '<tr><td>1</td><td>2</td></tr></table>')
    assert "| **Group** |  |" in tables.render(table[0])


def test_the_star_of_a_bold_value_does_not_look_like_three():
    table = tables.parse("<table><tr><th>A</th><th>B</th></tr><tr><td>0.52*</td><td>Age*Sex*Group</td></tr></table>")[0]
    table = table.with_cells([replace(c, strong=c.text == "0.52*") for c in table.cells])      # bold in the PDF
    assert tables.render(table).split("\n")[2] == "| **0.52\\*** | Age\\*Sex\\*Group |"


def test_captions_and_neighbouring_tables_of_a_transcribed_page_stay_apart():
    one = "<table><caption>Table 2. Doses in mg</caption><tr><td>1</td><td>2</td></tr></table>"
    assert tables.flattened(one + "\n" + one.replace("Table 2", "Table 3")) == (
        "Table 2. Doses in mg\n\n| 1 | 2 |\n| --- | --- |\n\nTable 3. Doses in mg\n\n| 1 | 2 |\n| --- | --- |")
