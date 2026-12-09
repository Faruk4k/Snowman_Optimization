#!/usr/bin/env python3
"""Parse Task 5 strong/weak scaling .out files into results tables.

Reads every run's metrics block out of the task5_*_scaling (baseline:
tile=16, max_ray_distance=8) and task5_*_scaling_deep_dive (every other
tile x max_ray_distance combination) output folders, merges them into one
full (tile, max_ray_distance) x process-count dataset per scaling mode, and
writes:
  - a CSV with the raw + derived data (one row per run)
  - a LaTeX longtable fragment with every (tile, max_ray_distance) group,
    for the appendix
  - a LaTeX tabular fragment with just the baseline group (tile=16,
    max_ray_distance=8), for the Task 5 chapter itself

Usage:
    python3 parse_task5_scaling.py

Paths are resolved relative to this script's location, so it works from
any cwd.
"""

import re
import glob
import os
import csv

FIELDS = [
    ("image_size", r"Image Size:\s*(\d+)", int),
    ("tile", r"Tile Size:\s*(\d+)", int),
    ("max_dist", r"Max Ray Distance:\s*([\d.]+)", float),
    ("n_procs", r"MPI Processes:\s*(\d+)", int),
    ("flake_checks", r"Flake Checks:\s*(\d+)", int),
    ("hits", r"Hits:\s*(\d+)", int),
    ("avg_time_s", r"Avg Local Computation Time \(across all ranks\):\s*([\d.]+)", float),
    ("max_time_s", r"Max Local Computation Time \(across all ranks\):\s*([\d.]+)", float),
]

BASELINE_TILE = 16
BASELINE_DIST = 8.0

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNOWMAN_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))  # .../Snowman-clean
PARTS_DIR = os.path.join(SNOWMAN_ROOT, "report_ex04", "parts")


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


def load_group(default_dir, deep_dive_dir, weak):
    """Merge a scaling mode's baseline folder (single tile/dist combo) and
    its deep-dive folder (every other combo) into one dataset, then attach
    speedup & efficiency relative to each group's own smallest process count
    (n=2 -- the smallest possible with this master-worker setup, so it
    stands in for the usual n=1 reference).

    Strong scaling: Speedup(n) = T(base)/T(n). Efficiency(n) is normalized by
    the *worker*-count ratio (n-1)/(n_base-1), not the raw process-count
    ratio n/n_base -- rank 0 is a pure dispatcher that never renders (see
    main.cpp), so only n-1 of the n processes do any compute. Normalizing by
    n instead would manufacture spurious superlinear efficiency purely from
    the fact that going from n_base=2 to n=4 is really a 1-worker-to-3-worker
    jump, not a 2x one.

    Weak scaling: problem size already grows with n, so the standard metric
    is just Efficiency(n) = T(base)/T(n) (ideal: flat at 1) -- there is no
    separate 'speedup' concept to report here, unlike strong scaling."""
    files = sorted(glob.glob(os.path.join(default_dir, "*.out"))) + \
        sorted(glob.glob(os.path.join(deep_dive_dir, "*.out")))
    rows = [parse_file(f) for f in files]

    groups = {}
    for r in rows:
        groups.setdefault((r["tile"], r["max_dist"]), []).append(r)

    for key, group_rows in groups.items():
        group_rows.sort(key=lambda r: r["n_procs"])
        base = group_rows[0]
        for r in group_rows:
            if weak:
                r["efficiency_avg"] = base["avg_time_s"] / r["avg_time_s"]
                r["efficiency_max"] = base["max_time_s"] / r["max_time_s"]
            else:
                r["speedup_avg"] = base["avg_time_s"] / r["avg_time_s"]
                r["speedup_max"] = base["max_time_s"] / r["max_time_s"]
                worker_ratio = (r["n_procs"] - 1) / (base["n_procs"] - 1)
                r["efficiency_avg"] = r["speedup_avg"] / worker_ratio
                r["efficiency_max"] = r["speedup_max"] / worker_ratio

    rows.sort(key=lambda r: (r["max_dist"], r["tile"], r["n_procs"]))
    return rows


def write_csv(rows, path, weak):
    extra = ["efficiency_avg", "efficiency_max"] if weak else \
        ["speedup_avg", "speedup_max", "efficiency_avg", "efficiency_max"]
    fieldnames = [name for name, _, _ in FIELDS] + extra
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r[k] for k in fieldnames})


def tex_int(n):
    return f"{n:,}".replace(",", "{,}")


def write_baseline_table(rows, path, weak):
    base_rows = [r for r in rows if r["tile"] == BASELINE_TILE and r["max_dist"] == BASELINE_DIST]
    lines = []
    size_col = "Image Size & " if weak else ""
    size_fmt = (lambda r: f"{r['image_size']}$^2$ & ") if weak else (lambda r: "")
    speedup_col = "" if weak else "Speedup (avg) & Speedup (max) & "
    speedup_fmt = (lambda r: "") if weak else (lambda r: f"{r['speedup_avg']:.2f} & {r['speedup_max']:.2f} & ")
    n_cols = 6 if weak else 7
    lines.append(r"\begin{tabular}{" + "r " * n_cols + "r}")
    lines.append(r"\toprule")
    lines.append(
        f"Procs & {size_col}Avg. (s) & Max (s) & {speedup_col}"
        r"Efficiency (avg) & Efficiency (max) \\"
    )
    lines.append(r"\midrule")
    for r in base_rows:
        lines.append(
            f"{r['n_procs']} & {size_fmt(r)}{r['avg_time_s']:.4f} & {r['max_time_s']:.4f} & "
            f"{speedup_fmt(r)}{r['efficiency_avg']:.2f} & {r['efficiency_max']:.2f} \\\\"
        )
    lines.append(r"\bottomrule")
    lines.append(r"\end{tabular}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def write_full_longtable(rows, path, weak, caption, label):
    size_col = "Image Size & " if weak else ""
    size_fmt = (lambda r: f"{r['image_size']}$^2$ & ") if weak else (lambda r: "")
    speedup_col = "" if weak else "Speedup (avg) & Speedup (max) & "
    speedup_fmt = (lambda r: "") if weak else (lambda r: f"{r['speedup_avg']:.2f} & {r['speedup_max']:.2f} & ")
    n_cols = 8 if weak else 9
    lines = []
    lines.append(r"\begin{longtable}{r r r " + "r " * (n_cols - 4) + "r}")
    lines.append(rf"\caption{{{caption}}} \label{{{label}}} \\")
    lines.append(r"\toprule")
    header = (
        f"Tile & Max Dist. & Procs & {size_col}Avg. (s) & Max (s) & "
        f"{speedup_col}Efficiency (avg) & Efficiency (max) \\\\"
    )
    lines.append(header)
    lines.append(r"\midrule")
    lines.append(r"\endfirsthead")
    lines.append(rf"\multicolumn{{{n_cols}}}{{l}}{{\small\itshape (continued)}} \\")
    lines.append(r"\toprule")
    lines.append(header)
    lines.append(r"\midrule")
    lines.append(r"\endhead")
    lines.append(r"\bottomrule")
    lines.append(r"\endfoot")

    prev_key = None
    for r in rows:
        key = (r["tile"], r["max_dist"])
        if prev_key is not None and key != prev_key:
            lines.append(r"\midrule")
        prev_key = key
        lines.append(
            f"{r['tile']} & {r['max_dist']:g} & {r['n_procs']} & {size_fmt(r)}"
            f"{r['avg_time_s']:.4f} & {r['max_time_s']:.4f} & "
            f"{speedup_fmt(r)}{r['efficiency_avg']:.2f} & {r['efficiency_max']:.2f} \\\\"
        )

    lines.append(r"\end{longtable}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    jobs_dir = SCRIPT_DIR

    strong_rows = load_group(
        os.path.join(jobs_dir, "task5_strong_scaling"),
        os.path.join(jobs_dir, "task5_strong_scaling_deep_dive"),
        weak=False,
    )
    weak_rows = load_group(
        os.path.join(jobs_dir, "task5_weak_scaling"),
        os.path.join(jobs_dir, "task5_weak_scaling_deep_dive"),
        weak=True,
    )

    write_csv(strong_rows, os.path.join(jobs_dir, "task5_strong_results.csv"), weak=False)
    write_csv(weak_rows, os.path.join(jobs_dir, "task5_weak_results.csv"), weak=True)

    write_baseline_table(
        strong_rows, os.path.join(PARTS_DIR, "task5_strong_default_table.tex"), weak=False
    )
    write_baseline_table(
        weak_rows, os.path.join(PARTS_DIR, "task5_weak_default_table.tex"), weak=True
    )

    write_full_longtable(
        strong_rows, os.path.join(PARTS_DIR, "task5_strong_full_table.tex"), weak=False,
        caption="Task 5 strong scaling: every tile size $\\times$ max\\_ray\\_distance combination across all tested process counts.",
        label="tab:task5-strong-full",
    )
    write_full_longtable(
        weak_rows, os.path.join(PARTS_DIR, "task5_weak_full_table.tex"), weak=True,
        caption="Task 5 weak scaling: every tile size $\\times$ max\\_ray\\_distance combination across all tested process counts.",
        label="tab:task5-weak-full",
    )

    print(f"Strong scaling: {len(strong_rows)} rows across "
          f"{len(set((r['tile'], r['max_dist']) for r in strong_rows))} groups")
    print(f"Weak scaling:   {len(weak_rows)} rows across "
          f"{len(set((r['tile'], r['max_dist']) for r in weak_rows))} groups")
    print("\nWrote:")
    for p in [
        "task5_strong_results.csv", "task5_weak_results.csv",
    ]:
        print(f"  {os.path.join(jobs_dir, p)}")
    for p in [
        "task5_strong_default_table.tex", "task5_weak_default_table.tex",
        "task5_strong_full_table.tex", "task5_weak_full_table.tex",
    ]:
        print(f"  {os.path.join(PARTS_DIR, p)}")


if __name__ == "__main__":
    main()
