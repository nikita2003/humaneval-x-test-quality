"""Runs the original Python reference solution on the same extra inputs.

HumanEval was written in Python first. Comparing the answers shows whether a bug was
already there, or was added when the problem was translated to Java.
"""

import json
import subprocess
import sys

from evaluator.java_calls import parse_arguments

# Runs in its own process. Prints the answers the way Java would print them.
_SCRIPT = """
import json, re, sys

row, inputs = json.load(sys.stdin)
names = {}
exec(row["prompt"] + row["canonical_solution"], names)
exec(row["test"], names)  # the official Python tests must pass
function = names[re.findall(r"^def (\\w+)", row["prompt"], re.M)[-1]]

def answer(arguments):
    try:
        result = function(*arguments)
    except Exception as error:
        return type(error).__name__
    return str(result).lower() if isinstance(result, bool) else str(result)

print(json.dumps([answer(arguments) for arguments in inputs]))
"""


def run_python_reference(row, spec_checks):
    """Return the Python answer for each check."""
    inputs = [parse_arguments(check.arguments) for check in spec_checks]
    done = subprocess.run(
        [sys.executable, "-I", "-c", _SCRIPT], input=json.dumps([row, inputs]),
        capture_output=True, text=True, timeout=60,
    )
    if done.returncode:
        raise RuntimeError(f"the Python reference failed:\n{done.stderr}")
    return json.loads(done.stdout.splitlines()[-1])
