"""Combines all measurements of a problem and writes them as JSON and CSV."""

import csv
import json


def build_result(number, method, difficulty, source, coverage, mutants, categories,
                 calls, skipped_calls, spec_checks):
    lines = source.split("\n")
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
        "survivors": [
            {**m, "code": lines[m["line"] - 1].strip()} for m in mutants if not m["killed"]
        ],
        "input_categories": categories,
        "spec_checks": spec_checks,
    }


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
    }


def write_results(folder, results):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")
    _write_csv(folder / "summary.csv", [summary_row(r) for r in results])
    _write_csv(folder / "surviving_mutants.csv", [
        {"problem": r["problem"], "line": m["line"], "code": m["code"],
         "mutation": m["description"], "status": m["status"]}
        for r in results for m in r["survivors"]
    ])


def _write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as file:
        if rows:
            writer = csv.DictWriter(file, rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
