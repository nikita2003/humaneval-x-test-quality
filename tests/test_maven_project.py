import tempfile
import unittest
from pathlib import Path

from evaluator.dataset import Problem
from evaluator.maven_project import generate, read_spec_output
from evaluator.problems import SpecCheck

PROBLEM = Problem(
    number=7, method="f", imports=["import java.util.*;"],
    solution_source="import java.util.*;\n\nclass Solution {}",
    test_source="public class Main { /* official */ }",
)


class MavenProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_official_code_is_only_moved_into_a_package(self):
        generate(self.root, [PROBLEM], {})
        solution = (self.root / "src/main/java/p007/Solution.java").read_text("utf-8")
        main = (self.root / "src/test/java/p007/Main.java").read_text("utf-8")
        self.assertEqual(solution, "package p007;\n" + PROBLEM.solution_source)
        self.assertTrue(main.endswith(PROBLEM.test_source))
        self.assertIn("Main.main(", (self.root / "src/test/java/p007/SolutionTest.java").read_text("utf-8"))

    def test_improved_suite_keeps_the_official_tests_and_adds_ours(self):
        improved = PROBLEM.improved([SpecCheck("List.of(1)", "true", "why")])
        generate(self.root, [PROBLEM, improved], {})
        added = (self.root / "src/test/java/p007_improved/SolutionTest.java").read_text("utf-8")
        official = (self.root / "src/test/java/p007/SolutionTest.java").read_text("utf-8")
        self.assertIn("Main.main(", added)
        self.assertIn('assertEquals("true", String.valueOf(s.f(List.of(1))))', added)
        self.assertNotIn("assertEquals", official)

    def test_regenerating_removes_old_problems(self):
        stale = self.root / "src/main/java/p999/Solution.java"
        stale.parent.mkdir(parents=True)
        stale.write_text("old")
        generate(self.root, [PROBLEM], {})
        self.assertFalse(stale.exists())

    def test_spec_check_source_contains_the_call(self):
        generate(self.root, [PROBLEM], {7: [SpecCheck("List.of(1)", "true", "why")]})
        source = (self.root / "src/test/java/p007/SpecRunner.java").read_text("utf-8")
        self.assertIn("s.f(List.of(1))", source)

    def test_spec_output_compares_actual_with_expected(self):
        checks = [SpecCheck("1", "true", "a"), SpecCheck("2", "false", "b")]
        result = read_spec_output("0\ttrue\n1\ttrue\n", checks)
        self.assertEqual([r["passed"] for r in result], [True, False])
        self.assertEqual(result[1]["actual"], "true")

    def test_missing_spec_output_is_an_error(self):
        with self.assertRaises(ValueError):
            read_spec_output("", [SpecCheck("1", "true", "a")])
