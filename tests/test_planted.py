"""Every kind of mistake we know, planted in made-up tables. A new kind of mistake gets its line in `attack_checker.errors`, and
from then on this test keeps it out."""
import random
from collections import Counter

import ablate_check
import attack_checker
import pytest

from paper2ai import check, pdf, tables

TABLES = [
    [["Measure", "Glasses", "Phone", "p"], ["Speed (s)", "12.41 [−0.52, −0.31]", "15.07*", "0.021"], ["Errors", "−3.5", "4.25", "0.350"],
     ["Load", "55.12", "", "0.007"], ["Trust", "4-8", "3.91**", "–"], ["Comfort", "2.68", "2.75", "0.418"], ["Total", "118", "120", ""]],
    [["Sample", "Test A", "Test B", "Test C"], ["S1 mild", "+", "−", "7.25"], ["S2 strong", "−", "+", "8.31"], ["S3 none", "−", "−", "9.46"],
     ["S4 both", "+", "", "1.02"], ["S5 late", "+", "−", "2.13"]],
    [["Study", "Task", "People", "Device"], ["Lee 2020", "walking home", "24 students", "HoloLens 2"], ["Kim 2021", "shopping", "18 adults", "Phone"],
     ["Rho 2019", "reading aloud", "31 nurses", "Desktop"], ["Diaz 2022", "cooking", "12 cooks", "Watch"], ["Wolf 2018", "driving", "40 drivers", "Car"]]]


def printed(grid):
    words = []
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            x = 130 * c
            for part in value.split():
                words.append(pdf.Word(part, (x, 14 * r, x + 5 * len(part), 14 * r + 10), 10, 0, False, False, False))
                x += 5 * len(part) + 3
    return words


def table(grid):
    return tables.Table(tuple(tables.Cell(r, c, 1, 1, v, r == 0) for r, row in enumerate(grid) for c, v in enumerate(row)),
                        len(grid), len(grid[0]))


@pytest.mark.parametrize("grid", TABLES)
def test_right_tables_pass(grid):
    assert check.verify(table(grid), printed(grid), Counter()).ok


def test_no_known_mistake_gets_through():
    rnd, planted, missed = random.Random(3), Counter(), Counter()
    for grid in TABLES:
        right, words = table(grid), printed(grid)
        for name, wrong in (e for _ in range(12) for e in attack_checker.errors(right, rnd)):
            verdict = check.verify(wrong, words, Counter())
            planted[name] += 1
            missed[name] += not attack_checker.is_noticed(verdict) and not attack_checker.is_repaired(name, right, verdict.table)
    assert len(planted) >= 20, planted
    assert not +missed


@pytest.mark.parametrize("part", [None, *ablate_check.OFF])
def test_each_part_of_the_check_finds_errors_that_no_other_part_finds(part):
    rnd, missed = random.Random(3), Counter()
    for grid in TABLES:
        for name, wrong in (e for _ in range(6) for e in attack_checker.errors(table(grid), rnd)):
            verdict = ablate_check.verdict_without(part, wrong, printed(grid), Counter(), None)
            missed[ablate_check.KIND_OF[name]] += not attack_checker.is_noticed(verdict) \
                and not attack_checker.is_repaired(name, table(grid), verdict.table)
    assert bool(+missed) == (part is not None), missed
