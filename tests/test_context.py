"""What the AI is told about a paper before it looks at a figure."""
from types import SimpleNamespace

import pytest

from paper2ai import context
from paper2ai.layout import Region

LONG = "The study compares two ways of shopping. " * 10


def told(*regions):
    regions = [(Region(label, (0, 0, 1, 1), 1, i), value) for i, (label, value) in enumerate(regions)]
    return context.about([r for r, _ in regions], {r.order: value for r, value in regions})


@pytest.mark.parametrize(("regions", "sure", "start"), [
    ([("text", LONG), ("doc_title", "Shopping"), ("abstract", "We ask how.")], 3, "Shopping\nWe ask how."),
    ([("doc_title", "Shopping"), ("text", "by A. Author"), ("text", LONG)], 2, "Shopping\nThe study"),
    ([("text", "by A. Author"), ("text", LONG)], 1, "The study"),
    ([("header", "Page 1"), ("text", "short")], 0, "")])
def test_the_best_description_of_the_paper_is_used(regions, sure, start):
    found = told(*regions)
    assert found[0] == sure and found[1].startswith(start)


def page(value):
    return SimpleNamespace(words=[SimpleNamespace(text=word) for word in value.split()])


@pytest.mark.parametrize(("caption", "found"), [
    ("Figure 1. Sales by month", "Sales rose (Fig. 1). They fell later."), ("Figure 11. Other", "See Figure 11."),
    ("Figure 2: Nobody speaks of it", ""), ("A photo of a shop", "")])
def test_sentences_that_name_the_figure_are_found(caption, found):
    pages = [page("We sold shoes. Sales rose (Fig. 1). They fell later. Nothing else hap- pened."),
             page("Figure 1. Sales by month in euros. See Figure 11.")]
    assert context.mentions(pages, caption) == found
