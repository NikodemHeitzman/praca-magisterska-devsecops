"""Tests for experiment/scripts/build_timings.py (no network).

Run: python -m unittest discover -s experiment/scripts/tests
"""

import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_timings as bt  # noqa: E402

EXPERIMENT = Path(__file__).resolve().parents[2]
SERIES = [EXPERIMENT / "data" / s for s in ("time-pr-v1", "time-main-a-v1", "time-main-b-v1")]


def row(variant, trigger, seq, **changes):
    r = {
        "series": "s", "run_id": f"{variant}{trigger}{seq}", "variant": variant,
        "trigger": trigger, "seq": str(seq), "role": "measure" if seq else "warmup",
        "run_attempt": "1", "conclusion": "success",
        "first_job_created_at": "2026-12-18T16:36:23Z",
        "first_job_started_at": "2026-12-18T16:36:26Z",
        "last_job_completed_at": "2026-12-18T16:37:32Z", "t_wait_s": "69", "t_exec_s": "66",
    }
    return r | changes


def series():
    return [row(v, t, n) for v, t in bt.PAIRS for n in range(21)]


class Check(unittest.TestCase):
    def assert_rejected(self, rows, message):
        with self.assertRaisesRegex(bt.DataError, message):
            bt.check(rows)

    def test_complete_series_passes(self):
        bt.check(series())

    def test_missing_measurement(self):
        self.assert_rejected(series()[:-1], "variant B, trigger main")

    def test_failed_run(self):
        self.assert_rejected([row("A", "pr", 0, conclusion="failure")], "failure")

    def test_rerun(self):
        self.assert_rejected([row("A", "pr", 0, run_attempt="2")], "attempt 2")

    def test_time_not_matching_timestamps(self):
        self.assert_rejected([row("A", "pr", 0, t_exec_s="69")], "t_exec_s")

    def test_duplicated_run(self):
        rows = series()
        rows[1]["run_id"] = rows[2]["run_id"]
        self.assert_rejected(rows, "more than once")

    def test_unknown_variant(self):
        self.assert_rejected(series() + [row("C", "pr", 0)], "outside")


class Load(unittest.TestCase):
    def test_runs_differ_from_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            keys = ",".join(bt.KEYS)
            Path(d, "runs.csv").write_text(f"{keys}\n1,A,pr,0,warmup\n", encoding="utf-8")
            Path(d, "manifest.csv").write_text(f"{keys}\n2,A,pr,0,warmup\n", encoding="utf-8")
            with self.assertRaisesRegex(bt.DataError, "different runs"):
                bt.load([d])


class Repository(unittest.TestCase):
    def test_committed_table_is_current(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "timings.csv")
            with contextlib.redirect_stdout(io.StringIO()):
                bt.main([str(out), *map(str, SERIES)])
            committed = EXPERIMENT / "results" / "timings.csv"
            self.assertEqual(out.read_text(encoding="utf-8"), committed.read_text(encoding="utf-8"))
            with open(out, encoding="utf-8", newline="") as f:
                self.assertEqual(sum(r["role"] == "measure" for r in csv.DictReader(f)), 80)


if __name__ == "__main__":
    unittest.main()
