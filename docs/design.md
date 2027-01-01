# Design, step 1: the tool on three problems

## Goal
One command, `python evaluate.py`, measures the official HumanEval-X Java tests and
writes CSV/JSON results and charts. Step 1 covers three problems. The same code must later
run on all 164 (step 2).

## Starter problems
| Problem | Level | Why |
|---|---|---|
| Java/3 `belowZero` | easy | one loop, one boundary (`< 0`) |
| Java/126 `isSorted` | medium | the reference solution is wrong for repeated values above 127 |
| Java/129 `minPath` | harder | 2D grid, four neighbour checks |

After the 164-problem scan, the two weakest suites were added: Java/124 `validDate` and
Java/127 `intersection`. Java/3 stays as a suite with perfect scores.

## How it works
1. **Load**: download the dataset once from a pinned revision, and check its hash.
2. **Generate**: build one Maven project with one package per problem. `Solution` is the
   reference code. The official `Main` test is kept unchanged, and a small JUnit test calls it.
3. **Measure**: JaCoCo gives line and branch coverage. PIT gives the mutation score.
4. **Analyse inputs**: extract the inputs of each official test call and sort them into
   normal, boundary, empty, invalid and large. Report the missing categories.
5. **Report**: `results/summary.csv`, `results/results.json`, the list of surviving mutants,
   and charts.

## Approaches considered
- **One Maven project for all problems (chosen)**: one build, so it can scale to 164.
- One Maven project per problem: better isolated, but repeats Maven start-up 164 times.
- Our own mutator: full control, but more code to write, explain and defend than PIT.

## Decisions
- Python runs the process and draws the charts. Maven Wrapper means Maven is not a dependency.
- Mutation score = killed / total, as in the assignment. Timeouts count as killed.
- Surviving mutants are inspected by hand, because some behave the same as the original.
- Input categories are defined per problem, from its prompt.
- Tool versions are pinned. The tool has its own unit tests.

## Not in step 1
The 164-problem scan, improved tests, other languages, the report and the slides.

## Done when
- The single command works from a fresh clone.
- All three problems have coverage, mutation and input results.
- The Java/126 bug is reproduced by the tool's output.
