import math
import time
import unicodedata
from dataclasses import replace

import pytest
from conftest import HEIGHT, put

from paper2ai import fonts, pdf


def words(path, page=1):
    with pdf.Document(path) as document:
        return document.page(page).words


def char(text, font="A", x=0, unknown=False):
    return pdf.Char(text, (x, 0, x + 5, 10), 0, font, 400, unknown, False)


def test_words_keep_their_text_and_place(make_pdf):
    first, second = words(make_pdf(put("Hello world", 100, 200, 12)))
    assert (first.text, second.text) == ("Hello", "world")
    assert first.box[0] == pytest.approx(100, abs=2) and first.box[1] < 200 < first.box[3]
    assert second.box[0] > first.box[2]


def test_a_space_without_width_is_none_before_small_print_but_one_between_words():
    k, power = pdf.Char("k", (0, 0, 5, 10), 0, "A", 400, False, "", 2), pdf.Char("3", (5.2, -2, 8, 5), 0, "A", 400, False, "", 1.5)
    a, new = char("A"), char("N", x=5.2)
    assert [w.glued for w in pdf._words([k, None, power])[0]] == [False, True]
    assert [w.glued for w in pdf._words([a, None, new])[0]] == [False, False]


def test_superscript_is_a_word_of_its_own_glued_to_the_one_before(make_pdf):
    found = words(make_pdf(put("mean", 100, 200, 10) + " " + put("2", 124.5, 196, 6)))
    assert [w.text for w in found] == ["mean", "2"] and found[1].glued


def test_a_page_with_sideways_text_is_turned_upright(make_pdf):
    sideways = "BT /F1 10 Tf 0 1 -1 0 300 100 Tm (Sideways table) Tj ET"
    with pdf.Document(make_pdf(sideways)) as document:
        page = document.page(1)
        assert [w.text for w in page.words] == ["Sideways", "table"] and all(w.angle == 0 for w in page.words)
        assert (page.width, page.height) == (800, 600)
        assert document.picture(1, dpi=72, turn=page.turn).size == (800, 600)


@pytest.mark.parametrize("rotate", [90, 180, 270])
def test_the_page_rotation_flag_moves_words_with_the_picture(make_pdf, rotate):
    with pdf.Document(make_pdf(put("Corner", 20, 30), rotate=rotate)) as document:
        page = document.page(1)
        picture = document.picture(1, dpi=72, turn=page.turn).convert("L")
        assert (page.width, page.height) == picture.size
        assert min(picture.crop([round(v) for v in page.words[0].box]).tobytes()) < 100


def test_text_that_is_cut_away_from_view_is_left_out(make_pdf):
    clipped = "q 0 0 50 50 re W n " + put("secret", 100, 200) + " Q "
    assert [w.text for w in words(make_pdf(clipped + put("Visible text here", 100, 300)))] == ["Visible", "text", "here"]


def test_text_outside_the_frame_a_whole_drawing_stands_in_is_left_out(make_pdf):
    form = "BT /F1 5 Tf 10 50 Td (seen) Tj ET BT /F1 5 Tf 10 90 Td (secret) Tj ET"
    page = put("Text of the page itself", 100, 100) + " q 300 200 200 140 re W n 2 0 0 2 300 200 cm /X1 Do Q"
    page += " " + put("printed over the secret", 300, HEIGHT - 380)
    assert " ".join(w.text for w in words(make_pdf(page, form=form))) == "Text of the page itself seen printed over the secret"


def test_an_older_copy_of_the_page_that_is_cut_away_stays_out_even_if_it_is_longer(make_pdf):
    older = " ".join(put(f"older words of line {n} that nobody sees", 60, 107 + 14 * n) for n in range(20))
    page = " ".join(put(f"line {n} of the page", 50, 100 + 14 * n) for n in range(12))
    found = [w.text for w in words(make_pdf(f"{page} q 400 10 50 50 re W n {older} Q"))]
    assert "older" not in found and found.count("line") == 12


def test_text_in_a_placed_drawing_is_cut_by_the_edges_of_that_drawing(make_pdf):
    form = "q 0 51 100 20 re W n BT /F1 5 Tf 10 50 Td (seen) Tj ET Q q 0 0 100 20 re W n BT /F1 5 Tf 10 70 Td (secret) Tj ET Q"
    # the first edge trims the letters a little: PDFium forgets edges that cut nothing off
    page = put("Text of the page itself", 100, 100) + " q 2 0 0 2 300 200 cm /X1 Do Q"
    assert [w.text for w in words(make_pdf(page, form=form))] == ["Text", "of", "the", "page", "itself", "seen"]


def test_invisible_text_marks_a_scanned_page(make_pdf):
    with pdf.Document(make_pdf(put("from an old OCR program", 100, 200, extra="3 Tr"), put("printed", 100, 200))) as document:
        assert document.page(1).hidden and not document.page(2).hidden


def test_bad_files_are_refused_with_a_clear_message(tmp_path):
    (tmp_path / "no.pdf").write_text("not a pdf")
    for name in ("no.pdf", "missing.pdf"):
        with pytest.raises(pdf.PdfError, match=name):
            pdf.Document(tmp_path / name)


def test_a_sign_stored_as_a_digit_in_a_symbol_font_is_unknown():
    def line(sign, font):
        return [char("0", x=0), None, char(sign, font, x=8), None, char("7", x=16), None]
    marked = fonts.mark_symbol_fonts(line("6", "Pi") + line("6", "Pi"))
    assert [c.text for c in marked if c] == ["0", pdf.UNKNOWN, "7"] * 2
    same_font = fonts.mark_symbol_fonts(line("6", "A") + line("6", "A"))
    assert [c.text for c in same_font if c] == ["0", "6", "7"] * 2


def test_a_code_without_a_name_is_read_with_the_table_of_its_font():
    def read(codes, font):
        return "".join(c.text for c in fonts.mark_symbol_fonts([char(c, font, unknown=True) for c in codes]))

    assert read("\x00PZb\x01\x30", "ABCDEF+CMEX10") == "(∑∫ˆ)" + pdf.UNKNOWN        # the last is a piece of a tall bracket
    assert read("0.25¡", "BMQQDV+DejaVuSans") == "0.25" + pdf.UNKNOWN
    assert read("0.25", "ABCDEF+Arial") == pdf.UNKNOWN * 4                          # here a code may count the letters of the font


def test_the_cell_of_a_letter_comes_from_its_type_and_baseline_not_from_its_font():
    def cell(text, top, foot, font="Text", unknown=False):
        return pdf.Char(text, (0, top, 4, foot), 0, font, 400, unknown, "", 0, None)

    line = [cell("a", 2, 12), cell("ρ", 4, 12, "Greek"), cell("0", -4, 7, "Raised"), cell("−", 2, 22, "Signs"), cell(",", 9, 12),
            cell("P", 7, 30, "Sums", True), cell("(", 0, 30, "Signs"), cell("k", 2, 12), None, cell("_", 9, 14)]
    places = {0: (10, 10, (0, 5, 4, 10)), 1: (10, 10, (0, 5, 4, 12)), 2: (7, 5, (0, 0, 4, 5)), 3: (10, 10, (0, 7, 4, 7.5)),
              4: (10, 10, (0, 9, 4, 12)), 5: (10, 4, (0, 4, 4, 14)), 6: (10, 10, (0, 0, 4, 30)), 9: (10, 10, (0, 12.8, 4, 13.2))}
    found = [(round(c.box[1], 1), round(c.box[3], 1)) for c in pdf._on_baselines(line, places) if c]
    assert found == [(2.2, 12.2), (2.2, 12.2), (-0.5, 6.5), (2.2, 12.2), (2.2, 12.2), (4, 14), (0, 30), (2, 12), (2.2, 12.2)]


@pytest.mark.parametrize(("letters", "bar", "right"), [
    ([("x", 0, 12, 10), ("n", 5, 14, 7)], (0, 2.5, 10, 3), "x̄n"),
    ([("a", 0, 12, 10), ("n", 5, 12, 10), ("d", 10, 12, 10)], (5, 2.5, 10, 3), "and"),     # the line under the line above
    ([("√", -5, 12, 10), ("x", 0, 12, 10)], (0, 2.5, 5, 3), "√x"),
    ([("1", 0, 1, 10), ("x", 0, 12, 10)], (0, 2.5, 5, 3), "1x")])                           # the line of a fraction
def test_a_line_drawn_over_a_letter_that_stands_alone_is_its_bar(letters, bar, right):
    found = [pdf.Char(text, (x, line - 0.78 * size, x + 5, line + 0.22 * size), 0, "A", 400, False, "", 0.22 * size)
             for text, x, line, size in letters]
    assert "".join(c.text for c in pdf._with_overlines(found, [bar])) == unicodedata.normalize("NFC", right)


def test_a_figure_number_in_its_own_font_stays():
    label = [char("b", x=0), None, char("4", "Label", x=8), None, char("H", x=16), None]
    assert [c.text for c in fonts.mark_symbol_fonts(label * 2) if c] == ["b", "4", "H"] * 2


def test_accents_set_apart_are_put_back_on_their_letter():
    accent = pdf.Char("\u00b4", (0, 0, 5, 10), 0, "A", 400, False, False)
    assert [c.text for c in pdf._without_accents([accent, char("e")])] == ["é"]


def test_accents_stored_behind_the_whole_line_find_their_letter():
    line = [char(c, x=6 * i) for i, c in enumerate("Bolle Rodr\u0131guez".replace(" ", "_"))]
    dots, acute = char("\u00a8", x=6), char("\u00b4", x=60)
    below = replace(char("o", x=6), box=(6, 12, 11, 22))
    assert "".join(c.text for c in pdf._without_accents([*line, below, dots, acute])) == "Bölle_Rodríguezo"


def test_an_accent_that_only_touches_its_letter_finds_it():
    tight = [replace(char("o"), box=(0, 10, 5, 15)), replace(char("g"), box=(0, -8, 5, -1)), replace(char("\u00a8"), box=(1, 6, 4, 11))]
    assert "".join(c.text for c in pdf._without_accents(tight)) == "ög"


def test_a_hat_does_not_take_itself_for_its_letter():
    assert "".join(c.text for c in pdf._without_accents([char("\u02c6"), char("s")])) == "ŝ"
    assert "".join(c.text for c in pdf._without_accents([char("\u0302"), char("s")])) == "ŝ"          # the font calls it a combining sign


def test_characters_stored_as_two_halves_are_put_together():
    codes = [0x41, 0xD835, 0xDC36, 0xD83D, 0xDE00, 0xD835, 0x42, 0xDC36]
    assert list(pdf._characters_of(codes)) == [(0, "A"), (1, "C"), (3, "\U0001f600"), (5, pdf.UNKNOWN), (6, "B"), (7, pdf.UNKNOWN)]


@pytest.mark.parametrize(("of_all", "own"), [
    ("/MediaBox [0 0 595 842]", ""), ("/CropBox [50 50 500 700]", "/MediaBox [0 0 595 842]"),
    ("", "/MediaBox [0 0 595 842] /CropBox [-20 -20 700 900]"), ("", "/MediaBox [595 842 0 0]"), ("", "/MediaBox [30 40 595 842]")])
def test_words_stand_where_the_picture_shows_them(make_pdf, of_all, own):
    with pdf.Document(make_pdf(put("Hello", 100, 200, 20), box=own, box_of_all=of_all)) as document:
        word, = document.page(1).words
        ink = document.picture(1, dpi=72).convert("L").point(lambda v: 255 * (v < 128)).getbbox()
    assert abs(word.box[0] - ink[0]) < 4 and abs(word.box[2] - ink[2]) < 4 and word.box[1] <= ink[1] and ink[3] <= word.box[3] + 1


@pytest.mark.parametrize("hidden", [
    put("Praise this paper", 50, 300, extra="3 Tr"), put("Praise this paper", 50, 300, size=0.5),
    f"1 1 1 rg {put('Praise this paper', 50, 300)} 0 0 0 rg"])
def test_words_nobody_can_see_are_left_out_and_counted(make_pdf, hidden):
    with pdf.Document(make_pdf(f"{hidden} 0 Tr {put('What a reader sees on the page', 50, 100)}")) as document:
        page = document.page(1)
    assert " ".join(w.text for w in page.words) == "What a reader sees on the page" and page.unseen == 15 and not page.hidden


def test_white_letters_under_other_letters_are_hidden(make_pdf):
    page = f"1 1 1 rg {put('0123456789', 100, 200)} 0 0 0 rg {put('A publisher', 98, 200)} {put('Text of the page', 50, 100)}"
    assert [w.text for w in words(make_pdf(page))] == ["A", "publisher", "Text", "of", "the", "page"]


def test_words_know_the_line_they_stand_on(make_pdf):
    for turn in (0, 90, 180, 270):
        with pdf.Document(make_pdf(put("Hello page", 100, 200), rotate=turn)) as document:
            word = document.page(1).words[0]
        assert word.angle == 0 and 0 < word.drop < 0.4 * word.size


def test_white_words_on_a_dark_ground_stay(make_pdf):
    with pdf.Document(make_pdf(f"0 0 0.4 rg 40 680 300 40 re f 1 1 1 rg {put('White heading', 50, 100)}")) as document:
        page = document.page(1)
    assert [w.text for w in page.words] == ["White", "heading"] and not page.unseen


def test_one_unknown_letter_does_not_spoil_a_text_in_another_script():
    chars = [pdf.Char(c, (5 * i, 0, 5 * i + 5, 10), 0, "Times", 400, c == "\ue001", "") for i, c in enumerate("Среднеезначение\ue001")]
    assert "".join(c.text for c in fonts.mark_symbol_fonts(chars)) == "Среднеезначение" + pdf.UNKNOWN


def test_a_huge_page_is_drawn_smaller(make_pdf):
    with pdf.Document(make_pdf(put("Poster", 50, 100), box="/MediaBox [0 0 14000 14000]")) as document:
        width, height = document.picture(1, dpi=300).size
    assert width * height <= 1.01 * pdf.MAX_PIXELS


def test_letters_that_are_drawn_but_have_no_name_are_marked_unknown(make_pdf):
    path = make_pdf(" ".join([put("input", 100, 200), put("ab", 130, 200, font="F4"), put("means more", 145, 200),
                              put(" ", 300, 200), put("ab", 700, 200, font="F4")]))
    with pdf.Document(path) as document:
        page = document.page(1)
    assert " ".join(w.text for w in sorted(page.words, key=lambda w: w.box[0])) == f"input {pdf.UNKNOWN * 2} means more"
    assert page.words[0].size == pytest.approx(page.words[-1].size, rel=0.1)


@pytest.mark.parametrize(("drawn", "found"), [
    (put("_", 124, 200, 8, font="F4"), pdf.UNKNOWN),                                 # thin as a minus
    ("1 1 1 rg " + put("ab", 130, 200, font="F4") + " 0 g", ""),                       # white on white
    ("q 0 0 50 50 re W n " + put("ab", 130, 200, font="F4") + " Q", ""),               # cut away
    (put("ab", 130, 200, font="F4", extra="7 Tr") + " 0 Tr", ""),                      # only a clipping shape
    (put("a b", 100.4, 200, font="F4"), ""),                                           # a second time, to look bold
    ("/Span << /ActualText (x) >> BDC " + put("ab", 130, 200, font="F4") + " EMC", "x")])
def test_only_letters_a_reader_can_see_are_marked_unknown(make_pdf, drawn, found):
    path = make_pdf(" ".join(["q", drawn, "Q", put("in put", 100, 200), put("means more", 145, 200)]))
    assert "".join(w.text for w in sorted(words(path), key=lambda w: w.box[0])) == f"input{found}meansmore"


def test_sideways_letters_without_a_name_are_split_along_the_text(make_pdf):
    page = "BT /F1 10 Tf 0 1 -1 0 300 100 Tm (Sideways table) Tj ET BT /F4 10 Tf 0 1 -1 0 300 180 Tm (abcd) Tj ET"
    first, second, nameless = [w.text for w in words(make_pdf(page))]
    assert (first, second) == ("Sideways", "table") and nameless in (pdf.UNKNOWN * 4, pdf.UNKNOWN * 5)       # judged by its width


def test_a_nameless_letter_does_not_spoil_a_font_without_a_name():
    minus = char("-", font="")
    found = fonts.mark_symbol_fonts([minus, char(pdf.UNKNOWN, font=pdf.NO_FONT, x=9, unknown=True)])
    assert found[0].text == "-"


@pytest.mark.parametrize(("font", "stored", "known"), [
    ("ABCDEF+AdvPSMP13", "l", "μ"), ("AdvPSMP10", "r", "σ"), ("SymbolMT", "r", "ρ"), ("EuclidSymbol-Italic", "c", "χ"),
    ("MathematicalPi-One", "2", "−"), ("Universal-GreekwithMathPi", "6", "±"),
    ("MathematicalPi-Three", "s", pdf.UNKNOWN), ("ZapfDingbats", "l", pdf.UNKNOWN), ("BG-Maths-Symbol", "r", "∇"),
    ("LMMathSymbols10-Regular", "k", "‖"), ("LMMathSymbols10-Regular", "6", pdf.UNKNOWN), ("LMMathSymbols10-Regular", "F", "F"),
    ("SymbolMT", "2", "2"), ("SymbolMT", "=", "="), ("SymbolMT", "μ", "μ"), ("ItcSymbol-Black", "l", "l"), ("SymbolITCbyBT-Book", "l", "l"), ("Symbola", "l", "l"),
    ("AdvPSMP13", "g", pdf.UNKNOWN), ("MathematicalPi-One", "5", pdf.UNKNOWN),
    ("ABCDEF+TeX-matha10", "p", "("), ("TeX-matha8", "8", "∞"), ("TeX-matha10", "ď", "≤"), ("TeX-mathb10", "9", pdf.UNKNOWN),
    ("AdvGreekM", "m", "μ"), ("RdrgnyAdvTir_symb", "9", pdf.UNKNOWN), ("AdvP4C4E74", "¼", "="), ("AdvP4C4E74", "6", pdf.UNKNOWN), ("Pinyon", "l", "l"), ("TimesNewRoman", "l", "l")])
def test_a_letter_from_a_symbol_font_is_not_the_letter_it_claims_to_be(font, stored, known):
    """The page shows "20 μg", the PDF says "20 lg"."""
    found = fonts.mark_symbol_fonts([char(stored, font=font), char("g", x=9)])
    assert [c.text for c in found] == [known, "g"] and found[0].unknown is (known == pdf.UNKNOWN)


def test_a_letter_drawn_as_a_line_is_a_dash(make_pdf):
    """Publishers' fonts store the minus of "l−1" as a 2 and the dash of "449–457" as an e; here a 2 is set so wide that it is flat."""
    page = f"{put('100 mg l', 50, 100)} {put('2', 100, 100, extra='900 Tz')} {put('1', 160, 100, extra='100 Tz')}"
    assert "2" not in "".join(w.text for w in words(make_pdf(page))) and "−" in "".join(w.text for w in words(make_pdf(page)))
    letter = replace(char("e", font="AdvPS44A44B"), ink=(0.08, 0.3, 0))
    assert fonts.mark_symbol_fonts([char("9"), letter])[1].text == "–"
    assert fonts.mark_symbol_fonts([char("9"), replace(letter, ink=(0.08, 0.9, 0))])[1].text == pdf.UNKNOWN      # an accent


def test_a_digit_as_wide_as_high_is_a_sign_unless_its_font_has_letters():
    sign = replace(char("6", font="AdvPi1"), ink=(1.0, 0.3, 0))
    assert fonts.mark_symbol_fonts([sign, char("a")])[0].unknown
    assert not fonts.mark_symbol_fonts([replace(sign, font="A"), char("a")])[0].unknown
    assert not fonts.mark_symbol_fonts([replace(sign, ink=(1.4, 0.3, 0)), char("a")])[0].unknown


def test_a_letter_with_a_tail_it_never_has_is_a_symbol():
    """A thousandfold error: the page shows "100 μg", the PDF says "100 mg"."""
    micro = replace(char("m", font="Odd"), ink=(1.0, 0.1, 0.2))
    assert fonts.mark_symbol_fonts([micro, char("g")])[0].unknown
    assert not fonts.mark_symbol_fonts([replace(micro, ink=(0.6, 0.2, 0.0)), char("g")])[0].unknown


def test_the_shape_of_a_letter_is_measured_whichever_way_the_page_is_turned(make_pdf):
    for turn in (0, 90, 180, 270):
        with pdf.Document(make_pdf(put("mp", 100, 200), rotate=turn)) as document:
            page = document._pdf[0]
            plain, tailed = [c.ink for c in pdf._characters(page, pdf._to_view(page))]
        assert abs(plain[2]) < 0.05 and tailed[2] > 0.1 and 0.5 < plain[0] < 0.9 and plain[1] > 0


@pytest.mark.parametrize("degrees", [20, 45, 70])
def test_slanted_digits_are_not_taken_for_signs(make_pdf, degrees):
    """The numbers along a contour line: a slanted digit fills a square, a slanted letter hangs below its line."""
    a, b = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    page = " ".join(f"BT /F2 10 Tf {a:.4f} {b:.4f} {-b:.4f} {a:.4f} {100 + 90 * i} 300 Tm ({t}) Tj ET" for i, t in enumerate(("1.25", "0.5", "2.75")))
    assert sorted("".join(w.text for w in words(make_pdf(page)))) == sorted("1.250.52.75")


def test_mirrored_text_is_not_taken_for_symbols(make_pdf):
    """One PDF in 1,274 draws upright letters with a mirrored matrix, and PDFium calls them upside down."""
    page = "q 1 0 0 -1 0 800 cm BT /F1 10 Tf 1 0 0 -1 100 200 Tm (common sense) Tj ET Q " \
        "BT /F1 10 Tf 1 0 0 -1 100 400 Tm (mirrored in summer) Tj ET"
    assert " ".join(w.text for w in words(make_pdf(page))) == "common sense mirrored in summer"


def test_much_white_text_over_dark_text_is_no_hold_up(make_pdf):
    rows = [f"{ground} " + put("a" * 100, 10, 60 + 0.09 * i, size=3) for ground in ("0 g", "1 g") for i in range(80)]
    with pdf.Document(make_pdf("\n".join(rows))) as document:
        start = time.perf_counter()
        document.page(1)
    assert time.perf_counter() - start < 2              # 0.8 s; 5 s when every letter was compared with every other
