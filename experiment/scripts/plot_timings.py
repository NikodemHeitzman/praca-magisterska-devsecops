"""Figures of the pipeline times for the thesis (E09-07; docs/metodyka.md, 4.2, metrics M4 and M5).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/plot_timings.py [OUTPUT_DIR]

Writes each figure as PDF and SVG (vector) to OUTPUT_DIR (default: experiment/analysis/timings):
    fig-boxplot     T_wait of every (variant, trigger) pair, with all 20 measurements
    fig-run-order   T_wait in the order of measurement, shows drift and disturbances
    fig-jobs-b-pr   jobs of variant B on a pull request: median start, duration and kind of work
Numbers come from analyze_timings.py. The files carry no timestamps, so a rerun gives the same bytes.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_timings as at  # noqa: E402

WIDTH = 6.3  # inches, text width of an A4 page with 2.5 cm margins
INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
COLORS = {"A": "#257de0", "B": "#f47230"}
T_WAIT = "czas oczekiwania $T_{czek}$ [s]"
MARKERS = {"A": "o", "B": "s"}
NAMES = {"A": "A (potok bazowy)", "B": "B (DevSecOps)"}
TRIGGERS = {"pr": "pull request", "main": "gałąź główna"}
PHASE_COLORS = dict(zip(at.PHASES, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]))

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5, "mathtext.default": "regular", "axes.titlesize": 9, "axes.titlelocation": "left",
    "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
    "pdf.fonttype": 42, "svg.fonttype": "path", "svg.hashsalt": "e09-07",
})


def save(fig, out, name):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(out / f"{name}.svg", metadata={"Date": None})
    plt.close(fig)


def boxplot(runs, out):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 3.1), sharey=True, layout="constrained")
    for ax, trigger in zip(axes, TRIGGERS):
        for x, variant in enumerate("AB"):
            values = runs[(runs.trigger == trigger) & (runs.variant == variant)].t_wait_s.to_numpy()
            ax.boxplot(values, positions=[x], widths=0.34, showfliers=False, patch_artist=True,
                       boxprops={"facecolor": COLORS[variant] + "33", "edgecolor": COLORS[variant]},
                       medianprops={"color": INK, "linewidth": 1.6},
                       whiskerprops={"color": COLORS[variant]}, capprops={"color": COLORS[variant]})
            # Fixed sideways offsets: the points do not hide each other and the figure is repeatable.
            offsets = 0.31 + 0.035 * (np.arange(len(values)) % 4)
            ax.scatter(x + offsets, np.sort(values), s=12, color=COLORS[variant], marker=MARKERS[variant],
                       edgecolor="white", linewidth=0.4, zorder=3)
            ax.text(x - 0.21, np.median(values), at.num(np.median(values)), ha="right", va="center")
        ax.set_title(f"Wyzwalacz: {TRIGGERS[trigger]}")
        ax.set_xticks([0, 1], [NAMES[v] for v in "AB"], color=INK)
        ax.set_xlim(-0.55, 1.55)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylim(0, 320)
    axes[0].set_ylabel(T_WAIT)
    save(fig, out, "fig-boxplot")


def run_order(runs, out):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 3.1), sharey=True, layout="constrained")
    for ax, trigger in zip(axes, TRIGGERS):
        for variant in "AB":
            rows = runs[(runs.trigger == trigger) & (runs.variant == variant)].sort_values("seq")
            ax.plot(rows.seq, rows.t_wait_s, color=COLORS[variant], marker=MARKERS[variant], markersize=4.5,
                    markeredgecolor="white", markeredgewidth=0.5, linewidth=1.4, label=NAMES[variant])
        ax.set_title(f"Wyzwalacz: {TRIGGERS[trigger]}")
        ax.set_xticks([1, 5, 10, 15, 20])
        ax.set_xlabel("numer pomiaru w serii")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylim(0, 320)
    axes[0].set_ylabel(T_WAIT)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper left", ncols=2)
    save(fig, out, "fig-run-order")


def jobs_b_pr(results, out):
    jobs = results["jobs"].query("trigger == 'pr' and variant == 'B'").set_index("job_name")
    phases = results["phases"].query("trigger == 'pr' and variant == 'B'").set_index("job_name")
    jobs = jobs.sort_values(["start_s", "duration_s"])
    fig, ax = plt.subplots(figsize=(WIDTH, 3.7), layout="constrained")
    for y, (name, job) in enumerate(jobs.iterrows()):
        left = job.start_s
        for phase in at.PHASES:
            width = phases.loc[name, phase]
            ax.barh(y, width, left=left, height=0.58, color=PHASE_COLORS[phase], edgecolor="white", linewidth=0.8,
                    label=at.PHASES[phase] if y == 0 else None)
            left += width
        ax.text(left + 2, y, f"{at.num(job.duration_s)} s", va="center")
    ax.set_yticks(range(len(jobs)), jobs.index, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 245)
    ax.set_xlabel("sekundy od startu pierwszego joba (mediany z 20 przebiegów)")
    ax.grid(axis="y", visible=False)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper left", ncols=2)
    save(fig, out, "fig-jobs-b-pr")


def main(argv):
    out = Path(argv[0]) if argv else at.EXPERIMENT / "analysis" / "timings"
    runs, jobs, steps = at.load()
    boxplot(runs, out)
    run_order(runs, out)
    jobs_b_pr(at.analyze(runs, jobs, steps), out)
    print(f"{out.as_posix()}: 3 figures, PDF and SVG")


if __name__ == "__main__":
    main(sys.argv[1:])
