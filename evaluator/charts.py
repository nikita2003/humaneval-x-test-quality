"""Draws the result charts as PNG files."""

import matplotlib

matplotlib.use("Agg")  # no display needed
import matplotlib.pyplot as plt

from evaluator.input_space import KINDS

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
MEASURES = (
    ("mutation_score", "Mutation score", "#257de0"),
    ("line_coverage", "Line coverage", "#f47230"),
    ("branch_coverage", "Branch coverage", "#00b894"),
)
FULL, PARTIAL, NONE = "#257de0", "#b9d6f7", "#f1f1f1"


def _name(result):
    return f"{result['problem']}\n{result['method']}"


def draw_scores(path, results):
    figure, axes = plt.subplots(figsize=(8, 1.2 + 1.1 * len(results)), layout="constrained")
    for offset, (key, label, color) in enumerate(MEASURES):
        positions = [i + (offset - 1) * 0.26 for i in range(len(results))]
        values = [r[key] for r in results]
        axes.barh(positions, [v or 0 for v in values], height=0.22, color=color, label=label)
        for position, value in zip(positions, values):
            text = "n/a" if value is None else f"{value:g}%"
            axes.text((value or 0) + 1, position, text, va="center", fontsize=9, color=INK)
    _finish_percent_axes(axes, results)
    figure.suptitle("Official tests: coverage and mutation score", color=INK)
    figure.legend(loc="outside lower center", ncols=3, frameon=False)
    _save(figure, path)


def draw_input_space(path, results):
    figure, axes = plt.subplots(figsize=(8, 1.3 + 0.8 * len(results)), layout="constrained")
    for row, result in enumerate(results):
        for column, kind in enumerate(KINDS):
            tested = [c["tests"] > 0 for c in result["input_categories"] if c["kind"] == kind]
            color = FULL if all(tested) else PARTIAL if any(tested) else NONE
            axes.add_patch(plt.Rectangle((column + 0.02, row + 0.03), 0.96, 0.94, color=color, lw=0))
            axes.text(column + 0.5, row + 0.5, f"{sum(tested)} of {len(tested)}",
                      ha="center", va="center", color="white" if color == FULL else INK)
    axes.set_xlim(0, len(KINDS))
    axes.set_ylim(len(results), 0)
    axes.set_xticks([c + 0.5 for c in range(len(KINDS))], KINDS, color=INK)
    axes.set_yticks([r + 0.5 for r in range(len(results))], [_name(r) for r in results], color=INK)
    axes.xaxis.tick_top()
    axes.tick_params(length=0)
    axes.spines[:].set_visible(False)
    figure.suptitle("Input categories used by the official tests", color=INK)
    _save(figure, path)


def draw_improvement(path, rows):
    figure, axes = plt.subplots(figsize=(8, 1.0 + 0.57 * len(rows)), layout="constrained")
    series = (("mutation_before", "Official tests", "#b4b4b4"),
              ("mutation_after", "Official tests + ours", FULL))
    for offset, (key, label, color) in enumerate(series):
        positions = [i + (offset - 0.5) * 0.3 for i in range(len(rows))]
        bars = axes.barh(positions, [r[key] for r in rows], height=0.26, color=color, label=label)
        axes.bar_label(bars, [f"{r[key]:g}%" for r in rows], padding=4, fontsize=9, color=INK)
    _finish_percent_axes(axes, rows)
    figure.suptitle("Mutation score before and after adding tests", color=INK)
    figure.legend(loc="outside lower center", ncols=2, frameon=False)
    _save(figure, path)


def _finish_percent_axes(axes, rows):
    axes.set_yticks(range(len(rows)), [_name(r) for r in rows], color=INK)
    axes.invert_yaxis()
    axes.set_xlim(0, 110)
    axes.set_xticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)], color=MUTED)
    axes.xaxis.grid(True, color=GRID, linewidth=1)
    axes.set_axisbelow(True)
    axes.tick_params(length=0)
    axes.spines[:].set_visible(False)


def draw_score_distribution(path, rows):
    scores = [r["mutation_score"] for r in rows if r["mutation_score"] is not None]
    figure, axes = plt.subplots(figsize=(8, 2.7), layout="constrained")
    counts, edges, bars = axes.hist(scores, bins=range(0, 101, 10), rwidth=0.9, color=FULL)
    axes.bar_label(bars, [f"{int(c)}" if c else "" for c in counts], padding=2, color=INK)
    axes.set_xticks(edges, [f"{int(e)}%" for e in edges], color=MUTED)
    axes.set_yticks([])
    axes.tick_params(length=0)
    axes.spines[["left", "top", "right"]].set_visible(False)
    axes.spines["bottom"].set_color(GRID)
    axes.set_xlabel("Mutation score", color=INK)
    axes.set_ylabel("Number of problems", color=INK)
    figure.suptitle(f"Mutation score of the official tests, {len(scores)} Java problems", color=INK)
    _save(figure, path)


def _save(figure, path):
    # An empty Software field keeps the file identical between matplotlib versions.
    figure.savefig(path, dpi=200, facecolor="white", metadata={"Software": None})
    plt.close(figure)
