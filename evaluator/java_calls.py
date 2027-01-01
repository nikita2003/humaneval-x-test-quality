"""Reads the inputs of `s.method(...)` calls from the official Java tests.

Only literals and lists are supported. Anything else raises UnsupportedExpression and is
counted, so the tool never guesses an input.
"""

import ast
import re

_TOKEN = re.compile(
    r"""\s*(?:
        (?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
      | (?P<number>\d+\.?\d*(?:[eE][+-]?\d+)?[lLdDfF]?)
      | (?P<name>[A-Za-z_][\w.]*)
      | (?P<generic><[\w<>,\s]*>)
      | (?P<symbol>\S)
    )""",
    re.VERBOSE,
)
_CONSTANTS = {"true": True, "false": False, "null": None}


class UnsupportedExpression(ValueError):
    pass


def parse_expression(source):
    """Convert one Java expression to a Python value."""
    values = parse_arguments(source)
    if len(values) != 1:
        raise UnsupportedExpression(source)
    return values[0]


def extract_calls(source, method):
    """Return (arguments of each readable call, number of unreadable calls)."""
    calls, skipped = [], 0
    for match in re.finditer(rf"\bs\.{re.escape(method)}\(", source):
        try:
            calls.append(parse_arguments(_until_closing(source, match.end())))
        except UnsupportedExpression:
            skipped += 1
    return calls, skipped


def _until_closing(source, start):
    """Return the text from start up to the matching closing parenthesis."""
    depth, position = 1, start
    while match := _TOKEN.match(source, position):
        depth += {"(": 1, ")": -1}.get(match["symbol"], 0)
        if depth == 0:
            return source[start:match.start("symbol")]
        position = match.end()
    raise UnsupportedExpression("unbalanced parentheses")


def parse_arguments(source):
    """Convert comma separated Java expressions to a list of Python values."""
    tokens = [m for m in _TOKEN.finditer(source) if m.lastgroup != "generic"]
    values, position = _parse_list(tokens, 0)
    if position != len(tokens):
        raise UnsupportedExpression(source)
    return values


def _parse_list(tokens, position):
    """Parse comma separated values until a closing parenthesis or the end."""
    values = []
    while position < len(tokens) and tokens[position]["symbol"] != ")":
        if values:
            position = _expect(tokens, position, ",")
        value, position = _parse_value(tokens, position)
        values.append(value)
    return values, position


def _parse_value(tokens, position):
    if position >= len(tokens):
        raise UnsupportedExpression("missing value")
    token = tokens[position]
    text = token[token.lastgroup]
    if token["string"]:
        return ast.literal_eval(text), position + 1
    if token["number"]:
        digits = text.rstrip("lLdDfF")
        return (int(digits) if digits.isdigit() else float(digits)), position + 1
    if text == "-":
        value, position = _parse_value(tokens, position + 1)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise UnsupportedExpression("minus before a non-number")
        return -value, position
    if text in _CONSTANTS:
        return _CONSTANTS[text], position + 1
    if text in ("Arrays.asList", "List.of"):
        return _parse_parenthesised(tokens, position + 1)
    if text == "new":
        # new ArrayList<>(other) copies the other list; new ArrayList<>() is empty.
        values, position = _parse_parenthesised(tokens, position + 2)
        if not values:
            return [], position
        if len(values) == 1 and isinstance(values[0], list):
            return values[0], position
    raise UnsupportedExpression(text)


def _parse_parenthesised(tokens, position):
    values, position = _parse_list(tokens, _expect(tokens, position, "("))
    return values, _expect(tokens, position, ")")


def _expect(tokens, position, symbol):
    if position >= len(tokens) or tokens[position]["symbol"] != symbol:
        raise UnsupportedExpression(f"expected {symbol}")
    return position + 1
