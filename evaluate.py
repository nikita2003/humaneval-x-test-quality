"""Evaluates the official HumanEval-X Java tests. Usage: python evaluate.py"""

import argparse
from pathlib import Path

from evaluator import charts, maven_project, reports
from evaluator.dataset import ensure_dataset, load_problems
from evaluator.input_space import analyse
from evaluator.java_calls import extract_calls
from evaluator.problems import STUDIED
from evaluator.results import build_result, summary_row, write_results

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "build" / "maven-project"


def evaluate(numbers):
    problems = load_problems(ensure_dataset(ROOT / "build" / "humaneval-java.jsonl"), numbers)
    maven_project.generate(PROJECT, problems, {n: STUDIED[n].spec_checks for n in numbers})
    print("Running the tests, JaCoCo and PIT (the first run also downloads them)...")
    maven_project.run_maven(PROJECT)
    coverage = reports.parse_jacoco((PROJECT / "target/site/jacoco/jacoco.xml").read_text("utf-8"))
    mutants = reports.parse_pit((PROJECT / "target/pit-reports/mutations.xml").read_text("utf-8"))

    results = []
    for problem in problems:
        study = STUDIED[problem.number]
        calls, skipped = extract_calls(problem.test_source, problem.method)
        source = PROJECT / "src/main/java" / problem.package / "Solution.java"
        results.append(build_result(
            number=problem.number, method=problem.method, difficulty=study.difficulty,
            source=source.read_text("utf-8"),
            coverage=coverage[problem.package], mutants=mutants[problem.package],
            categories=analyse(study.categories, calls),
            calls=len(calls), skipped_calls=skipped,
            spec_checks=maven_project.run_spec_checks(PROJECT, problem, study.spec_checks),
        ))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problems", type=int, nargs="+", default=list(STUDIED),
                        choices=list(STUDIED), metavar="N", help="problem numbers, e.g. 3 126")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    options = parser.parse_args()

    results = evaluate(options.problems)
    write_results(options.output, results)
    charts.draw_scores(options.output / "scores.png", results)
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
                      f"{check['actual']}, expected {check['expected']}")
    print(f"\nResults written to {options.output}")


if __name__ == "__main__":
    main()
