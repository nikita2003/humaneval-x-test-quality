import unittest

from evaluator.results import build_result, summary_row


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
