"""The answers of the check in the paper's table of planted errors. Run from the project's top folder, once the article by
Pini et al. (2023) is converted and its AI answers are kept: python docs/paper/planted_example.py [PDF]"""
import sys

sys.path.insert(0, "evaluation")
from attack_checker import edit

from paper2ai import check, convert, layout, readers


def not_kept(*_):
    raise readers.ReaderError("this answer is not kept; convert the paper first", again=False)


def tables_of(paper, reader):
    """What the check is given for each table of the paper."""
    given, verify = [], check.verify

    def watched(*parts):
        given.append(parts)
        return verify(*parts)

    check.verify = watched
    try:
        convert.convert(paper, reader, layout.Layout(), figures=False)
    finally:
        check.verify = verify
    return given


def main():
    reader = readers.choose("claude", "claude-sonnet-5-6:low")
    reader._send = not_kept                 # asks no AI
    for table, *printed in tables_of(*(sys.argv[1:2] or ["papers/Pini-et-al-2023.pdf"]), reader):
        at = {cell.text: (cell.row, cell.col) for cell in table.cells}
        if "1.149" not in at:
            continue
        swap = lambda a, b: {at[a]: b, at[b]: a}        # noqa: E731
        changes = ({}, {at["4.16 (0.77)"]: "4.18 (0.77)"}, swap("2.93 (0.31)", "2.91 (0.35)"),
                   {at["224.5"]: "−224.5"}, {at["0.89"]: ""})
        for change in changes:
            result = check.verify(edit(table, change), *printed)
            print(change or "nothing changed", f"{result.faults} faults", result.feedback(), sep="\n", end="\n\n")
        return


if __name__ == "__main__":
    main()
