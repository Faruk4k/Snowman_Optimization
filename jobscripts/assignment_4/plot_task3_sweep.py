#!/usr/bin/env python3
"""Plot Table 3.1 (the Task 3 parameter sweep) as small multiples, one panel
per tile size, naive vs. AABB flake checks vs. AABB flake+box total.

Reads jobscripts/assignment_4/task3_sweep_results.csv (written by
parse_task3_sweep.py) and writes report_ex04/parts/images/task3_sweep_chart.pdf
(+ a .png preview).
"""

import csv
import os

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNOWMAN_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
CSV_PATH = os.path.join(SCRIPT_DIR, "task3_sweep_results.csv")
OUT_PATH = os.path.join(SNOWMAN_ROOT, "report_ex04", "parts", "images", "task3_sweep_chart.pdf")

TILE_SIZES = [8, 16, 32, 64]
DISTANCES = [2, 4, 8, 16]

BLUE = "#257de0"    # naive
ORANGE = "#f47230"  # AABB flake checks
AQUA = "#00b894"    # AABB flake + box checks (total)
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
INK = "#191919"
SECONDARY = "#666666"


def load_rows():
    with open(CSV_PATH, newline="") as f:
        reader = csv.DictReader(f)
        rows = [
            {
                "mode": r["mode"],
                "tile": int(r["tile"]),
                "max_dist": float(r["max_dist"]),
                "flake_checks": int(r["flake_checks"]),
                "box_checks": int(r["box_checks"]),
            }
            for r in reader
        ]
    return rows


def main():
    rows = load_rows()
    naive_by_dist = {r["max_dist"]: r["flake_checks"] for r in rows if r["mode"] == "naive"}
    aabb = [r for r in rows if r["mode"] == "AABB"]

    fig, axes = plt.subplots(1, 4, figsize=(11, 3.1), sharey=True)
    fig.patch.set_facecolor("white")

    for ax, tile in zip(axes, TILE_SIZES):
        tile_rows = sorted((r for r in aabb if r["tile"] == tile), key=lambda r: r["max_dist"])
        dists = [r["max_dist"] for r in tile_rows]
        flake = [r["flake_checks"] for r in tile_rows]
        total = [r["flake_checks"] + r["box_checks"] for r in tile_rows]
        naive = [naive_by_dist[d] for d in dists]

        ax.plot(dists, naive, color=BLUE, linewidth=2, marker="o", markersize=5,
                label="naive")
        ax.plot(dists, total, color=AQUA, linewidth=2, marker="o", markersize=5,
                label="AABB flake + box checks")
        ax.plot(dists, flake, color=ORANGE, linewidth=2, marker="o", markersize=5,
                label="AABB flake checks")

        ax.set_yscale("log")
        ax.set_xscale("log", base=2)
        ax.set_xticks(DISTANCES)
        ax.set_xticklabels([str(d) for d in DISTANCES])
        ax.set_xlabel("max_ray_distance", color=SECONDARY, fontsize=9)
        ax.set_title(f"tile size = {tile}", color=INK, fontsize=10)
        ax.grid(True, which="major", axis="y", color=GRID, linewidth=0.8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(AXIS)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=SECONDARY, labelsize=8)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda v, _: f"{v / 1e9:g}B" if v >= 1e9 else f"{v / 1e6:g}M"))

    axes[0].set_ylabel("checks (log scale)", color=SECONDARY, fontsize=9)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.08), fontsize=9)

    fig.tight_layout()
    fig.savefig(OUT_PATH, bbox_inches="tight")
    fig.savefig(OUT_PATH.replace(".pdf", ".png"), dpi=150, bbox_inches="tight")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
