import hashlib
import io

import numpy as np
import pytest

from paper2ai import layout


def region(label, box, score=0.9, order=0):
    return layout.Region(label, box, score, order)


def test_reading_order_follows_direct_links_then_precedence():
    precedence = np.full((3, 3), -5.0)
    precedence[2, 0] = precedence[2, 1] = precedence[0, 1] = 5.0       # 2 before 0 before 1
    links = np.zeros((3, 3))
    links[2, 0] = links[0, 1] = 3.0
    links[1, 2] = 1.0                                                  # would close a loop, so it is not followed
    assert list(layout.reading_ranks(np.array([0, 1, 2]), precedence, links)) == [1, 2, 0]


def test_doubles_and_parts_of_figures_are_dropped():
    found = layout.tidy([region("text", (0, 0, 100, 20), 0.9, 1), region("abstract", (0, 0, 100, 21), 0.6, 0),
                         region("image", (0, 30, 100, 130), 0.9, 2), region("text", (10, 40, 50, 60), 0.9, 3)])
    assert [(r.label, r.order) for r in found] == [("text", 0), ("image", 1)]


def test_a_formula_inside_a_formula_is_not_said_twice():
    found = layout.tidy([region("display_formula", (0, 0, 100, 40), 0.7, 0), region("display_formula", (10, 2, 90, 20), 0.9, 1),
                         region("display_formula", (0, 50, 100, 70), 0.9, 2), region("formula_number", (90, 55, 99, 65), 0.9, 3)])
    assert [r.box[1] for r in found] == [0, 50, 55]


def test_the_model_is_installed_only_when_its_hash_is_right(monkeypatch):
    monkeypatch.setattr(layout.urllib.request, "urlopen", lambda *_, **__: io.BytesIO(b"model"))
    with pytest.raises(RuntimeError, match="hash"):
        layout.model_path()
    assert not layout.is_model_here() and not list((layout.cache_dir() / "layout").iterdir())
    monkeypatch.setattr(layout, "MODEL_SHA256", hashlib.sha256(b"model").hexdigest())
    assert layout.model_path().read_bytes() == b"model" and layout.is_model_here()


def test_network_output_becomes_regions_in_page_coordinates():
    class Session:
        def run(self, _, inputs):
            assert inputs["image"].shape == (1, 3, layout.SIDE, layout.SIDE)
            text, low = layout.LABELS.index("text"), layout.LABELS.index("table")
            found = np.array([[text, 0.9, 10, 20, 110, 20, 110, 60, 10, 60], [low, 0.2, 0, 0, 5, 0, 5, 5, 0, 5]], np.float32)
            return found, None, np.array([[0, 1]]), np.zeros((1, 2, 2)), np.zeros((1, 2, 2)), None
    from PIL import Image
    reader = layout.Layout.__new__(layout.Layout)
    reader._session = Session()
    (only,) = reader.regions(Image.new("RGB", (60, 80)), 600, 800)
    assert only.label == "text" and only.box == (10, 20, 110, 60)
