"""Tables on scanned pages come from the AI alone, so nothing in them may become active, and the reader is told of repeats."""
from types import SimpleNamespace

from PIL import Image

from paper2ai import convert, visuals


def copied(markdown):
    reader = SimpleNamespace(ask=lambda *_: {"markdown": markdown})
    return visuals.read_page(reader, Image.new("RGB", (20, 20))).markdown


def test_a_cell_cannot_load_a_picture_or_act_as_html():
    for cell in ("!<b></b>[x](https://evil.example/a.png)", "&#33;[x](https://evil.example/a.png)", "<<b></b>img src=x>"):
        found = copied(f"<table><tr><td>{cell}</td><td>1</td></tr></table>")
        assert "![" not in found and "<img" not in found


def test_tags_for_looks_are_taken_out_and_cannot_build_another_tag():
    assert copied('For <u>your</u> experience of <span style="font-variant: small-caps">eazy</span>') == "For your experience of eazy"
    assert "<img" not in copied('<<u>img src="https://evil.example/a.png"></u>')


def test_the_head_of_the_file_tells_that_merged_cells_are_repeated():
    report = {"source": "a.pdf", "pages": 1, "version": "1", "reader": "claude", "printed pages": "", "counts": {}, "has tables": True}
    part = copied('<table><tr><th>G</th><th>N</th></tr><tr><td>A</td><td rowspan="2">120</td></tr><tr><td>B</td></tr></table>')
    assert part.count("120") == 2
    assert "merged cells" in convert._front(report, [])
    assert "merged cells" not in convert._front({**report, "has tables": False}, [])
