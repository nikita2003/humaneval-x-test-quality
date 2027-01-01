import unittest

from evaluator.input_space import analyse
from evaluator.problems import STUDIED


def hits(number, *calls):
    """Labels of the categories that the given calls cover."""
    result = analyse(STUDIED[number].categories, list(calls))
    return {c["label"] for c in result if c["tests"]}


class InputSpaceTest(unittest.TestCase):
    def test_counts_tests_per_category(self):
        result = analyse(STUDIED[3].categories, [[[]], [[1]], [[1, -1]]])
        counts = {c["label"]: c["tests"] for c in result}
        self.assertEqual(counts["no operations"], 1)
        self.assertEqual(counts["balance returns to exactly 0"], 1)
        self.assertEqual(counts["balance passes the int range"], 0)

    def test_below_zero_categories(self):
        self.assertIn("first operation is a withdrawal", hits(3, [[-1]]))
        self.assertIn("balance passes the int range", hits(3, [[2**31 - 1, 1]]))

    def test_is_sorted_duplicates_above_integer_cache(self):
        label = "value above 127 appears 3+ times"
        self.assertIn(label, hits(126, [[200, 200, 200]]))
        self.assertNotIn(label, hits(126, [[2, 2, 2]]))
        self.assertNotIn(label, hits(126, [[200, 200]]))

    def test_min_path_position_of_one(self):
        grid = [[2, 3, 4], [5, 1, 6], [7, 8, 9]]
        self.assertIn("1 is inside the grid", hits(129, [grid, 3]))
        self.assertIn("1 is in a corner", hits(129, [[[1, 2], [3, 4]], 1]))
        self.assertIn("1 is on an edge", hits(129, [[[2, 1, 3], [4, 5, 6], [7, 8, 9]], 2]))

    def test_every_studied_problem_covers_all_five_kinds(self):
        for number, study in STUDIED.items():
            with self.subTest(number):
                self.assertEqual(
                    {c.kind for c in study.categories},
                    {"normal", "boundary", "empty", "invalid", "large"},
                )
