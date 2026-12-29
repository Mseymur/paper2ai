"""Figures cut too tight grow over what is drawn right beside them."""
import numpy as np
from PIL import Image

from paper2ai import edges

HEIGHT = 1000            # points; the pictures here have one pixel a point


def page(*boxes):
    pixels = np.full((HEIGHT, 800), 255, np.uint8)
    for x0, y0, x1, y1 in boxes:
        pixels[y0:y1, x0:x1] = 0
    return edges.ink(Image.fromarray(pixels))


def test_a_colour_bar_under_a_map_is_taken_in_whole():
    drawn = page((100, 100, 500, 400), (200, 408, 450, 430))
    assert edges.grown((100, 100, 500, 415), drawn, [], HEIGHT) == (100, 100, 500, 430)
    assert edges.grown((100, 100, 500, 400), drawn, [], HEIGHT) == (100, 100, 500, 430)


def test_white_ends_a_figure_and_a_tight_box_stays_as_it_is():
    drawn = page((100, 100, 500, 400), (100, 440, 500, 500))
    box = (99.3, 99.6, 500.4, 400.2)
    assert edges.grown(box, drawn, [], HEIGHT) == box


def test_a_neighbour_is_not_taken_in():
    drawn = page((100, 100, 500, 400), (100, 405, 500, 420), (505, 100, 700, 400))
    others = [(100, 404, 500, 421), (504, 99, 701, 401)]
    assert edges.grown((100, 100, 500, 400), drawn, others, HEIGHT) == (100, 100, 500, 400)


def test_a_side_moves_only_so_far():
    drawn = page((100, 100, 500, 900))
    assert edges.grown((100, 100, 500, 400), drawn, [], HEIGHT)[3] <= 400 + edges.FURTHEST * HEIGHT


def test_a_frame_around_the_figure_is_not_its_edge_but_an_axis_is():
    frame = [(80, 80, 700, 82), (80, 80, 82, 600), (698, 80, 700, 600), (80, 598, 700, 600)]
    figure = (100, 90, 500, 590)
    assert edges.grown(figure, page(figure, *frame), [], HEIGHT) == figure
    axis = page((100, 100, 500, 400), (100, 406, 500, 408), (300, 410, 330, 420))
    assert edges.grown((100, 100, 500, 400), axis, [], HEIGHT) == (100, 100, 500, 420)
