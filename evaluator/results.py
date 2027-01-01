"""Combines all measurements of a problem and writes them as JSON and CSV."""

import csv
import json


def build_result(number, method, difficulty, source, coverage, mutants, categories,
                 calls, skipped_calls, spec_checks, wrong_programs):
    killed = sum(m["killed"] for m in mutants)
    return {
        "problem": f"Java/{number}",
        "method": method,
        "difficulty": difficulty,
        "test_calls": calls + skipped_calls,
        "unreadable_calls": skipped_calls,
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "mutation_score": _percent(killed, len(mutants)),
        "line_coverage": _percent(**coverage["line"]),
        "branch_coverage": _percent(**coverage["branch"]),
        "survivors": find_survivors(source, mutants),
        "input_categories": categories,
        "spec_checks": spec_checks,
        "wrong_programs": wrong_programs,
    }


def find_survivors(source, mutants):
    """Mutants the tests missed, each with the source line it changes."""
    lines = source.split("\n")
    return [{**m, "code": lines[m["line"] - 1].strip()} for m in mutants if not m["killed"]]


def survivor_rows(problem, survivors):
    return [
        {"problem": problem, "line": m["line"], "code": m["code"],
         "mutation": m["description"], "status": m["status"]}
        for m in survivors
    ]


def _percent(covered, total):
    return round(100 * covered / total, 1) if total else None


def summary_row(result):
    columns = ("problem", "method", "difficulty", "test_calls", "mutants_killed",
               "mutants_total", "mutation_score", "line_coverage", "branch_coverage")
    return {
        **{name: result[name] for name in columns},
        "missing_categories": "; ".join(
            c["label"] for c in result["input_categories"] if not c["tests"]),
        "reference_bugs_missed": sum(not c["passed"] for c in result["spec_checks"]),
        "wrong_programs_accepted": sum(
            p["passes_official_tests"] for p in result["wrong_programs"]),
    }


def improvement_row(before, mutants, coverage, added):
    """Compare the official suite with the same suite plus our added tests."""
    return {
        "problem": before["problem"],
        "method": before["method"],
        "tests_before": before["test_calls"],
        "tests_after": before["test_calls"] + added,
        "mutation_before": before["mutation_score"],
        "mutation_after": _percent(sum(m["killed"] for m in mutants), len(mutants)),
        "branch_before": before["branch_coverage"],
        "branch_after": _percent(**coverage["branch"]),
    }


def write_improvement(folder, rows, survivors):
    _write_csv(folder / "improvement.csv", rows)
    _write_csv(folder / "surviving_mutants_after.csv", survivors)


def scan_row(number, method, calls, mutants, coverage):
    """The automatic measures only, for scanning the whole benchmark."""
    killed = sum(m["killed"] for m in mutants)
    return {
        "problem": f"Java/{number}",
        "method": method,
        "test_calls": calls,
        "mutants_killed": killed,
        "mutants_total": len(mutants),
        "mutation_score": _percent(killed, len(mutants)),
        "line_coverage": _percent(**coverage["line"]),
        "branch_coverage": _percent(**coverage["branch"]),
    }


def rank_weakest_first(rows):
    return sorted(rows, key=lambda r: (r["mutation_score"] is None, r["mutation_score"]))


def write_scan(folder, rows, survivors):
    folder.mkdir(parents=True, exist_ok=True)
    _write_csv(folder / "scan.csv", rows)
    _write_csv(folder / "surviving_mutants.csv", survivors)


def write_results(folder, results):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
    _write_csv(folder / "summary.csv", [summary_row(r) for r in results])
    _write_csv(folder / "surviving_mutants.csv", [
        row for r in results for row in survivor_rows(r["problem"], r["survivors"])])


def write_reference_checks(folder, results):
    """Java and Python reference answers, side by side."""
    _write_csv(folder / "reference_checks.csv", [
        {"problem": r["problem"], "input": c["input"], "expected": c["expected"],
         "java": c["actual"], "python": c["python"]}
        for r in results for c in r["spec_checks"]
    ])


def _write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as file:
        if rows:
            writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
