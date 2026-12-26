import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "evaluation"))
from olmocr_bench import with_heading_rows


def test_bold_rows_below_the_first_count_as_headings():
    table = "| N | S | S |\n| --- | --- | --- |\n| **N** | **a** | **b** |\n| **Group** |  |  |\n| x | 1 | 2 |\n"
    assert with_heading_rows(f"Text\n\n{table}\nMore") == (
        "Text\n\n<table><tr><th>N</th><th>S</th><th>S</th></tr><tr><th>N</th><th>a</th><th>b</th></tr>"
        "<tr><th>**Group**</th><td></td><td></td></tr><tr><th>x</th><td>1</td><td>2</td></tr></table>\n\nMore".replace("**", ""))
    simple = "| N | S |\n| --- | --- |\n| **Group** |  |\n| x | 1 |\n"
    assert with_heading_rows(simple) == simple
