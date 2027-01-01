"""Evaluates the official HumanEval-X Java tests.

python evaluate.py         studies the chosen problems in depth
python evaluate.py --scan  scores all 164 problems, to find the weakest test suites
"""

import argparse
from pathlib import Path

from evaluator import charts, maven_project, reports
from evaluator.dataset import ensure_dataset, load_problems, read_rows
from evaluator.input_space import analyse
from evaluator.java_calls import extract_calls
from evaluator.problems import STUDIED
from evaluator.python_reference import run_python_reference
from evaluator.results import (
    build_result, find_survivors, improvement_row, rank_weakest_first, scan_row,
    summary_row, survivor_rows, write_improvement, write_reference_checks, write_results,
    write_scan,
)
from evaluator.wrong_programs import check_wrong_programs

ROOT = Path(__file__).resolve().parent
PROBLEM_COUNT = 164
PROJECT = ROOT / "build" / "maven-project"


def measure(numbers, spec_checks, added_tests):
    """Run the official tests, and the improved suites, and return the problems, their coverage and their mutants."""
    problems = load_problems(ensure_dataset(ROOT / "build" / "humaneval-java.jsonl"), numbers)
    improved = [p.improved(added_tests[p.number]) for p in problems if added_tests.get(p.number)]
    maven_project.generate(PROJECT, problems + improved, spec_checks)
    print("Running the tests, JaCoCo and PIT (the first run also downloads them)...", flush=True)
    maven_project.run_maven(PROJECT)
    coverage = reports.parse_jacoco((PROJECT / "target/site/jacoco/jacoco.xml").read_text("utf-8"))
    mutants = reports.parse_pit((PROJECT / "target/pit-reports/mutations.xml").read_text("utf-8"))
    return problems, coverage, mutants


def read_source(problem):
    return (PROJECT / "src/main/java" / problem.package / "Solution.java").read_text("utf-8")


def evaluate(numbers):
    problems, coverage, mutants = measure(
        numbers,
        spec_checks={n: STUDIED[n].spec_checks for n in numbers},
        added_tests={n: STUDIED[n].added_tests for n in numbers},
    )
    python_rows = read_rows(ensure_dataset(ROOT / "build" / "humaneval-python.jsonl", "python"))
    results, improvements, survivors_after = [], [], []
    for problem in problems:
        study = STUDIED[problem.number]
        calls, skipped = extract_calls(problem.test_source, problem.method)
        spec_results = maven_project.run_spec_checks(PROJECT, problem, study.spec_checks)
        python_row = python_rows[f"Python/{problem.number}"]
        for check, answer in zip(spec_results, run_python_reference(python_row, study.spec_checks)):
            check["python"] = answer
        results.append(build_result(
            number=problem.number, method=problem.method, difficulty=study.difficulty,
            source=read_source(problem),
            coverage=coverage[problem.package], mutants=mutants[problem.package],
            categories=analyse(study.categories, calls),
            calls=len(calls), skipped_calls=skipped,
            spec_checks=spec_results,
            wrong_programs=check_wrong_programs(
                PROJECT, problem, study.wrong_programs, study.added_tests),
        ))
        if study.added_tests:
            package = problem.improved(study.added_tests).package
            improvements.append(improvement_row(
                results[-1], mutants[package], coverage[package], len(study.added_tests)))
            survivors_after += survivor_rows(
                results[-1]["problem"], find_survivors(read_source(problem), mutants[package]))
    return results, improvements, survivors_after


def scan(folder):
    problems, coverage, mutants = measure(range(PROBLEM_COUNT), {}, {})
    rows, survivors = [], []
    for problem in problems:
        found = mutants.get(problem.package, [])
        calls, skipped = extract_calls(problem.test_source, problem.method)
        row = scan_row(problem.number, problem.method, len(calls) + skipped, found,
                       coverage[problem.package])
        rows.append(row)
        survivors += survivor_rows(row["problem"], find_survivors(read_source(problem), found))
    rows = rank_weakest_first(rows)
    write_scan(folder, rows, survivors)
    charts.draw_score_distribution(folder / "distribution.png", rows)
    print("\nWeakest test suites:")
    for row in rows[:10]:
        print(f"  {row['problem']} {row['method']}: {row['mutation_score']}% "
              f"({row['mutants_killed']}/{row['mutants_total']})")
    print(f"\nResults written to {folder}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--problems", type=int, nargs="+", default=list(STUDIED),
                        choices=list(STUDIED), metavar="N", help="problem numbers, e.g. 3 126")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--scan", action="store_true", help="score all 164 problems instead")
    options = parser.parse_args()
    if options.scan:
        scan(options.output / "scan")
        return

    results, improvements, survivors_after = evaluate(options.problems)
    write_results(options.output, results)
    write_reference_checks(options.output, results)
    write_improvement(options.output, improvements, survivors_after)
    charts.draw_scores(options.output / "scores.png", results)
    if improvements:
        charts.draw_improvement(options.output / "improvement.png", improvements)
    charts.draw_input_space(options.output / "input_space.png", results)

    for result in results:
        row = summary_row(result)
        print(f"\n{row['problem']} {row['method']}: mutation {row['mutation_score']}% "
              f"({row['mutants_killed']}/{row['mutants_total']}), line {row['line_coverage']}%, "
              f"branch {row['branch_coverage']}%")
        print(f"  never tested: {row['missing_categories'] or 'nothing'}")
        for check in result["spec_checks"]:
            if not check["passed"]:
                print(f"  REFERENCE BUG: {result['method']}({check['input']}) returned "
                      f"{check['actual']}, expected {check['expected']} "
                      f"(Python reference: {check['python']})")
            elif check["python"] != check["expected"]:
                print(f"  PYTHON REFERENCE BUG: {result['method']}({check['input']}) returned "
                      f"{check['python']}, expected {check['expected']}")
        for program in result["wrong_programs"]:
            verdict = "ACCEPTED" if program["passes_official_tests"] else "rejected"
            print(f"  WRONG PROGRAM {verdict} by the official tests: {program['description']}; "
                  f"{result['method']}({program['input']}) gives {program['actual']}, "
                  f"expected {program['expected']}. Caught by our added tests: "
                  f"{'yes' if program['caught_by_added_tests'] else 'no'}")
    print("\nOfficial tests -> with our added tests:")
    for row in improvements:
        print(f"  {row['problem']} {row['method']}: mutation {row['mutation_before']}% -> "
              f"{row['mutation_after']}%, branch {row['branch_before']}% -> {row['branch_after']}%")
    print(f"\nResults written to {options.output}")


if __name__ == "__main__":
    main()
