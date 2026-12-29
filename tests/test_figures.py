"""Which caption goes with which picture."""
import pytest

from paper2ai import figures, pdf
from paper2ai.figures import group, join_captions
from paper2ai.layout import Region

PAGE = (600, 800)


def page(*parts):
    """(label, top, foot, text) or (label, top, foot, text, left, right) from top to bottom."""
    regions, texts = [], {}
    for i, (label, top, foot, text, *sides) in enumerate(parts):
        left, right = sides or (50, 550)
        regions.append(Region(label, (left, top, right, foot), 0.9, i))
        texts[i] = text
    return regions, texts


def found(*parts):
    regions, texts = join_captions(*page(*parts))
    return [(len(g.members), texts[g.caption.order] if g.caption else "") for g in group(regions, texts, *PAGE)]


def test_a_panel_right_under_the_caption_of_another_figure_belongs_to_its_own():
    assert found(("image", 50, 200, ""), ("figure_title", 205, 225, "Fig. 4. One."), ("image", 232, 400, ""), ("image", 410, 600, ""),
                 ("figure_title", 605, 625, "Fig. 5. Two.")) == [(1, "Fig. 4. One."), (2, "Fig. 5. Two.")]


def test_a_page_with_its_captions_on_the_other_side_is_read_that_way():
    assert found(("table", 50, 300, ""), ("figure_title", 312, 330, "Table 3: One."), ("table", 336, 450, ""),
                 ("figure_title", 462, 480, "Table 4: Two.")) == [(1, "Table 3: One."), (1, "Table 4: Two.")]
    assert found(("figure_title", 50, 60, "Fig. 1. One."), ("image", 72, 300, ""), ("figure_title", 306, 316, "Fig. 2. Two."),
                 ("image", 328, 500, "")) == [(1, "Fig. 1. One."), (1, "Fig. 2. Two.")]


def test_the_caption_is_what_says_table_2():
    assert found(("figure_title", 80, 96, "return in 30 of 192 comparisons"), ("text", 60, 76, "Table 2: Summaries."),
                 ("table", 100, 300, "")) == [(1, "Table 2: Summaries.")]
    assert found(("figure_title", 60, 76, "Summaries of all"), ("table", 100, 300, "")) == [(1, "Summaries of all")]
    assert found(("text", 60, 76, "Table 2 shows more."), ("table", 100, 300, "")) == [(1, "")]


def test_a_page_with_labelled_captions_has_no_others():
    assert found(("figure_title", 50, 60, "(a) First"), ("image", 62, 200, ""), ("figure_title", 205, 215, "Fig. 5. One."),
                 ("figure_title", 228, 238, "(b) Second"), ("image", 240, 400, ""), ("figure_title", 405, 415, "Fig. 6. Two.")) \
        == [(2, "Fig. 5. One."), (2, "Fig. 6. Two.")]


@pytest.mark.parametrize("name, kind", [
    ("Extended Data Table 1", "table"), ("Supplementary Fig. 2", "figure"), ("Algorithm 1 Training", ""), ("Table of contents", None), ("Supplementary material", None)])
def test_labels_are_known_with_a_word_before(name, kind):
    assert bool(figures.NAMED.match(name)) == (kind is not None)
    assert kind is None or figures._kind_of(name) == kind


def test_titles_without_text_are_parts_of_the_figure_but_the_captions_of_a_scan():
    assert found(("figure_title", 50, 60, ""), ("image", 62, 200, ""), ("figure_title", 205, 215, "Fig. 5. One.")) == [(2, "Fig. 5. One.")]
    (only,) = group(*page(("image", 62, 200, ""), ("figure_title", 205, 215, "")), *PAGE)
    assert only.caption.box[1] == 205


def test_a_title_under_a_lone_label_is_part_of_the_caption():
    assert found(("figure_title", 50, 60, "TABLE 1"), ("figure_title", 62, 72, "Search data"), ("table", 80, 300, "")) \
        == [(1, "TABLE 1 Search data")]


def test_rows_of_panels_become_one_figure_and_an_empty_caption_is_none():
    assert found(("image", 50, 200, "", 50, 290), ("image", 50, 200, "", 310, 550), ("figure_title", 201, 206, ""),
                 ("image", 230, 400, ""), ("figure_title", 405, 425, "Fig. 1. All.")) == [(4, "Fig. 1. All.")]
    assert found(("image", 50, 200, ""), ("image", 330, 500, ""), ("figure_title", 505, 525, "Fig. 1.")) == [(1, ""), (1, "Fig. 1.")]


def test_a_drawn_legend_is_part_of_its_figure_but_a_table_with_words_is_not():
    parts = [("image", 50, 200, ""), ("table", 206, 230, ""), ("figure_title", 240, 260, "Fig. 1. One.")]
    assert found(*parts) == [(2, "Fig. 1. One.")]
    assert len(found(parts[0], ("table", 206, 230, "a b c"), parts[2])) == 2
    assert found(parts[0], ("vision_footnote", 206, 218, ""), parts[2]) == [(2, "Fig. 1. One.")]
    assert found(parts[0], ("vision_footnote", 206, 218, "Source: us"), parts[2]) == [(1, "Fig. 1. One.")]
    assert len(found(parts[0], ("figure_title", 201, 205, "Table 1. Two."), parts[1])) == 2


def test_a_picture_belongs_to_the_caption_of_its_own_column():
    assert found(("image", 50, 160, "", 50, 290), ("figure_title", 170, 290, "FIG. 1. One.", 50, 290), ("chart", 50, 160, "", 310, 550),
                 ("chart", 168, 288, "", 310, 550), ("figure_title", 304, 500, "FIG. 2. Two.", 310, 550)) == [(1, "FIG. 1. One."), (2, "FIG. 2. Two.")]


def test_a_loose_panel_goes_to_the_nearest_figure():
    assert found(("image", 50, 200, ""), ("figure_title", 205, 215, "Fig. 8. One."), ("image", 240, 400, "", 50, 290),
                 ("image", 240, 400, "", 300, 550), ("figure_title", 405, 425, "Fig. 9. Two.", 50, 290))[1] == (2, "Fig. 9. Two.")


# ---- Tables that the layout model does not see ----

def _row(y, *starts):
    return [pdf.Word("word", (x, y, x + 30, y + 10), 10, 0, False, False, False) for x in starts]


def _hidden(caption, first_line):
    regions = [Region("figure_title", (0, 100, 300, 110), 0.9, 0), Region("algorithm", (0, 112, 300, 300), 0.9, 1)]
    words = {0: [], 1: [*first_line, *_row(140, 0, 33, 66)]}
    return [r.label for r in figures.with_hidden_tables(regions, {0: caption, 1: "text"}, words, 1000)]


def test_a_table_of_sentences_taken_for_code_is_a_table():
    assert _hidden("TABLE SII. Profiles used in the calculations.", _row(115, 0, 100, 220)) == ["figure_title", "table"]


@pytest.mark.parametrize(("caption", "first_line"), [
    ("Table 5: Response of the model", _row(115, 0, 33, 66)),              # one column of text
    ("Algorithm 1: Search", _row(115, 0, 100, 220)),
    ("Table 2 gives the steps", _row(115, 0, 100, 220))])                  # a sentence, not a caption
def test_code_stays_code(caption, first_line):
    assert _hidden(caption, first_line) == ["figure_title", "algorithm"]


@pytest.mark.parametrize(("label", "y", "is_lost"), [("text", 112, True), ("table", 112, False), ("image", 112, False), ("table", 500, True)])
def test_a_caption_without_its_table_is_noticed(label, y, is_lost):
    regions = [Region("figure_title", (0, 100, 300, 110), 0.9, 0), Region(label, (0, y, 300, y + 90), 0.9, 1)]
    for caption in ("Table 7. Loss weights.", "Fig. 7. Loss."):
        assert bool(figures.alone(regions, {0: caption, 1: "x"}, [], 1000)) == is_lost
    assert not figures.alone(regions, {0: "Figure 7 shows the loss", 1: "x"}, [], 1000)
