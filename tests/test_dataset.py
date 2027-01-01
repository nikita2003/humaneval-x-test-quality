import json
import tempfile
import unittest
from pathlib import Path

from evaluator.dataset import load_problems, verify_checksum

ROW = {
    "task_id": "Java/7",
    "prompt": "unused",
    "declaration": "import java.util.*;\nimport java.lang.*;\n\nclass Solution {\n"
    "    public List<Integer> twice(List<Integer> xs) {\n",
    "canonical_solution": "        return xs;\n    }\n}",
    "test": "public class Main {}",
    "example_test": "",
}


class DatasetTest(unittest.TestCase):
    def load(self, numbers):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.jsonl"
            path.write_text(json.dumps(ROW) + "\n", encoding="utf-8")
            return load_problems(path, numbers)

    def test_extracts_method_name_and_imports(self):
        problem = self.load([7])[0]
        self.assertEqual(problem.method, "twice")
        self.assertEqual(problem.imports, ["import java.util.*;", "import java.lang.*;"])
        self.assertEqual(problem.package, "p007")

    def test_solution_source_is_declaration_plus_canonical_solution(self):
        problem = self.load([7])[0]
        self.assertEqual(
            problem.solution_source, ROW["declaration"] + ROW["canonical_solution"]
        )

    def test_unknown_problem_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "Java/8"):
            self.load([8])

    def test_corrupt_download_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            verify_checksum(b"not the dataset", "java")
