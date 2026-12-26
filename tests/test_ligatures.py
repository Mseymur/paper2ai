from paper2ai.ligatures import restore
from paper2ai.pdf import UNKNOWN, Char

NORMAL, FI, FF, FFI = 3, 5.6, 6, 8.5


def line(*words, font="Text", wide=FI):
    """Letters in a row: "F" stands for a joined letter that the PDF calls "f" and that is `wide`, or as its word says."""
    found, x = [], 0
    for word in words:
        word, own = word if isinstance(word, tuple) else (word, wide)
        for letter in word:
            step = own if letter == "F" else NORMAL if letter == "f" else 5
            found.append(Char("f" if letter == "F" else letter, (x, 0, x + step, 10), 0, font, 400, False, ""))
            x += step
        found.append(None)
        x += 3
    return found


def read(found):
    return "".join(c.text if c else " " for c in restore(found)).split()


def test_a_wide_f_gets_back_the_letters_it_swallowed():
    assert read(line("of", "for", "from", "speciFc", "Frst", ("diFerent", FF), ("diFcult", FFI), ("eFcient", FFI))) \
        == ["of", "for", "from", "specific", "first", "different", "difficult", "efficient"]


def test_a_rare_word_follows_the_other_words_of_the_same_shape():
    assert read(line("of", "for", "from", "Frst", "speciFc", "Fnger", "JoFsh", "CanFeld", "Fuoro")) \
        == ["of", "for", "from", "first", "specific", "finger", "Jofish", "Canfield", f"f{UNKNOWN}uoro"]


def test_reflect_is_not_mistaken_for_effect():
    assert read(line("from", "for", "reFect", "deFection", "conFict")) == ["from", "for", "reflect", "deflection", "conflict"]


def test_letters_set_wide_apart_are_no_loss():
    words = ["for", "from", "inFormation", "Fast", "perForm", "aFter", "oFten"]
    assert read(line(*words)) == [w.replace("F", "f") for w in words]


def test_a_double_f_set_wide_apart_is_no_loss():
    assert read(line("for", "from", "difFiculty", "Frst"))[2] == "difficulty"


def test_the_last_letter_of_a_word_counts_too():
    assert read(line("of", "for", "from", ("diFerent", FF), ("tradeoF", FF)))[-1] == "tradeoff"


def test_a_healthy_text_stays_as_it_is():
    words = ["of", "for", "offer", "first", "effect", "fnord"]
    assert read(line(*words)) == words


def test_joined_letters_the_pdf_spells_out_stay_as_they_are():
    whole = (30, 0, 35.6, 10)                              # PDFium gives each letter of a known "fi" the box of the whole
    found = [*line("of", "for", "from"), *(Char(c, whole, 0, "Text", 400, False, "") for c in "fi"),
             *(Char(c, (x, 0, x + 5, 10), 0, "Text", 400, False, "") for c, x in (("n", 35.6), ("d", 40.6)))]
    assert read(found) == ["of", "for", "from", "find"]


def test_a_font_with_wide_letters_only_is_not_judged():
    assert read(line("Frst")) == ["frst"]


def test_nothing_is_guessed_where_no_word_tells():
    known = line("for", "from", "Frst", "speciFc", "Fnger")
    assert read([*known, *line(("xFq", 7.5))])[-1] == "xf\ufffdq"


def test_a_double_f_the_pdf_spells_out_is_no_loss():
    whole = (0, 0, 6, 10)
    offer = [Char("o", (-5, 0, 0, 10), 0, "Text", 400, False, ""), *(Char("f", whole, 0, "Text", 400, False, "") for _ in "ff"),
             Char("e", (6, 0, 11, 10), 0, "Text", 400, False, ""), Char("r", (11, 0, 16, 10), 0, "Text", 400, False, "")]
    assert read([*line("of", "for", "from"), *offer])[-1] == "offer"


def test_a_missing_space_is_no_missing_letter():
    glued = [Char(c, (x, 0, x + (3 if c == "f" else 5), 10), 0, "Text", 400, False, "")
             for c, x in (("o", 0), ("f", 5), ("t", 10.5), ("h", 15.5), ("e", 20.5))]
    assert read([*line("of", "for", "from"), *glued])[-1] == "ofthe"


def test_a_name_between_two_shapes_is_left_to_the_ai():
    known = line("for", "from", "Frst", "speciFc", "Fnger", ("diFerent", FF), ("eFect", FF))
    assert read([*known, *line(("HoFman", (FI + FF) / 2))])[-1] == "Hof\ufffdman"


def test_of_alone_is_not_turned_into_off():
    assert read(line("for", "from", "oF")) == ["for", "from", "of"]
    lossy = line("for", "from", ("diFerent", FF), ("eFect", FF), ("oFer", FF), ("oF", FF))
    assert read(lossy)[-1] == "off"
