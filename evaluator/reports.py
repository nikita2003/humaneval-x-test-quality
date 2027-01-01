"""Reads the XML reports of JaCoCo (coverage) and PIT (mutation testing)."""

import xml.etree.ElementTree as ElementTree
from collections import defaultdict


def parse_jacoco(xml):
    """Return line and branch counts of each package's Solution class."""
    coverage = {}
    for package in ElementTree.fromstring(xml).iter("package"):
        name = package.get("name")
        solution = package.find(f"class[@name='{name}/Solution']")
        if solution is not None:
            coverage[name] = {
                "line": _counter(solution, "LINE"),
                "branch": _counter(solution, "BRANCH"),
            }
    return coverage


def _counter(element, kind):
    counter = element.find(f"counter[@type='{kind}']")
    if counter is None:  # JaCoCo leaves out counters that would be zero
        return {"covered": 0, "total": 0}
    covered = int(counter.get("covered"))
    return {"covered": covered, "total": covered + int(counter.get("missed"))}


def parse_pit(xml):
    """Return the mutants of each package. Timeouts count as killed, as in PIT."""
    mutants = defaultdict(list)
    for mutation in ElementTree.fromstring(xml).iter("mutation"):
        package = mutation.findtext("mutatedClass").split(".")[0]
        mutants[package].append({
            "killed": mutation.get("detected") == "true",
            "status": mutation.get("status"),
            "line": int(mutation.findtext("lineNumber")),
            "mutator": mutation.findtext("mutator").split(".")[-1],
            "description": mutation.findtext("description"),
        })
    return dict(mutants)
