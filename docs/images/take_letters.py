"""Takes the letters of Schibsted Grotesk as outlines, because GitHub shows a picture without its web fonts: once, needs
fonttools and uharfbuzz. Font: https://github.com/google/fonts/tree/main/ofl/schibstedgrotesk (SIL Open Font License 1.1).
python docs/images/take_letters.py SchibstedGrotesk.ttf  writes letters.json:
{weight: {letters: {sign: [width, path]}, pairs}}."""

import json
import sys
from io import BytesIO
from pathlib import Path

import uharfbuzz
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SIGNS = "".join(map(chr, range(32, 127))) + "–—…’“”~©"
WEIGHTS = 400, 700, 800


def letters(path, weight):
    font, data = instantiateVariableFont(TTFont(path), {"wght": weight}), BytesIO()
    font.save(data)
    shaper = uharfbuzz.Font(uharfbuzz.Face(data.getvalue()))
    names, glyphs, size = font.getBestCmap(), font.getGlyphSet(), 1000 / font["head"].unitsPerEm

    def width(words):
        buffer = uharfbuzz.Buffer()
        buffer.add_str(words)
        buffer.guess_segment_properties()
        uharfbuzz.shape(shaper, buffer, {"liga": False, "calt": False})
        return sum(place.x_advance for place in buffer.glyph_positions) * size

    found = {}
    for sign in filter(lambda sign: ord(sign) in names, SIGNS):
        pen = SVGPathPen(glyphs, lambda number: f"{number:.0f}")
        glyphs[names[ord(sign)]].draw(TransformPen(pen, (size, 0, 0, -size, 0, 0)))
        found[sign] = [round(width(sign)), pen.getCommands()]
    pairs = {a + b: round(width(a + b)) - found[a][0] - found[b][0] for a in found for b in found}
    return {"letters": found, "pairs": {pair: by for pair, by in pairs.items() if abs(by) > 2}}


if __name__ == "__main__":
    taken = {str(weight): letters(sys.argv[1], weight) for weight in WEIGHTS}
    (Path(__file__).parent / "letters.json").write_text(json.dumps(taken, ensure_ascii=False, separators=(",", ":")), "utf-8")
