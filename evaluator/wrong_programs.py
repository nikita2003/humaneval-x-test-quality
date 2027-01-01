"""Shows concrete wrong programs: do the official tests accept them?"""

import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

from evaluator.maven_project import java_sources, read_spec_output, write_text
from evaluator.problems import SpecCheck


def check_wrong_programs(root, problem, programs, added_tests):
    """Change the reference solution as described, and run the official tests on it.

    Each program must fail on its own extra input, which proves that it is wrong.
    """
    return [
        _check(Path(root) / "wrong" / problem.package / str(i), problem, program, added_tests)
        for i, program in enumerate(programs)
    ]


def _check(folder, problem, program, added_tests):
    if problem.solution_source.count(program.old) != 1:
        raise ValueError(f"the code to change must appear exactly once: {program.old}")
    wrong = replace(
        problem, solution_source=problem.solution_source.replace(program.old, program.new))
    proof = SpecCheck(program.arguments, program.expected, program.description)

    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    solution, tests = java_sources(wrong, [proof, *added_tests])
    sources = {**solution, **tests}
    del sources["SolutionTest.java"]  # needs JUnit; the official main() is enough here
    for name, text in sources.items():
        write_text(folder / name, text)
    _run("javac", "-encoding", "UTF-8", "-d", folder, *(folder / name for name in sources),
         check=True)

    output = _java(folder, problem, "SpecRunner", check=True).stdout
    result, *added = read_spec_output(output, [proof, *added_tests])
    if result["passed"]:
        raise ValueError(f"this program is not wrong for {program.arguments}")
    return {
        "description": program.description,
        "passes_official_tests": _java(folder, problem, "Main").returncode == 0,
        "caught_by_added_tests": any(not test["passed"] for test in added),
        "input": result["input"],
        "expected": result["expected"],
        "actual": result["actual"],
    }


def _java(folder, problem, name, check=False):
    return _run("java", "-cp", folder, f"{problem.package}.{name}", check=check)


def _run(*command, check):
    return subprocess.run(
        [str(part) for part in command], capture_output=True, text=True, timeout=60, check=check)
