"""Small PDFs written by hand, a layout that is told what is where, and an AI with prepared answers. The tests need no
network, no AI and no real paper."""
import itertools
import os

import pytest
from PIL import Image

from paper2ai import companies, keys, layout, library, readers, servers

WIDTH, HEIGHT = 600, 800
not_on_windows = pytest.mark.skipif(os.name == "nt", reason="about a Mac or Linux, or names and rights Windows does not have")
ALL_SPACES = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap 1 begincodespacerange <00> <FF> endcodespacerange "
              "1 beginbfrange <41> <7A> [" + "<0020> " * 58 + "] endbfrange endcmap end end")


def pdf_bytes(*pages, rotate=0, box=f"/MediaBox [0 0 {WIDTH} {HEIGHT}]", box_of_all="", form=""):
    """One content stream per page, in PDF syntax. Fonts: F1 Helvetica, F2 Helvetica-Bold, F3 Symbol, F4 with letters
    that are drawn but called a space in the file. `form` is a drawing of 100 x 100 points that pages place with "/X1 Do"."""
    fonts = "/Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >>"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(f'{8 + 2 * i} 0 R' for i in range(len(pages)))}] {box_of_all} >>"]
    objects += [f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} >>" for name in ("Helvetica", "Helvetica-Bold", "Symbol")]
    objects += ["<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 7 0 R >>",
                f"<< /Length {len(ALL_SPACES)} >>\nstream\n{ALL_SPACES}\nendstream"]
    for i, content in enumerate(pages):
        objects.append(f"<< /Type /Page /Parent 2 0 R {box} /Rotate {rotate} "
                       f"/Contents {9 + 2 * i} 0 R /Resources << {fonts} /XObject << /X1 {8 + 2 * len(pages)} 0 R >> >> >>")
        objects.append(f"<< /Length {len(content.encode('latin-1'))} >>\nstream\n{content}\nendstream")
    objects.append(f"<< /Type /XObject /Subtype /Form /BBox [0 0 100 100] /Resources << {fonts} >> /Length {len(form)} >>\n"
                   f"stream\n{form}\nendstream")
    out, places = b"%PDF-1.7\n", []
    for number, body in enumerate(objects, 1):
        places.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1")
    table = "".join(f"{place:010} 00000 n \n" for place in places)
    end = f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
    return out + f"{end}startxref\n{len(out)}\n%%EOF".encode("latin-1")


def put(text, x, y, size=10, font="F1", extra=""):
    """Text with its baseline `y` points below the top of the page."""
    escaped = text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
    return f"BT {extra} /{font} {size} Tf {x} {HEIGHT - y} Td ({escaped}) Tj ET"


class FakeLayout:
    """Regions by page, given as (label, box)."""

    at_once = 1          # the pages come in their order

    def __init__(self, *pages):
        self.pages = iter(pages)

    def regions(self, picture, width, height):
        return [layout.Region(label, box, 0.9, i) for i, (label, box) in enumerate(next(self.pages))]


class FakeReader(readers.Reader):
    """Answers with the next prepared reply for a schema, found by its first field."""

    numbers = itertools.count()

    def __init__(self, **answers):
        super().__init__()
        self.name = f"fake {next(self.numbers)}"          # kept answers belong to one reader
        self.answers = {key: list(value) for key, value in answers.items()}
        self.asked = []

    def _send(self, prompt, picture, schema):
        self.asked.append(prompt)
        answer = self.answers[schema["required"][0]].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture(autouse=True)
def own_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("PAPER2AI_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("PAPER2AI_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(library, "folder", lambda: tmp_path / "Documents of nobody" / "paper2ai")     # never the real one
    monkeypatch.setattr(servers, "PATIENCE", (0, 0, 0))
    monkeypatch.setattr(keys, "_until_the_end", {})
    kept = {}                                                    # never the key store of this computer
    monkeypatch.setattr(keys.keyring, "get_password", lambda service, name: kept.get(name))
    monkeypatch.setattr(keys.keyring, "set_password", lambda service, name, key: kept.update({name: key}))
    monkeypatch.setattr(keys.keyring, "delete_password", lambda service, name: kept.pop(name, None))
    for company in companies.COMPANIES.values():
        monkeypatch.delenv(company.variable, raising=False)


@pytest.fixture
def make_pdf(tmp_path):
    def make(*pages, name="paper.pdf", **how):
        path = tmp_path / name
        path.write_bytes(pdf_bytes(*pages, **how))
        return path
    return make


@pytest.fixture
def picture():
    return Image.new("RGB", (40, 30), "white")
