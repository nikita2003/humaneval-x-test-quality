import unittest

from evaluator.results import build_result, improvement_row, rank_weakest_first, scan_row, summary_row


class ResultsTest(unittest.TestCase):
    def setUp(self):
        mutants = [
            {"killed": True, "line": 2, "mutator": "A", "description": "x", "status": "KILLED"},
            {"killed": False, "line": 3, "mutator": "B", "description": "y", "status": "SURVIVED"},
        ]
        self.result = build_result(
            number=3, method="f", difficulty="easy",
            source="package p;\nclass Solution {\n  return x;\n}",
            coverage={"line": {"covered": 3, "total": 4}, "branch": {"covered": 0, "total": 0}},
            mutants=mutants,
            categories=[{"kind": "normal", "label": "a", "tests": 2}, {"kind": "large", "label": "b", "tests": 0}],
            calls=5, skipped_calls=1,
            spec_checks=[{"passed": False}, {"passed": True}],
            wrong_programs=[{"passes_official_tests": True}, {"passes_official_tests": False}],
        )

    def test_scores(self):
        self.assertEqual(self.result["mutation_score"], 50.0)
        self.assertEqual(self.result["line_coverage"], 75.0)

    def test_no_branches_is_unknown_not_zero(self):
        self.assertIsNone(self.result["branch_coverage"])

    def test_survivor_shows_its_source_line(self):
        self.assertEqual(self.result["survivors"][0]["code"], "return x;")

    def test_summary_row(self):
        row = summary_row(self.result)
        self.assertEqual(row["mutants_killed"], 1)
        self.assertEqual(row["mutants_total"], 2)
        self.assertEqual(row["missing_categories"], "b")
        self.assertEqual(row["reference_bugs_missed"], 1)
        self.assertEqual(row["test_calls"], 6)
        self.assertEqual(row["wrong_programs_accepted"], 1)


class ImprovementTest(unittest.TestCase):
    def test_compares_the_same_measures_before_and_after(self):
        full = {"line": {"covered": 4, "total": 4}, "branch": {"covered": 4, "total": 4}}
        before = {"problem": "Java/3", "method": "f", "mutation_score": 50.0,
                  "branch_coverage": 75.0, "test_calls": 6}
        row = improvement_row(before, [{"killed": True}] * 3 + [{"killed": False}], full, added=2)
        self.assertEqual((row["mutation_before"], row["mutation_after"]), (50.0, 75.0))
        self.assertEqual((row["branch_before"], row["branch_after"]), (75.0, 100.0))
        self.assertEqual((row["tests_before"], row["tests_after"]), (6, 8))


class ScanTest(unittest.TestCase):
    def test_weakest_suite_comes_first_and_unscored_last(self):
        rows = [
            {"problem": "Java/1", "mutation_score": 90.0},
            {"problem": "Java/2", "mutation_score": None},
            {"problem": "Java/3", "mutation_score": 40.0},
        ]
        self.assertEqual(
            [r["problem"] for r in rank_weakest_first(rows)], ["Java/3", "Java/1", "Java/2"])

    def test_scan_row_without_mutants_has_no_score(self):
        empty = {"covered": 0, "total": 0}
        row = scan_row(number=23, method="strlen", calls=3, mutants=[],
                       coverage={"line": {"covered": 1, "total": 1}, "branch": empty})
        self.assertIsNone(row["mutation_score"])
        self.assertEqual((row["problem"], row["line_coverage"]), ("Java/23", 100.0))
