#!/usr/bin/env python3
"""Parse Task 2/3 sweep .out files into a results table.

Reads every run's metrics block out of the sweep's .out files and writes:
  - a CSV with the raw parsed data (one row per run)
  - a LaTeX table fragment (tabular, ready to \\input into the report)

Usage:
    python3 parse_task3_sweep.py [sweep_dir]

Defaults to ./task3_sweep if no directory is given. Output paths are
resolved relative to this script's location, so it works from any cwd.
"""

import re
import sys
import glob
import os
import csv

FIELDS = [
    ("mode", r"Mode:\s*([A-Za-z]+)", str),
    ("tile", r"Tile Size:\s*(\d+)", int),
    ("max_dist", r"Max Ray Distance:\s*([\d.]+)", float),
    ("flake_checks", r"Flake Checks:\s*(\d+)", int),
    ("hits", r"Hits:\s*(\d+)", int),
    ("avg_time_s", r"Avg Local Computation Time \(across all ranks\):\s*([\d.]+)", float),
    ("max_time_s", r"Max Local Computation Time \(across all ranks\):\s*([\d.]+)", float),
]

IMAGE_SIZE = 1024
SNOWFLAKE_COUNT = 75000

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNOWMAN_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))  # .../Snowman-clean
CSV_PATH = os.path.join(SCRIPT_DIR, "task3_sweep_results.csv")
TEX_PATH = os.path.join(SNOWMAN_ROOT, "report_ex04", "parts", "task3_table.tex")
NAIVE_APPENDIX_TEX_PATH = os.path.join(SNOWMAN_ROOT, "report_ex04", "parts", "task3_naive_appendix_table.tex")

# The baseline switched from tile=16 (exercise sheet) after the original sweep
# used tile=32 for naive (naive_dist{D}.out, no tile suffix). The matching
# tile=16 naive re-run (naive_dist{D}_tile16.out) is now the primary naive
# reference in Table 3.1; the original tile=32 run moves to an appendix table
# as empirical support that naive's cost is tile-invariant.
NAIVE_PRIMARY_SUFFIX = "_tile16"


def parse_file(path):
    with open(path) as f:
        text = f.read()
    row = {}
    for name, pattern, cast in FIELDS:
        match = re.search(pattern, text)
        if not match:
            raise ValueError(f"Could not find '{name}' in {path}")
        row[name] = cast(match.group(1))
    return row


def box_checks(mode, tile):
    """Snowflake-vs-bounding-box membership tests to build the per-tile
    candidate list. Not a 'distance check' (no distance computed, just a
    coordinate-range comparison), so it is NOT included in Flake Checks --
    kept as its own column. Zero for naive, which never builds a box."""
    if mode == "naive":
        return 0
    num_tiles = (IMAGE_SIZE // tile) ** 2
    return num_tiles * SNOWFLAKE_COUNT


def _naive_files(sweep_dir):
    """Split naive .out files into the primary (tile=16, baseline) set and the
    original tile=32 set, which moves to the appendix. A plain glob on
    'naive_dist*.out' would match both (the suffix is itself a '*' match), so
    filenames are checked explicitly instead."""
    all_naive = glob.glob(os.path.join(sweep_dir, "naive_dist*.out"))
    primary = sorted(f for f in all_naive if f.endswith(NAIVE_PRIMARY_SUFFIX + ".out"))
    legacy = sorted(f for f in all_naive if not f.endswith(NAIVE_PRIMARY_SUFFIX + ".out"))
    return primary, legacy


def load_rows(sweep_dir):
    naive_primary, _ = _naive_files(sweep_dir)
    files = sorted(glob.glob(os.path.join(sweep_dir, "aabb_dist*_tile*.out"))) + naive_primary
    rows = [parse_file(f) for f in files]
    for r in rows:
        r["box_checks"] = box_checks(r["mode"], r["tile"])
    # naive block first, then AABB grouped by distance then tile -- matches report layout
    rows.sort(key=lambda r: (r["mode"] != "naive", r["max_dist"], r["tile"]))
    return rows


def load_naive_comparison_rows(sweep_dir):
    """Tile=16 (primary) vs tile=32 (legacy) naive rows, paired by distance --
    appendix evidence that naive's cost doesn't depend on tile size."""
    naive_primary, naive_legacy = _naive_files(sweep_dir)
    rows = [parse_file(f) for f in naive_primary + naive_legacy]
    for r in rows:
        r["box_checks"] = 0
    rows.sort(key=lambda r: (r["max_dist"], r["tile"]))
    return rows


def write_csv(rows, path):
    fieldnames = [name for name, _, _ in FIELDS] + ["box_checks"]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def tex_int(n):
    return f"{n:,}".replace(",", "{,}")


def write_tex_table(rows, path):
    lines = []
    lines.append(r"\footnotesize")
    lines.append(r"\begin{tabular}{l r r r r r r r}")
    lines.append(r"\toprule")
    lines.append(r"Mode & Tile & Max Dist. & Flake Checks & Box Checks & Hits & Avg. (s) & Max (s) \\")
    lines.append(r"\midrule")

    prev_key = None
    for r in rows:
        # naive rows share one group (no separator needed between them);
        # AABB rows get a new group per distance, so tile sizes stay together.
        key = ("naive",) if r["mode"] == "naive" else (r["mode"], r["max_dist"])
        if prev_key is not None and key != prev_key:
            lines.append(r"\midrule")
        prev_key = key
        box_str = "--" if r["mode"] == "naive" else tex_int(r["box_checks"])
        lines.append(
            f"{r['mode']} & {r['tile']} & {r['max_dist']:g} & "
            f"{tex_int(r['flake_checks'])} & {box_str} & {tex_int(r['hits'])} & "
            f"{r['avg_time_s']:.4f} & {r['max_time_s']:.4f} \\\\"
        )

    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}")

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def write_naive_appendix_table(rows, path):
    lines = []
    lines.append(r"\begin{tabular}{r r r r r r}")
    lines.append(r"\toprule")
    lines.append(r"Tile & Max Dist. & Flake Checks & Hits & Avg. (s) & Max (s) \\")
    lines.append(r"\midrule")

    prev_dist = None
    for r in rows:
        if prev_dist is not None and r["max_dist"] != prev_dist:
            lines.append(r"\midrule")
        prev_dist = r["max_dist"]
        lines.append(
            f"{r['tile']} & {r['max_dist']:g} & "
            f"{tex_int(r['flake_checks'])} & {tex_int(r['hits'])} & "
            f"{r['avg_time_s']:.4f} & {r['max_time_s']:.4f} \\\\"
        )

    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}")

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    sweep_dir = sys.argv[1] if len(sys.argv) > 1 else "task3_sweep"
    rows = load_rows(sweep_dir)

    write_csv(rows, CSV_PATH)
    write_tex_table(rows, TEX_PATH)

    header = f"{'mode':<8}{'tile':>6}{'max_dist':>10}{'flake_checks':>16}{'box_checks':>14}{'hits':>10}{'avg_time_s':>12}{'max_time_s':>12}"
    print(header)
    for r in rows:
        print(f"{r['mode']:<8}{r['tile']:>6}{r['max_dist']:>10g}{r['flake_checks']:>16}{r['box_checks']:>14}{r['hits']:>10}{r['avg_time_s']:>12.4f}{r['max_time_s']:>12.4f}")

    print(f"\nWrote {CSV_PATH}")
    print(f"Wrote {TEX_PATH}")

    naive_cmp_rows = load_naive_comparison_rows(sweep_dir)
    if naive_cmp_rows:
        write_naive_appendix_table(naive_cmp_rows, NAIVE_APPENDIX_TEX_PATH)
        print(f"Wrote {NAIVE_APPENDIX_TEX_PATH}")


if __name__ == "__main__":
    main()
