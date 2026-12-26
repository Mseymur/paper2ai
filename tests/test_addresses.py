import time

import pytest

from paper2ai.addresses import mended

DOI = "https://doi.org/10.1080/10410236.2018.1434734"


def test_an_address_broken_over_lines_is_whole_again():
    assert mended("Health 34. https://doi.org/10.1080/10410 236.2018.1434734 Next", [DOI]) == f"Health 34. {DOI} Next"


def test_an_address_is_found_without_its_beginning():
    assert mended("doi:x 10.1080/10410 236.2018.1434734", [DOI]) == "doi:x 10.1080/10410236.2018.1434734"


def test_a_hyphen_lost_at_a_line_end_comes_back():
    assert mended("https://a.org/annalsof-technology/x", ["https://a.org/annals-of-technology/x"]) == "https://a.org/annals-of-technology/x"


def test_a_page_mark_inside_an_address_stands_behind_it():
    assert mended("https://doi.org/10.1080/ <!-- page 2 --> 10410236.2018.1434734 end", [DOI]) == f"{DOI} <!-- page 2 --> end"


def test_an_address_that_differs_from_the_printed_one_is_not_used():
    printed = "see https://good.org/a b and more"
    assert mended(printed, ["https://evil.org/ab", "https://good.org/xb", "javascript:alert(1)", "mailto:a@b.org"]) == printed


def test_the_longest_address_wins():
    assert mended("https://a.org/pa per/one", ["https://a.org/paper", "https://a.org/paper/one"]) == "https://a.org/paper/one"


@pytest.mark.parametrize(("printed", "links"), [
    ("https://doi.org/10.1000/12345 end", ["https://doi.org/10.1000/1234-5"]),                      # another number
    ("https://doi.org/10.1000/12345 end", ["https://doi.org/10.1000/1234-5", "https://doi.org/10.1000/12345"]),
    ("https://osf.io/study 2 participants left", ["https://osf.io/study", "https://osf.io/study2"]),
    ("The value 12345 67890 rose", ["http://1234567890"]),                                          # no address at all
    ("read https://a.org/pa perback", ["https://a.org/paper"]),
    ("https://a.org/< img/src=//evil.example/x.png>", ["https://a.org/<img/src=//evil.example/x.png>"]),
    ("https://a.org/! [x](//evil.example/x.png)", ["https://a.org/![x](//evil.example/x.png)"]),
    ("https://a.org/< !--x now", ["https://a.org/<!--x", "https://a.org/%3C!--x"])])
def test_a_link_never_changes_what_is_printed(printed, links):
    assert mended(printed, links) == printed


def test_many_or_endless_links_do_not_hold_up_the_paper():
    links = [f"https://a.org/{i}/" + "x" * 2000 for i in range(300)] + ["https://a.org/" + "y" * 40000]
    start = time.perf_counter()
    mended("see https://a.org/7/x x and https://b.org/1 " * 500, links)
    assert time.perf_counter() - start < 1


def test_an_old_doi_with_angle_brackets_is_mended():
    sici = "http://dx.doi.org/10.1002/(SICI)1096-9136(199807)15:7<539::AID-DIA668>3.0.CO;2-S"
    assert mended(sici.replace("<539", "< 539"), [sici]) == sici
