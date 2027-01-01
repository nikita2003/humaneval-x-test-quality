"""What we decided about each studied problem after reading its prompt.

categories:  the input categories the prompt implies.
spec_checks: extra inputs with the answer the prompt requires. They run against the
             reference solution, and a mismatch is a reference bug the tests missed.
"""

from collections import Counter
from dataclasses import dataclass
from itertools import accumulate

from evaluator.input_space import Category

INT_MAX = 2**31 - 1
INTEGER_CACHE_MAX = 127  # Java reuses Integer objects only up to this value


@dataclass(frozen=True)
class SpecCheck:
    arguments: str  # Java source
    expected: str
    reason: str


@dataclass(frozen=True)
class Study:
    difficulty: str
    categories: list
    spec_checks: list


def _balances(operations):
    return list(accumulate(operations))


def _max_repeats(values):
    return max(Counter(values).values(), default=0)


def _sides_touched_by_one(grid):
    """How many grid sides the cell holding 1 touches: 0 inside, 1 edge, 2 corner."""
    last = len(grid) - 1
    row = next(i for i, cells in enumerate(grid) if 1 in cells)
    column = grid[row].index(1)
    return (row in (0, last)) + (column in (0, last))


BELOW_ZERO = Study(
    difficulty="easy",
    categories=[
        Category("normal", "balance goes below zero", lambda ops: min(_balances(ops), default=0) < 0),
        Category("normal", "balance stays at or above zero", lambda ops: min(_balances(ops), default=0) >= 0),
        Category("boundary", "balance returns to exactly 0", lambda ops: 0 in _balances(ops)),
        Category("boundary", "first operation is a withdrawal", lambda ops: bool(ops) and ops[0] < 0),
        Category("boundary", "single operation", lambda ops: len(ops) == 1),
        Category("empty", "no operations", lambda ops: not ops),
        Category("invalid", "null operation", lambda ops: None in ops),
        Category("large", "100+ operations", lambda ops: len(ops) >= 100),
        Category("large", "balance passes the int range", lambda ops: max(_balances(ops), default=0) > INT_MAX),
    ],
    spec_checks=[
        SpecCheck("Arrays.asList(-1)", "true", "a single withdrawal from zero"),
        SpecCheck("Arrays.asList(5, -5)", "false", "zero is not below zero"),
        SpecCheck("Arrays.asList(2000000000, 2000000000)", "false",
                  "two deposits can never make the balance negative"),
    ],
)

IS_SORTED = Study(
    difficulty="medium",
    categories=[
        Category("normal", "sorted, no duplicates", lambda xs: xs == sorted(set(xs))),
        Category("normal", "not sorted", lambda xs: xs != sorted(xs)),
        Category("boundary", "single element", lambda xs: len(xs) == 1),
        Category("boundary", "a value appears exactly twice", lambda xs: _max_repeats(xs) == 2),
        Category("boundary", "a value appears 3+ times", lambda xs: _max_repeats(xs) >= 3),
        Category("empty", "empty list", lambda xs: not xs),
        Category("invalid", "negative number", lambda xs: any(x < 0 for x in xs)),
        Category("large", "100+ elements", lambda xs: len(xs) >= 100),
        Category("large", "value above 127 appears 3+ times",
                 lambda xs: _max_repeats([x for x in xs if x > INTEGER_CACHE_MAX]) >= 3),
    ],
    spec_checks=[
        SpecCheck("Arrays.asList(127, 127, 127)", "false", "three copies of one number"),
        SpecCheck("Arrays.asList(128, 128, 128)", "false", "three copies of one number"),
        SpecCheck("Arrays.asList(200, 200)", "true", "only one duplicate"),
    ],
)

MIN_PATH = Study(
    difficulty="hard",
    categories=[
        Category("normal", "1 is inside the grid", lambda grid, k: _sides_touched_by_one(grid) == 0),
        Category("normal", "even k", lambda grid, k: k % 2 == 0),
        Category("normal", "odd k above 1", lambda grid, k: k % 2 == 1 and k > 1),
        Category("boundary", "1 is on an edge", lambda grid, k: _sides_touched_by_one(grid) == 1),
        Category("boundary", "1 is in a corner", lambda grid, k: _sides_touched_by_one(grid) == 2),
        Category("boundary", "smallest grid (2x2)", lambda grid, k: len(grid) == 2),
        Category("boundary", "shortest path (k = 1)", lambda grid, k: k == 1),
        Category("empty", "empty grid", lambda grid, k: not grid),
        Category("invalid", "k below 1", lambda grid, k: k < 1),
        Category("large", "10x10 grid or larger", lambda grid, k: len(grid) >= 10),
        Category("large", "k of 100 or more", lambda grid, k: k >= 100),
    ],
    spec_checks=[
        SpecCheck("Arrays.asList(Arrays.asList(4, 3), Arrays.asList(2, 1)), 2", "[1, 2]",
                  "the smallest neighbour is on the left"),
        SpecCheck("Arrays.asList(Arrays.asList(4, 2), Arrays.asList(3, 1)), 3", "[1, 2, 1]",
                  "the smallest neighbour is above"),
    ],
)

STUDIED = {3: BELOW_ZERO, 126: IS_SORTED, 129: MIN_PATH}
