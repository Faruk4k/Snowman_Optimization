#!/usr/bin/env python3
"""Plot how much of the snowflake field max_ray_distance covers.

Panel A: the snowflake z-distribution (Normal(0, 6)) with the region
actually covered by the default max_ray_distance=8 shaded in.
Panel B: cumulative % of the field covered as max_ray_distance grows
in steps of 2, showing the diminishing marginal return past 8.

Output: report_ex04/parts/images/max_ray_distance_coverage.pdf
"""

import math
import os
import numpy as np
import matplotlib.pyplot as plt

MEAN, STD = 0.0, 6.0
CAMERA_Z = 5.0
DEFAULT_DIST = 8.0
STEP = 2
MAX_DIST = 16

# Sequential blue ramp (light -> dark), from the project's validated palette.
BLUE_LIGHT = "#9dc8f7"   # step 200
BLUE_MID   = "#519ced"   # step 350
BLUE_DARK  = "#1b64be"   # step 550
GRAY_FILL  = "#e7e7e7"   # recessive gray for the uncovered part of the curve
INK        = "#191919"
SECONDARY  = "#666666"


def pdf(z):
    return (1.0 / (STD * math.sqrt(2 * math.pi))) * np.exp(-0.5 * ((z - MEAN) / STD) ** 2)


def cdf(z):
    return 0.5 * (1 + math.erf((z - MEAN) / (STD * math.sqrt(2))))


def coverage_fraction(dist):
    lower = CAMERA_Z - dist
    return cdf(CAMERA_Z) - cdf(lower)


def main():
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                            "report_ex04", "parts", "images")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "max_ray_distance_coverage.pdf")

    z = np.linspace(-20, 10, 1000)
    y = pdf(z)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.4))

    # --- Panel A: bell curve, default coverage shaded ---
    ax1.plot(z, y, color=INK, linewidth=1.5)
    ax1.fill_between(z, y, color=GRAY_FILL, linewidth=0)

    lower_default = CAMERA_Z - DEFAULT_DIST
    mask = (z >= lower_default) & (z <= CAMERA_Z)
    ax1.fill_between(z[mask], y[mask], color=BLUE_DARK, linewidth=0)

    ax1.set_ylim(0, pdf(0) * 1.3)
    ax1.axvline(CAMERA_Z, color=SECONDARY, linestyle="--", linewidth=1)
    ax1.text(CAMERA_Z, pdf(0) * 1.22, "camera (z=5)",
              ha="center", va="top", fontsize=8, color=SECONDARY)

    cov_default = coverage_fraction(DEFAULT_DIST) * 100
    ax1.annotate(f"max_ray_distance = 8\ncovers {cov_default:.0f}% of the field",
                 xy=(lower_default + (CAMERA_Z - lower_default) / 2, pdf(0) * 0.35),
                 ha="center", fontsize=8.5, color=INK)

    ax1.set_xlabel("snowflake z position", fontsize=9, color=SECONDARY)
    ax1.set_ylabel("density", fontsize=9, color=SECONDARY)
    ax1.set_title("Snowflake field (N(0, 6)) vs. default coverage", fontsize=9.5)
    ax1.spines[["top", "right"]].set_visible(False)
    ax1.tick_params(labelsize=8, colors=SECONDARY)

    # --- Panel B: cumulative coverage vs max_ray_distance ---
    distances = list(range(STEP, MAX_DIST + 1, STEP))
    coverages = [coverage_fraction(d) * 100 for d in distances]

    colors = [BLUE_DARK if d == DEFAULT_DIST else BLUE_MID for d in distances]
    ax2.plot(distances, coverages, color=BLUE_MID, linewidth=2, zorder=1)
    ax2.scatter(distances, coverages, color=colors, s=[70 if d == DEFAULT_DIST else 36 for d in distances],
                zorder=2)

    for d, c in zip(distances, coverages):
        if d == DEFAULT_DIST:
            ax2.annotate(f"{c:.0f}%\n(default)", (d, c), textcoords="offset points",
                         xytext=(0, 10), ha="center", fontsize=8, color=INK, fontweight="bold")
        elif d in (2, 16):
            ax2.annotate(f"{c:.0f}%", (d, c), textcoords="offset points",
                         xytext=(0, 8), ha="center", fontsize=7.5, color=SECONDARY)

    ax2.set_xlabel("max_ray_distance", fontsize=9, color=SECONDARY)
    ax2.set_ylabel("cumulative field covered (%)", fontsize=9, color=SECONDARY)
    ax2.set_title("Diminishing returns past the default", fontsize=9.5)
    ax2.set_xticks(distances)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.tick_params(labelsize=8, colors=SECONDARY)
    ax2.set_ylim(0, 100)

    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    fig.savefig(out_path.replace(".pdf", ".png"), bbox_inches="tight", dpi=200)
    print(f"Wrote {out_path}")

    print("\nCoverage by max_ray_distance:")
    for d, c in zip(distances, coverages):
        marker = "  <- default" if d == DEFAULT_DIST else ""
        print(f"  {d:>2} units: {c:5.1f}%{marker}")


if __name__ == "__main__":
    main()
