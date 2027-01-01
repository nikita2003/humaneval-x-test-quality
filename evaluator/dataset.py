"""Downloads and reads the HumanEval-X Java problems."""

import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

# Pinned revision and checksum, so every run uses exactly the same data.
REVISION = "62c78627f3072a1454fa0cb0184737cafe5e4198"
URL = (
    "https://huggingface.co/datasets/THUDM/humaneval-x/resolve/"
    f"{REVISION}/data/java/data/humaneval.jsonl"
)
SHA256 = "2157a77a6ff808020adc20142228b4ff698048c0696b33110786400c47c5d79c"

_METHOD = re.compile(r"public\s+[\w<>\[\], ]+?\s+(\w+)\s*\(")


@dataclass(frozen=True)
class Problem:
    number: int
    method: str
    imports: list
    solution_source: str
    test_source: str

    @property
    def package(self):
        return f"p{self.number:03d}"


def verify_checksum(data):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("dataset checksum mismatch: delete the cached file and retry")


def ensure_dataset(path):
    """Download the dataset if needed, and check that it is the pinned version."""
    path = Path(path)
    if not path.exists():
        with urllib.request.urlopen(URL, timeout=60) as response:
            data = response.read()
        verify_checksum(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    verify_checksum(path.read_bytes())
    return path


def load_problems(path, numbers):
    """Return the requested problems, in the requested order."""
    with open(path, encoding="utf-8") as lines:
        rows = {row["task_id"]: row for row in map(json.loads, lines)}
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
