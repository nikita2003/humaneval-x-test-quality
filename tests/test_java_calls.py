import unittest

from evaluator.java_calls import UnsupportedExpression, extract_calls, parse_expression


class ParseExpressionTest(unittest.TestCase):
    def test_literals(self):
        for source, expected in [
            ("-3", -3), ("2.5", 2.5), ("7L", 7), ("true", True), ("null", None),
            ('"a,(\\"b"', 'a,("b'), ("'x'", "x"),
        ]:
            with self.subTest(source):
                self.assertEqual(parse_expression(source), expected)

    def test_nested_lists(self):
        source = "new ArrayList<>(Arrays.asList(List.of(1, -2), Arrays.asList()))"
        self.assertEqual(parse_expression(source), [[1, -2], []])

    def test_empty_constructor_is_an_empty_list(self):
        self.assertEqual(parse_expression("new ArrayList<Integer>()"), [])

    def test_arithmetic_is_reported_not_guessed(self):
        with self.assertRaises(UnsupportedExpression):
            parse_expression("1 + 2")


class ExtractCallsTest(unittest.TestCase):
    def test_finds_every_call_with_its_arguments(self):
        source = '!s.f(Arrays.asList(1, 2), 3), s.f(List.of(), 0) == true, s.other(9)'
        calls, skipped = extract_calls(source, "f")
        self.assertEqual(calls, [[[1, 2], 3], [[], 0]])
        self.assertEqual(skipped, 0)

    def test_parentheses_inside_strings_do_not_end_the_call(self):
        calls, _ = extract_calls('s.f(")(", 1)', "f")
        self.assertEqual(calls, [[")(", 1]])

    def test_counts_calls_it_cannot_read(self):
        calls, skipped = extract_calls("s.f(x), s.f(1)", "f")
        self.assertEqual((calls, skipped), ([[1]], 1))
