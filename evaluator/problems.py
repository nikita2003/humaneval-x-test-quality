"""What we decided about each studied problem after reading its prompt.

categories:  the input categories the prompt implies.
spec_checks: extra inputs with the answer the prompt requires. They run against the
             reference solution, and a mismatch is a reference bug the tests missed.
added_tests: our improvement of the suite. The reference solution must pass them, because
             mutation testing needs a correct starting point.
wrong_programs: small changes that make the solution wrong, each with an input proving it.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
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
class WrongProgram:
    description: str
    old: str  # code of the reference solution
    new: str  # what replaces it
    arguments: str  # Java source of an input that proves the program wrong
    expected: str


@dataclass(frozen=True)
class Study:
    difficulty: str
    categories: list
    spec_checks: list
    wrong_programs: list = field(default_factory=list)
    added_tests: list = field(default_factory=list)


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
    wrong_programs=[
        WrongProgram("crashes when the list ends with a duplicate",
                     "i < lst.size() - 2", "i <= lst.size() - 2",
                     "Arrays.asList(1, 2, 2)", "true"),
    ],
    added_tests=[
        SpecCheck("Arrays.asList(1, 2, 2)", "true", "the list ends with a duplicate"),
        SpecCheck("Arrays.asList(5, 5, 5)", "false", "only one value, three times"),
        SpecCheck("Arrays.asList(200, 200)", "true", "large values, one duplicate"),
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


def _date_numbers(date):
    """Month and day, or (None, None) if the text is not three numbers."""
    match = re.fullmatch(r"(\d+)-(\d+)-(\d+)", date)
    return (int(match[1]), int(match[2])) if match else (None, None)


def _month_is(*months):
    return lambda date: _date_numbers(date)[0] in months


def _date_is(*dates):
    return lambda date: _date_numbers(date) in dates


VALID_DATE = Study(
    difficulty="medium",
    categories=[
        Category("normal", "31-day month", _month_is(1, 3, 5, 7, 8, 10, 12)),
        Category("normal", "30-day month", _month_is(4, 6, 9, 11)),
        Category("normal", "February date", _month_is(2)),
        Category("boundary", "day 0", lambda date: _date_numbers(date)[1] == 0),
        Category("boundary", "last valid day of a month",
                 _date_is(*((m, 31) for m in (1, 3, 5, 7, 8, 10, 12)),
                          *((m, 30) for m in (4, 6, 9, 11)), (2, 29))),
        Category("boundary", "one day too many",
                 _date_is(*((m, 32) for m in (1, 3, 5, 7, 8, 10, 12)),
                          *((m, 31) for m in (4, 6, 9, 11)), (2, 30))),
        Category("boundary", "month 12", _month_is(12)),
        Category("boundary", "month 0 or 13", _month_is(0, 13)),
        Category("empty", "empty text", lambda date: date == ""),
        Category("invalid", "wrong format",
                 lambda date: date != "" and not re.fullmatch(r"\d\d-\d\d-\d{4}", date)),
        Category("large", "longer than mm-dd-yyyy", lambda date: len(date) > 10),
    ],
    spec_checks=[
        SpecCheck('"02-29-2020"', "true", "the prompt allows 29 days in February"),
        SpecCheck('"02-30-2020"', "false", "the prompt allows at most 29 days in February"),
        SpecCheck('"03-31-2000"', "true", "March has 31 days"),
        SpecCheck('"03-11-2000-99"', "false", "the format must be mm-dd-yyyy"),
    ],
    wrong_programs=[
        WrongProgram("has no February rule",
                     "if (month == 2 && (day < 1 || day > 29)) {", "if (false) {",
                     '"02-30-2020"', "false"),
    ],
    added_tests=[
        SpecCheck('"02-29-2020"', "true", "last day of February"),
        SpecCheck('"02-30-2020"', "false", "one day too many in February"),
        SpecCheck('"02-01-2020"', "true", "first day of February"),
        SpecCheck('"01-31-2020"', "true", "last day of a 31-day month"),
        SpecCheck('"04-30-2020"', "true", "last day of a 30-day month"),
        SpecCheck('"04-01-2020"', "true", "first day of a 30-day month"),
        SpecCheck('"12-31-2020"', "true", "last month"),
        SpecCheck('"13-01-2020"', "false", "one month too many"),
        SpecCheck('"06/04/2020"', "false", "wrong separator, an example from the prompt"),
    ],
)


def _overlap(first, second):
    return min(first[1], second[1]) - max(first[0], second[0])


def _is_prime(n):
    return n > 1 and all(n % i for i in range(2, int(n**0.5) + 1))


def _overlap_is(condition):
    return lambda first, second: condition(_overlap(first, second))


INTERSECTION = Study(
    difficulty="medium",
    categories=[
        Category("normal", "length is a prime above 2", _overlap_is(lambda n: n > 2 and _is_prime(n))),
        Category("normal", "length is not prime (4 or more)", _overlap_is(lambda n: n > 3 and not _is_prime(n))),
        Category("boundary", "intervals share one point", _overlap_is(lambda n: n == 0)),
        Category("boundary", "length 1", _overlap_is(lambda n: n == 1)),
        Category("boundary", "length 2 (smallest prime)", _overlap_is(lambda n: n == 2)),
        Category("empty", "intervals do not meet", _overlap_is(lambda n: n < 0)),
        Category("invalid", "start is after end", lambda a, b: a[0] > a[1] or b[0] > b[1]),
        Category("large", "length of 100 or more", _overlap_is(lambda n: n >= 100)),
    ],
    spec_checks=[
        SpecCheck("Arrays.asList(0, 3), Arrays.asList(0, 9)", "YES", "3 is prime"),
        SpecCheck("Arrays.asList(0, 4), Arrays.asList(0, 9)", "NO", "4 is not prime"),
        SpecCheck("Arrays.asList(0, 97), Arrays.asList(0, 200)", "YES", "97 is prime"),
    ],
    wrong_programs=[
        WrongProgram("calls every length above 1 prime",
                     "if (length % i == 0) {", "if (false) {",
                     "Arrays.asList(0, 4), Arrays.asList(0, 9)", "NO"),
    ],
    added_tests=[
        SpecCheck("Arrays.asList(0, 3), Arrays.asList(0, 9)", "YES", "smallest odd prime"),
        SpecCheck("Arrays.asList(0, 4), Arrays.asList(0, 9)", "NO", "smallest non-prime above 1"),
        SpecCheck("Arrays.asList(0, 9), Arrays.asList(-5, 20)", "NO", "odd but not prime"),
        SpecCheck("Arrays.asList(0, 97), Arrays.asList(0, 200)", "YES", "large prime"),
    ],
)

STUDIED = {124: VALID_DATE, 127: INTERSECTION, 126: IS_SORTED, 129: MIN_PATH, 3: BELOW_ZERO}
