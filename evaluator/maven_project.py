"""Generates one Maven project with a package per problem, and runs it."""

import json
import os
import shutil
import subprocess
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "maven"

# The official tests are a main() method. PIT and JaCoCo need a JUnit test around it.
_JUNIT_TEST = """package {package};
{imports}

class SolutionTest {{
    @org.junit.jupiter.api.Test
    void officialTests() throws Exception {{
        Main.main(new String[0]);
    }}
{added}}}
"""

_ADDED_TEST = """
    @org.junit.jupiter.api.Test
    void added{index}() throws Exception {{
        Solution s = new Solution();
        org.junit.jupiter.api.Assertions.{assertion};
    }}
"""

_SPEC_RUNNER = """package {package};
{imports}

/** Prints what the reference solution returns for each extra input. */
public class SpecRunner {{
    interface Call {{ Object run() throws Exception; }}

    static void print(int index, Call call) {{
        String result;
        try {{
            result = String.valueOf(call.run());
        }} catch (Throwable error) {{
            result = error.getClass().getSimpleName();
        }}
        System.out.println(index + "\\t" + result);
    }}

    public static void main(String[] args) {{
        Solution s = new Solution();
{calls}
    }}
}}
"""


def java_sources(problem, spec_checks):
    """Return the solution files and the test files, as two {name: text} dictionaries.

    The official code is unchanged apart from its package.
    """
    header = f"package {problem.package};\n"
    imports = "\n".join(problem.imports)
    solution = {"Solution.java": header + problem.solution_source}
    tests = {
        "Main.java": header + imports + "\n" + problem.test_source,
        "SolutionTest.java": _JUNIT_TEST.format(
            package=problem.package, imports=imports, added=_added_tests(problem)),
    }
    if spec_checks:
        calls = "\n".join(
            f"        print({i}, () -> s.{problem.method}({check.arguments}));"
            for i, check in enumerate(spec_checks)
        )
        tests["SpecRunner.java"] = _SPEC_RUNNER.format(
            package=problem.package, imports=imports, calls=calls)
    return solution, tests


def _added_tests(problem):
    return "".join(
        _ADDED_TEST.format(index=i, assertion=(
            f"assertEquals({json.dumps(test.expected)}, "
            f"String.valueOf(s.{problem.method}({test.arguments})))"))
        for i, test in enumerate(problem.added_tests)
    )


def generate(root, problems, spec_checks):
    """Write the Maven project, replacing any earlier one."""
    root = Path(root)
    shutil.rmtree(root / "src", ignore_errors=True)
    shutil.rmtree(root / "target", ignore_errors=True)
    for problem in problems:
        solution, tests = java_sources(problem, spec_checks.get(problem.number))
        for kind, files in (("main", solution), ("test", tests)):
            folder = root / "src" / kind / "java" / problem.package
            folder.mkdir(parents=True)
            for name, text in files.items():
                write_text(folder / name, text)
    shutil.copy(TEMPLATE / "pom.xml", root / "pom.xml")


def run_maven(root):
    """Run the tests with coverage, then mutation testing."""
    wrapper = [str(TEMPLATE / "mvnw.cmd")] if os.name == "nt" else ["sh", str(TEMPLATE / "mvnw")]
    goals = ["test", "org.pitest:pitest-maven:mutationCoverage"]
    threads = min(8, max(1, (os.cpu_count() or 2) // 2))  # leave the computer usable
    log = Path(root) / "maven.log"
    with open(log, "w", encoding="utf-8") as output:
        code = subprocess.run(
            [*wrapper, "-B", f"-Dthreads={threads}", "-f", str(Path(root) / "pom.xml"), *goals],
            stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        ).returncode
    if code:
        tail = log.read_text("utf-8", errors="replace").splitlines()[-30:]
        raise RuntimeError("Maven failed. Full log: %s\n%s" % (log, "\n".join(tail)))


def run_spec_checks(root, problem, checks):
    classes = os.pathsep.join(str(Path(root) / "target" / d) for d in ("classes", "test-classes"))
    done = subprocess.run(
        ["java", "-cp", classes, f"{problem.package}.SpecRunner"],
        capture_output=True, text=True, timeout=60, check=True,
    )
    return read_spec_output(done.stdout, checks)


def read_spec_output(output, checks):
    actual = dict(line.split("\t", 1) for line in output.splitlines())
    if len(actual) != len(checks):
        raise ValueError(f"expected {len(checks)} spec results, got {len(actual)}")
    return [
        {
            "input": check.arguments,
            "expected": check.expected,
            "actual": actual[str(i)],
            "passed": actual[str(i)] == check.expected,
            "reason": check.reason,
        }
        for i, check in enumerate(checks)
    ]


def write_text(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")
