from conftest import HEIGHT, put

from paper2ai import pdf

LINES = " ".join(put("A line of running text that fills the whole page from side to side", 50, y) for y in range(100, 400, 14))


def read(path):
    with pdf.Document(path) as document:
        return document.page(1)


def slanted(text, x, y, size, cos=0.6, sin=0.8):
    return f"BT /F1 {size} Tf {cos} {sin} {-sin} {cos} {x} {HEIGHT - y} Tm ({text}) Tj ET"


def test_a_slanted_watermark_does_not_get_into_the_text(make_pdf):
    page = read(make_pdf(f"{LINES} {slanted('Peer Review', 150, 380, 60)}"))
    assert {w.text for w in page.words} == set("A line of running text that fills the whole page from side to side".split())
    assert page.unseen == 10


def test_a_level_watermark_on_the_text_goes_too(make_pdf):
    page = read(make_pdf(f"{LINES} {put('DRAFT', 100, 260, size=90)}"))
    assert "DRAFT" not in "".join(w.text for w in page.words)


def test_a_huge_sign_of_a_formula_is_no_watermark(make_pdf):
    page = read(make_pdf(f"{LINES} {put('S', 100, 220, size=40)}"))
    assert "S" in "".join(w.text for w in page.words)


def test_a_large_title_and_slanted_labels_stay(make_pdf):
    page = read(make_pdf(f"{put('Large title', 50, 60, size=40)} {LINES} {slanted('January', 100, 500, 10)}"))
    assert {"Large", "title"} <= {w.text for w in page.words} and "January" in "".join(w.text for w in page.words)


def test_the_words_of_a_long_slanted_label_are_no_watermark(make_pdf):
    labels = " ".join(slanted(text, 60 + 40 * i, 500, 8, 0.8, 0.6) for i, text in enumerate(["flip pages of a book", "pour milk into a cup"]))
    page = read(make_pdf(f"{LINES} {labels}"))
    assert page.unseen == 0 and "milk" in "".join(w.text for w in page.words)
