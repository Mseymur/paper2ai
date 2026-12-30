"""The picture of the paper that shows how a page is taken apart: the program's own regions, in the program's own order.
Run from the project's top folder: PYTHONPATH=src python docs/paper/draw_page.py PDF PAGE TARGET.png"""
import sys

from PIL import ImageDraw, ImageFont

from paper2ai import layout, pdf

DPI, BY = 200, 200 / 72
ROUTE = {"text": "#1b5e4b", "paragraph_title": "#1b5e4b", "figure_title": "#1b5e4b", "table": "#c98a00", "image": "#c2417c",
         "chart": "#c2417c", "display_formula": "#2563b0", "formula_number": "#2563b0"}
LEFT_OUT = "#8a8a8a"


def main(paper, number, target):
    with pdf.Document(paper) as document:
        page = document.page(int(number))
        seen = document.picture(page.number, dpi=layout.RENDER_DPI, turn=page.turn)
        found = layout.Layout().regions(seen, page.width, page.height)
        picture = document.picture(page.number, dpi=DPI, turn=page.turn).convert("RGB")
    pen, font = ImageDraw.Draw(picture, "RGBA"), ImageFont.load_default(26)
    for region in found:
        colour, box = ROUTE.get(region.label, LEFT_OUT), [side * BY for side in region.box]
        pen.rectangle(box, outline=colour, width=4, fill=colour + "18")
        name = str(region.order + 1)
        wide = pen.textlength(name, font) + 14
        pen.rectangle((box[0] - wide, box[1], box[0], box[1] + 32), fill=colour)
        pen.text((box[0] - wide + 7, box[1]), name, "white", font)
        print(region.order + 1, region.label, round(region.score, 2))
    picture.resize((picture.width * 2 // 3, picture.height * 2 // 3)).quantize(200).save(target, optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
