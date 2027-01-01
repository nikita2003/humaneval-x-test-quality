"""Downloads and reads the HumanEval-X problems."""

import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path

# Pinned revision and checksum, so every run uses exactly the same data.
REVISION = "62c78627f3072a1454fa0cb0184737cafe5e4198"
URL = (
    "https://huggingface.co/datasets/THUDM/humaneval-x/resolve/"
    f"{REVISION}/data/{{language}}/data/humaneval.jsonl"
)
SHA256 = {
    "java": "2157a77a6ff808020adc20142228b4ff698048c0696b33110786400c47c5d79c",
    "python": "f0e21637407b08a725dbc5bfcc20f909049f73564dd0d55dcc11619fa0838849",
}

_METHOD = re.compile(r"public\s+[\w<>\[\], ]+?\s+(\w+)\s*\(")


@dataclass(frozen=True)
class Problem:
    number: int
    method: str
    imports: list
    solution_source: str
    test_source: str
    added_tests: tuple = ()  # our own tests, on top of the official ones

    @property
    def package(self):
        return f"p{self.number:03d}" + ("_improved" if self.added_tests else "")

    def improved(self, tests):
        """The same problem, with our tests added to the official suite."""
        return replace(self, added_tests=tuple(tests))


def verify_checksum(data, language):
    if hashlib.sha256(data).hexdigest() != SHA256[language]:
        raise ValueError("dataset checksum mismatch: delete the cached file and retry")


def ensure_dataset(path, language="java"):
    """Download the dataset if needed, and check that it is the pinned version."""
    path = Path(path)
    if not path.exists():
        with urllib.request.urlopen(URL.format(language=language), timeout=60) as response:
            data = response.read()
        verify_checksum(data, language)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    verify_checksum(path.read_bytes(), language)
    return path


def read_rows(path):
    """Return the raw dataset rows by task id."""
    with open(path, encoding="utf-8") as lines:
        return {row["task_id"]: row for row in map(json.loads, lines)}


def load_problems(path, numbers):
    """Return the requested Java problems, in the requested order."""
    rows = read_rows(path)
    missing = [f"Java/{n}" for n in numbers if f"Java/{n}" not in rows]
    if missing:
        raise ValueError(f"not in the dataset: {', '.join(missing)}")
    return [_to_problem(n, rows[f"Java/{n}"]) for n in numbers]


def _to_problem(number, row):
    declaration = row["declaration"]
    return Problem(
        number=number,
        # A declaration may contain helpers first; the tested method comes last.
        method=_METHOD.findall(declaration)[-1],
        imports=[s for s in declaration.splitlines() if s.startswith("import ")],
        solution_source=declaration + row["canonical_solution"],
        test_source=row["test"],
    )
