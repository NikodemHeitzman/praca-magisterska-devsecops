"""Figures of gate precision and checklist coverage for the thesis (E09-07; metrics M6 and M7).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/plot_quality.py [OUTPUT_DIR]

Writes each figure as PDF and SVG (vector) below OUTPUT_DIR (default: experiment/analysis):
    precision/fig-precision      classes of the findings: blocking (M6) and excepted
    compliance/fig-coverage      ratings of the checklist items per variant and strength (M7)
Numbers come from analyze_precision.py and analyze_compliance.py; style from plot_timings.py.
"""

import sys
from pathlib import Path

import analyze_compliance as ac
import analyze_precision as ap
import matplotlib.pyplot as plt
from plot_timings import INK, WIDTH, save

# Colours of variants A and B are left out: here the colour means a class or a rating.
GOOD, MIDDLE, OTHER, BAD = "#00b894", "#f2a600", "#ee7fac", "#c9c9c9"


def stacked(ax, labels, rows, parts, lines=None):
    """Horizontal 100% bars; the count is written in every part, so the colour is not the only cue.

    `lines`: position of a vertical line in every row; a count that would lie under it moves aside.
    """
    for y, row in enumerate(rows):
        total, left = sum(row), 0.0
        for value, (name, color) in zip(row, parts, strict=True):
            width = 100 * value / total
            ax.barh(y, width, left=left, height=0.6, color=color, edgecolor="white", linewidth=1,
                    label=name if y == 0 else None)
            if value:
                x = left + width / 2
                if lines and abs(x - lines[y]) < 3:
                    x = lines[y] - 5
                ax.text(x, y, str(value), ha="center", va="center")
            left += width
    ax.set_yticks(range(len(labels)), labels, color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20), [f"{x}%" for x in range(0, 101, 20)])
    ax.grid(axis="y", visible=False)


def precision(results, out):
    sets = results["sets"].set_index("set")
    names = {"blocking": "blokujące (M6)", "blocking_no_gt08": "blokujące bez GT-08",
             "excepted_clean": "wyjątki czystej wersji", "excepted": "wszystkie wyjątki"}
    rows = [[int(sets.loc[s, c]) for c in ap.CLASSES] for s in names]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.2), layout="constrained")
    stacked(ax, [f"{name}, n = {sum(row)}" for name, row in zip(names.values(), rows, strict=True)], rows,
            [("trafienie z katalogu", GOOD), ("prawdziwy problem spoza katalogu", OTHER), ("fałszywy alarm", BAD)])
    ax.set_xlabel("odsetek zgłoszeń; w polach liczba zgłoszeń")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper left", ncols=3)
    save(fig, out, "fig-precision")


def coverage(results, out):
    m7 = results["m7"][results["m7"].scope == results["m7"].scope.iloc[0]].set_index(["strength", "variant"])
    pairs = [(s, v) for s in ac.cl.THRESHOLDS for v in "BA"]
    rows = [[int(m7.loc[p, k]) for k in ("yes", "partial", "no")] for p in pairs]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.4), layout="constrained")
    stacked(ax, [f"{s}, wariant {v}, n = {sum(row)}" for (s, v), row in zip(pairs, rows, strict=True)], rows,
            [("spełniona", GOOD), ("częściowo", MIDDLE), ("niespełniona", BAD)],
            lines=[100 * ac.cl.THRESHOLDS[s] for s, _ in pairs])
    for group, (strength, threshold) in enumerate(ac.cl.THRESHOLDS.items()):
        top = 2 * group - 0.4
        ax.plot([100 * threshold] * 2, [top, top + 1.8], color=INK, linewidth=1.6, linestyle=(0, (3, 2)),
                label="próg H3a dla oceny „spełniona”" if group == 0 else None)
    ax.set_xlabel("odsetek stosowalnych pozycji; w polach liczba pozycji")
    handles, labels = ax.get_legend_handles_labels()
    order = sorted(range(len(labels)), key=lambda i: labels[i].startswith("próg"))
    fig.legend([handles[i] for i in order], [labels[i] for i in order], loc="outside upper left", ncols=4)
    save(fig, out, "fig-coverage")


def main(argv):
    out = Path(argv[0]) if argv else ap.EXPERIMENT / "analysis"
    precision(ap.analyze(ap.load()), out / "precision")
    coverage(ac.analyze(*ac.load()), out / "compliance")
    print(f"{out.as_posix()}: 2 figures, PDF and SVG")


if __name__ == "__main__":
    main(sys.argv[1:])
