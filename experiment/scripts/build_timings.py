"""One table of run times for the whole timing series (E09-04; metrics M4 and M5).

Joins runs.csv of the given series directories (written by collect_timings.py) into one CSV: one row
per run, a `series` column followed by the columns of runs.csv, values unchanged. Warm-up runs are
kept and marked `role=warmup`, so the analysis has to filter on `role=measure`.

Usage (repository root):
    python -I experiment/scripts/build_timings.py OUTPUT.csv SERIES_DIR [SERIES_DIR ...]

The script checks the data against experiment/PROTOCOL.md, section 2, and writes nothing if a check
fails: runs.csv lists the same runs as manifest.csv, every run is a successful first attempt and
occurs once, the times follow from the timestamps, and each (variant, trigger) pair has one warm-up
run (seq 0) and 20 measurements (seq 1-20).
"""

import csv
import statistics
import sys
from datetime import datetime
from pathlib import Path

MEASUREMENTS = 20
PAIRS = [(variant, trigger) for trigger in ("pr", "main") for variant in "AB"]
KEYS = ["run_id", "variant", "trigger", "seq", "role"]


class DataError(Exception):
    pass


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def seconds(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def check_run(row):
    run = f"{row['series']}, run {row['run_id']}"
    if row["conclusion"] != "success" or row["run_attempt"] != "1":
        raise DataError(f"{run}: {row['conclusion']}, attempt {row['run_attempt']}")
    end = row["last_job_completed_at"]
    for field, start in [("t_wait_s", "first_job_created_at"), ("t_exec_s", "first_job_started_at")]:
        if float(row[field]) != seconds(row[start], end):
            raise DataError(f"{run}: {field}={row[field]} does not follow from the timestamps")


def load(series_dirs):
    header, rows = None, []
    for directory in map(Path, series_dirs):
        fields, runs = read_csv(directory / "runs.csv")
        _, manifest = read_csv(directory / "manifest.csv")
        if header not in (None, fields):
            raise DataError(f"{directory.name}: runs.csv has other columns than the previous series")
        header = fields
        if [[r[k] for k in KEYS] for r in runs] != [[m[k] for k in KEYS] for m in manifest]:
            raise DataError(f"{directory.name}: runs.csv and manifest.csv list different runs")
        rows += [{"series": directory.name, **r} for r in runs]
    return ["series", *header], rows


def check(rows):
    for row in rows:
        check_run(row)
    ids = [r["run_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise DataError("a run occurs more than once")
    expected = [(0, "warmup")] + [(n, "measure") for n in range(1, MEASUREMENTS + 1)]
    for pair in PAIRS:
        found = sorted((int(r["seq"]), r["role"]) for r in rows
                       if (r["variant"], r["trigger"]) == pair)
        if found != expected:
            raise DataError(f"variant {pair[0]}, trigger {pair[1]}: expected 1 warm-up run and "
                            f"{MEASUREMENTS} measurements, found {len(found)} runs")
    if len(rows) != len(PAIRS) * len(expected):
        raise DataError("there are runs outside the known variants and triggers")


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    try:
        header, rows = load(argv[1:])
        check(rows)
    except DataError as e:
        sys.exit(f"error: {e}")
    out = Path(argv[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{out.as_posix()}: {len(rows)} runs")
    for variant, trigger in PAIRS:
        runs = [r for r in rows if (r["variant"], r["trigger"], r["role"])
                == (variant, trigger, "measure")]
        wait, execution = (statistics.median(float(r[k]) for r in runs)
                           for k in ("t_wait_s", "t_exec_s"))
        print(f"{trigger} {variant}: n = {len(runs)}, median T_wait {wait:g} s, T_exec {execution:g} s")


if __name__ == "__main__":
    main(sys.argv[1:])
