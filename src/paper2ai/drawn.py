"""The lines drawn in a table, found in its picture. They tell where a row or column ends when the words alone do not."""
import numpy as np

SEEN = 40                # of 255: how far a line differs from what lies around it, which may be a shaded row
WHOLE = 0.95             # of the way: a drawn line has no gaps, while the feet of letters and the lines under words do


class Drawn:
    """`box` says which part of the page `picture` shows, in the coordinates of the words."""

    def __init__(self, picture, box):
        self.pixels = np.asarray(picture.convert("L"), dtype=np.int16)
        self.left, self.top = box[0], box[1]
        self.scale = picture.width / (box[2] - box[0])

    def parts_rows(self, x0, x1, y0, y1):
        """A line runs from x0 to x1 somewhere between the heights y0 and y1."""
        return self._is_crossed(self._cut(x0, x1, y0, y1), axis=1)

    def parts_columns(self, x0, x1, y0, y1):
        """A line runs from y0 to y1 somewhere between x0 and x1."""
        return self._is_crossed(self._cut(x0, x1, y0, y1), axis=0)

    def _cut(self, x0, x1, y0, y1):
        across = slice(*(max(0, round((x - self.left) * self.scale)) for x in (x0, x1)))
        down = slice(*(max(0, round((y - self.top) * self.scale)) for y in (y0, y1)))
        return self.pixels[down, across]

    @staticmethod
    def _is_crossed(part, axis):
        return part.size > 0 and bool((np.abs(part - np.median(part)) > SEEN).mean(axis=axis).max() >= WHOLE)
