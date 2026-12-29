import find_all


def test_a_paper_counts_by_its_file_whatever_program_wrote_it():
    truth = {"2611.1v1": "12", "2611.2v1": "30", "2611.3v1": "5"}
    named = ["2611.1v1.pdf", "2611.2v1/markdown.md", "./2611.9v1.md"]
    assert find_all.score(named, truth) == ({"2611.1v1", "2611.2v1"}, {"2611.3v1"}, {"2611.9v1"})
    assert find_all.score(["2611.9v1.md"], truth, {"2611.9v1": "arguable"})[2] == set()
