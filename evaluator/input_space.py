"""Input-space analysis: which kinds of input do the official tests use?"""

from dataclasses import dataclass
from typing import Callable

KINDS = ("normal", "boundary", "empty", "invalid", "large")


@dataclass(frozen=True)
class Category:
    kind: str  # one of KINDS
    label: str
    matches: Callable  # receives the arguments of one call


def analyse(categories, calls):
    """Count the test calls in each category. One call may be in several."""
    return [
        {
            "kind": c.kind,
            "label": c.label,
            "tests": sum(bool(c.matches(*call)) for call in calls),
        }
        for c in categories
    ]
