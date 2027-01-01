import unittest

from evaluator.problems import SpecCheck
from evaluator.python_reference import run_python_reference

ROW = {
    "prompt": "def helper(x):\n    return x\n\ndef same(xs, n):\n",
    "canonical_solution": "    return len(xs) == helper(n)\n",
    "test": "def check(f):\n    assert f([1], 1)\n\ncheck(same)\n",
}


class PythonReferenceTest(unittest.TestCase):
    def test_translates_the_java_input_and_answers_in_java_style(self):
        checks = [SpecCheck("Arrays.asList(5, 6), 2", "true", ""), SpecCheck("List.of(), 2", "true", "")]
        self.assertEqual(run_python_reference(ROW, checks), ["true", "false"])

    def test_reference_failing_its_own_tests_is_an_error(self):
        with self.assertRaises(RuntimeError):
            run_python_reference({**ROW, "canonical_solution": "    return False\n"}, [])
