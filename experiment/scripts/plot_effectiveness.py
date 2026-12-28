"""Figures of the effectiveness results for the thesis (E09-07; docs/metodyka.md, 4.2, metric M1).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/plot_effectiveness.py [OUTPUT_DIR]

Writes each figure as PDF and SVG (vector) to OUTPUT_DIR (default: experiment/analysis/effectiveness):
    fig-groups    items detected by variant B in every group of the catalogue (M1_g)
    fig-tools     which tool hit which item, with hits below the threshold of the gate marked apart
Numbers come from analyze_effectiveness.py; style and reproducible output from plot_timings.py.
"""

import sys
from pathlib import Path

import analyze_effectiveness as ae
import matplotlib.pyplot as plt
from analyze_timings import num
from plot_timings import COLORS, GRID, INK, WIDTH, save

MISSED = "#c9c9c9"
# Titles of the catalogue that are too long for the axis.
SHORT = {"GT-02": "Zakodowany klucz JWT", "GT-06": "Log injection przy logowaniu", "GT-07": "Jinja2 ze znanymi podatnościami",
         "GT-08": "Nieaktualny obraz bazowy", "GT-10": "Port 22 otwarty dla 0.0.0.0/0",
         "GT-13": "Brak ochrony przed clickjackingiem", "GT-17": "Wstrzyknięcie skryptu w workflow",
         "GT-18": "IDOR przy odczycie zasobu", "GT-19": "Brak autoryzacji funkcji admina"}


def groups(results, out):
    rows = results["groups"]
    fig, ax = plt.subplots(figsize=(WIDTH, 2.5), layout="constrained")
    style = {"height": 0.55, "edgecolor": "white", "linewidth": 1}
    ax.barh(rows.index, rows.detected_b, color=COLORS["B"], label="wykryte przez wariant B", **style)
    ax.barh(rows.index, rows["items"] - rows.detected_b, left=rows.detected_b, color=MISSED, label="niewykryte", **style)
    for y, row in rows.iterrows():
        ax.text(row["items"] + 0.15, y, f"{row.detected_b}/{row['items']} ({num(100 * row.detected_b / row['items'], 0)}%)",
                va="center")
    ax.set_yticks(rows.index, [ae.GROUPS[g] for g in rows.group], color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 10.6)
    ax.set_xticks(range(0, 10))
    ax.set_xlabel("liczba pozycji katalogu (bez GT-16)")
    ax.grid(axis="y", visible=False)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper left", ncols=2)
    save(fig, out, "fig-groups")


def tools(results, out):
    rows = results["tools"].set_index("item")
    titles = results["items"].set_index("item").title
    fig, ax = plt.subplots(figsize=(WIDTH, 5.0), layout="constrained")
    for status, face, label in [("blocking", COLORS["B"], "trafienie blokujące"),
                                ("below_threshold", "white", "trafienie poniżej progu bramki")]:
        points = [(x, y) for y, item in enumerate(rows.index) for x, t in enumerate(ae.TOOLS)
                  if rows.loc[item, t] == status]
        ax.scatter(*zip(*points, strict=True), s=52, facecolor=face, edgecolor=COLORS["B"], linewidth=1.4, zorder=3,
                   label=label)
    missed = [y for y, item in enumerate(rows.index) if not any(rows.loc[item])]
    for y in missed:
        ax.axhspan(y - 0.5, y + 0.5, color=GRID, alpha=0.6, linewidth=0, zorder=0,
                   label="pozycja niewykryta" if y == missed[0] else None)
    ax.set_yticks(range(len(rows)), [f"{i}  {SHORT.get(i, titles[i])}" for i in rows.index], color=INK)
    ax.set_xticks(range(len(ae.TOOLS)), ae.TOOLS.values(), rotation=45, ha="left", rotation_mode="anchor", color=INK)
    ax.xaxis.tick_top()
    ax.set_xlim(-0.6, len(ae.TOOLS) - 0.4)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.spines["bottom"].set_visible(False)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower left", ncols=3)
    save(fig, out, "fig-tools")


def main(argv):
    out = Path(argv[0]) if argv else ae.EXPERIMENT / "analysis" / "effectiveness"
    results = ae.analyze(*ae.load())
    groups(results, out)
    tools(results, out)
    print(f"{out.as_posix()}: 2 figures, PDF and SVG")


if __name__ == "__main__":
    main(sys.argv[1:])
