from paper2ai.assemble import Block
from paper2ai.furniture import settle


def texts(blocks):
    kept, left_out = settle(blocks)
    return [b.text for b in kept], [item["text"] for item in left_out]


def test_a_line_repeated_in_the_margin_stays_once_and_the_rest_is_listed():
    blocks = [Block("text", n, f"Lee et al. | Reading glasses | {n}", place=0.05) for n in (2, 3, 4)]
    assert texts(blocks) == ([blocks[0].text], [b.text for b in blocks[1:]])


def test_two_alike_lines_or_a_line_in_the_body_or_a_heading_are_no_running_head():
    for blocks in ([Block("text", n, "Yes, always.", place=0.05) for n in (2, 3)], [Block("text", n, "Participant answered:", place=0.5) for n in range(5)],
                   [Block("paragraph_title", n, "TABLE 3", place=0.05) for n in range(5)],
                   [Block("text", n, "Note. Means.", place=0.02 + 0.03 * n) for n in range(4)]):
        assert texts(blocks) == ([b.text for b in blocks], [])


def test_the_title_page_keeps_what_names_the_source_and_drops_phone_numbers():
    page = [Block("doc_title", 1, "A Title"), Block("header", 1, "Journal of Tests 12 (2021) 3-9", place=0.03), Block("footer", 1, "Form 2041-77", place=0.97),
            Block("footer", 1, "doi:10.1145/3290605.3300233", place=0.97), Block("number", 1, "12", place=0.98)]
    assert texts(page) == (["A Title", page[1].text, page[3].text], ["Form 2041-77", "12"])


def test_a_long_foot_that_stands_on_one_page_only_is_no_running_foot():
    note = "Abbreviations: SUS, system usability scale; TLX, task load index; AR, augmented reality glasses"
    head = [Block("header", n, "A running head that is quite long and stands on every single page here", place=0.03) for n in (1, 2, 3)]
    kept, left_out = texts([Block("footer", 4, note, place=0.95), *head])
    assert kept == [note] and len(left_out) == 3


def test_without_other_pages_the_label_decides():
    assert texts([Block("header", 1, "Reading glasses", place=0.03), Block("text", 1, "Body")]) == (["Body"], ["Reading glasses"])


def test_a_short_heading_in_the_margin_of_one_page_stays():
    pages = [Block("text", n, f"Body {n}") for n in range(1, 5)]
    assert "Appendix 2. Method selection" in texts([*pages, Block("header", 3, "Appendix 2. Method selection", place=0.05)])[0]


def test_a_download_stamp_goes_and_side_text_stays():
    assert texts([Block("aside_text", 1, "Downloaded from http://x.example by guest on 3 May"), Block("aside_text", 1, "arXiv:2101.00001v1 [cs.HC] 4 Jan 2021"),
                  Block("aside_text", 2, "3")]) == (["arXiv:2101.00001v1 [cs.HC] 4 Jan 2021"], ["Downloaded from http://x.example by guest on 3 May", "3"])


def test_stamps_of_a_download_leave():
    for stamp in ("Authorized licensed use limited to: Some Library. Downloaded on April 08,2026 at 21:20:16 UTC from IEEE Xplore.",
                  "Document téléchargé depuis www.cairn.info - Some University - 08/10/2014 © P.U.F."):
        blocks = [Block("doc_title", 1, "A title", place=0.1), Block("text", 1, "Words.", place=0.5), Block("footer", 1, stamp, place=0.97)]
        assert [b.text for b in settle(blocks)[0]] == ["A title", "Words."]
