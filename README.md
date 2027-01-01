# How Good Are the Tests in HumanEval-X?

Final project, Intro to Software Engineering.

A tool that measures how good the official Java tests of the
[HumanEval-X](https://huggingface.co/datasets/THUDM/humaneval-x) benchmark are.

**Report:** [report/report.pdf](report/report.pdf)

## Setup
You need **JDK 17 or newer**, **Python 3.11 or newer**, and internet access for the first run.
Maven is not needed: the included Maven Wrapper downloads it.

```
python -m pip install -r requirements.txt
```

## Run
```
python evaluate.py
```

This downloads the dataset, runs everything and writes `results/`. The first run takes a
minute or more because it downloads the tools. To evaluate only some problems:
`python evaluate.py --problems 3 126`.

To score all 164 problems and rank the weakest test suites (about 2 minutes):

```
python evaluate.py --scan
```

## Output
| File | Content |
|---|---|
| `results/summary.csv` | one row of scores per problem |
| `results/results.json` | all details |
| `results/surviving_mutants.csv` | faulty versions that the official tests accept |
| `results/scores.png` | mutation score and coverage chart |
| `results/input_space.png` | input categories chart |
| `results/improvement.csv`, `improvement.png` | scores before and after adding our tests |
| `results/surviving_mutants_after.csv` | mutants that survive even with our tests |
| `results/reference_checks.csv` | Java and Python reference answers to the extra inputs |
| `results/scan/` | scores of all 164 problems, weakest first |

## What is measured
- **Mutation testing** ([PIT](https://pitest.org), `STRONGER` mutators): killed mutants / total
  mutants. Timeouts count as killed.
- **Code coverage** ([JaCoCo](https://www.jacoco.org/jacoco/)): lines and branches.
- **Input-space analysis**: which normal, boundary, empty, invalid and large inputs are used.
- **Spec checks**: extra inputs whose answer follows from the prompt, run against the
  Java reference solution and the original Python one.
- **Improved suites**: the official tests plus our added tests, for the suites we improved.
- **Wrong programs**: believable buggy versions of the solution, run against the official tests.

## Code
| Path | Role |
|---|---|
| `evaluate.py` | runs all the steps |
| `evaluator/dataset.py` | downloads and reads the problems |
| `evaluator/problems.py` | input categories, spec checks, added tests and wrong programs per problem |
| `evaluator/maven_project.py` | generates and runs the Java project |
| `evaluator/python_reference.py` | runs the Python reference solution on the same inputs |
| `evaluator/wrong_programs.py` | checks whether the official tests accept wrong programs |
| `evaluator/java_calls.py` | reads the inputs from the official tests |
| `evaluator/reports.py`, `results.py`, `charts.py` | read reports, write tables and charts |
| `maven/` | build file with pinned tool versions, and the Maven Wrapper |

Unit tests of the tool: `python -m unittest`

## AI use
Claude Code was used to help design and write this project.
