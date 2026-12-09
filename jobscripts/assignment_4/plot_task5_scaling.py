#!/usr/bin/env python3
"""Plot Task 5 strong/weak scaling at max_ray_distance = 8, one line per tile
size, as a single multi-panel figure per scaling mode (time / speedup /
efficiency for strong; time / efficiency for weak).

Reads jobscripts/assignment_4/task5_{strong,weak}_results.csv (written by
parse_task5_scaling.py) and writes:
    report_ex04/parts/images/task5_strong_scaling_chart.pdf
    report_ex04/parts/images/task5_weak_scaling_chart.pdf
(+ a .png preview of each).
"""

import csv
import os

import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNOWMAN_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
IMAGES_DIR = os.path.join(SNOWMAN_ROOT, "report_ex04", "parts", "images")

BASELINE_DIST = 8.0
TILE_SIZES = [8, 16, 32, 64]
N_TICKS = [2, 4, 8, 16, 32, 64, 96]

# Categorical palette, fixed order -- one hue per tile size, never reassigned.
TILE_COLOR = {
    8: "#257de0",   # blue
    16: "#f47230",  # orange
    32: "#00b894",  # aqua
    64: "#f2a600",  # yellow
}
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
INK = "#191919"
SECONDARY = "#666666"


def load_rows(csv_path):
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        return [
            {
                "tile": int(r["tile"]),
                "max_dist": float(r["max_dist"]),
                "n_procs": int(r["n_procs"]),
                "avg_time_s": float(r["avg_time_s"]),
                "max_time_s": float(r["max_time_s"]),
                "speedup_avg": float(r["speedup_avg"]) if r.get("speedup_avg") else None,
                "speedup_max": float(r["speedup_max"]) if r.get("speedup_max") else None,
                "efficiency_avg": float(r["efficiency_avg"]),
                "efficiency_max": float(r["efficiency_max"]),
            }
            for r in reader
        ]


def style_axis(ax, ylabel):
    ax.set_xscale("log", base=2)
    ax.set_xticks(N_TICKS)
    ax.set_xticklabels([str(n) for n in N_TICKS])
    ax.minorticks_off()
    ax.set_xlabel("MPI processes ($n$)", color=SECONDARY, fontsize=9)
    ax.set_ylabel(ylabel, color=SECONDARY, fontsize=9)
    ax.grid(True, which="major", axis="y", color=GRID, linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(AXIS)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=SECONDARY, labelsize=8)


def plot_tile_lines(ax, rows_by_tile, value_key):
    for tile in TILE_SIZES:
        tile_rows = sorted(rows_by_tile[tile], key=lambda r: r["n_procs"])
        xs = [r["n_procs"] for r in tile_rows]
        ys = [r[value_key] for r in tile_rows]
        ax.plot(xs, ys, color=TILE_COLOR[tile], linewidth=2, marker="o",
                markersize=5, label=f"tile {tile}")


def make_figure(rows, panels, out_path, title):
    rows_by_tile = {tile: [r for r in rows if r["tile"] == tile and r["max_dist"] == BASELINE_DIST]
                    for tile in TILE_SIZES}

    fig, axes = plt.subplots(1, len(panels), figsize=(4.3 * len(panels), 3.4))
    fig.patch.set_facecolor("white")
    if len(panels) == 1:
        axes = [axes]

    for ax, (value_key, ylabel, panel_title) in zip(axes, panels):
        plot_tile_lines(ax, rows_by_tile, value_key)
        style_axis(ax, ylabel)
        ax.set_title(panel_title, color=INK, fontsize=10)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(TILE_SIZES), frameon=False,
               bbox_to_anchor=(0.5, 1.1), fontsize=9)
    fig.suptitle(title, y=1.2, fontsize=11, color=INK)

    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    fig.savefig(out_path.replace(".pdf", ".png"), dpi=150, bbox_inches="tight")
    print(f"Wrote {out_path}")
    plt.close(fig)


def main():
    strong_rows = load_rows(os.path.join(SCRIPT_DIR, "task5_strong_results.csv"))
    weak_rows = load_rows(os.path.join(SCRIPT_DIR, "task5_weak_results.csv"))

    make_figure(
        strong_rows,
        panels=[
            ("max_time_s", "max time (s)", "Time"),
            ("speedup_max", "speedup", "Speedup"),
            ("efficiency_max", "efficiency", "Efficiency"),
        ],
        out_path=os.path.join(IMAGES_DIR, "task5_strong_scaling_chart.pdf"),
        title="Strong scaling, max_ray_distance = 8",
    )

    make_figure(
        weak_rows,
        panels=[
            ("max_time_s", "max time (s)", "Time"),
            ("efficiency_max", "efficiency", "Efficiency"),
        ],
        out_path=os.path.join(IMAGES_DIR, "task5_weak_scaling_chart.pdf"),
        title="Weak scaling, max_ray_distance = 8",
    )


if __name__ == "__main__":
    main()
