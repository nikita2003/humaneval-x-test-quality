import tempfile
import unittest
from pathlib import Path

from evaluator.dataset import Problem
from evaluator.problems import SpecCheck, WrongProgram
from evaluator.wrong_programs import check_wrong_programs

# The official test of this small problem only tries f(1).
PROBLEM = Problem(
    number=7, method="f", imports=["import java.util.*;"],
    solution_source="class Solution { public int f(int x) { return x + 1; } }",
    test_source="public class Main { public static void main(String[] a) {"
                " if (new Solution().f(1) != 2) throw new AssertionError(); } }",
)


class WrongProgramsTest(unittest.TestCase):
    def check(self, old, new, added=()):
        with tempfile.TemporaryDirectory() as folder:
            program = WrongProgram("demo", old, new, "5", "6")
            return check_wrong_programs(Path(folder), PROBLEM, [program], list(added))[0]

    def test_wrong_program_accepted_by_the_official_tests(self):
        result = self.check("x + 1", "x * 2")
        self.assertTrue(result["passes_official_tests"])
        self.assertEqual((result["actual"], result["expected"]), ("10", "6"))

    def test_wrong_program_caught_by_the_official_tests(self):
        self.assertFalse(self.check("x + 1", "x + 9")["passes_official_tests"])

    def test_reports_whether_the_added_tests_catch_it(self):
        useless, useful = SpecCheck("1", "2", ""), SpecCheck("3", "4", "")
        self.assertFalse(self.check("x + 1", "x * 2", [useless])["caught_by_added_tests"])
        self.assertTrue(self.check("x + 1", "x * 2", [useless, useful])["caught_by_added_tests"])

    def test_change_must_match_the_reference_exactly_once(self):
        with self.assertRaisesRegex(ValueError, "exactly once"):
            self.check("no such code", "")

    def test_program_that_is_not_wrong_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not wrong"):
            self.check("x + 1", "1 + x")
