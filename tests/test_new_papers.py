import io
import tarfile

import new_papers

SOURCE = r"""\newcommand{\best}[1]{\textbf{#1}}
\begin{document} Text 5\% of it % \begin{table} no \end{table}
\input{tab}
\begin{table}\includegraphics{x}\end{table} \end{document}"""
TABLE = r"\begin{table*}\caption[s]{Means of {all} groups}\begin{tabular}{lr} A & B \\ a & \best{1.5} \\ b & 2 \\ \end{tabular}\end{table*}"


def test_the_tables_of_a_source_are_found_with_their_commands():
    box = io.BytesIO()
    with tarfile.open(fileobj=box, mode="w:gz") as tar:
        for name, value in (("main.tex", SOURCE), ("tab.tex", TABLE)):
            info = tarfile.TarInfo(name)
            info.size = len(value)
            tar.addfile(info, io.BytesIO(value.encode()))
    table, = new_papers.tables_of(new_papers.whole(new_papers.tex_files(box.getvalue())))
    assert table["caption"] == "Means of {all} groups" and table["rows"] == 3 and table["macros"] == [r"\newcommand{\best}[1]{\textbf{#1}}"]


def test_odd_sources():
    grid = r"\begin{deluxetable*}{lr}\tablecaption{Stars}\startdata A & B \\ a & \bad{1} \\ b & 2 \\ \enddata\end{deluxetable*}"
    files = {"letter.tex": r"\begin{document}Dear editor\end{document}", "own.sty": "\\newcommand{\\bad}[1]{%\n  #1$^{*}$}",
             "paper.tex": r"\begin{document}\iffalse " + TABLE + r"\fi " + grid + r"\end{document}"}
    table, = new_papers.tables_of(new_papers.whole(files))
    assert table["caption"] == "Stars" and table["macros"] == ["\\newcommand{\\bad}[1]{\n  #1$^{*}$}"]


def test_a_paper_without_source_has_no_tables():
    assert new_papers.tex_files(b"%PDF-1.7 ...") == {}


def test_a_damaged_source_leaves_the_paper_out_instead_of_ending_the_draw(tmp_path, monkeypatch):
    def broken(paper, out):
        raise EOFError("Compressed file ended")
    monkeypatch.setattr(new_papers, "take", broken)
    monkeypatch.setattr(new_papers, "newest", lambda field, start, until: [("1", "A title")] if not start else [])
    monkeypatch.setattr("sys.argv", ["new_papers.py", str(tmp_path / "out"), "--fields", "cs.CL"])
    new_papers.main()
    assert "EOFError" in (tmp_path / "out" / "left_out.json").read_text("utf-8")


def test_what_was_fetched_is_not_asked_for_again(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(new_papers.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(new_papers, "WAIT", 0)
    monkeypatch.setattr(new_papers.urllib.request, "urlopen", lambda request, timeout: asked.append(1) or io.BytesIO(b"paper"))
    assert new_papers.fetch("https://x") == new_papers.fetch("https://x") == b"paper" and len(asked) == 1
