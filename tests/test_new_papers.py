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
