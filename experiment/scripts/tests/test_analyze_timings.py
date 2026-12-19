"""Tests for experiment/scripts/analyze_timings.py (no network; need pandas and scipy).

Run: uv run --project experiment --locked python -m unittest discover -s experiment/scripts/tests
The tests are skipped where pandas or scipy is missing.
"""

import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import analyze_timings as at
    import numpy as np
    import pandas as pd
    import yaml
except ImportError as e:
    raise unittest.SkipTest(f"analysis environment not available: {e}") from e

REPOSITORY = Path(__file__).resolve().parents[3]


class Statistics(unittest.TestCase):
    def test_median_interval_of_the_methodology(self):
        lower, upper, coverage = at.median_ci_ranks(20)
        self.assertEqual((lower, upper), (6, 15))
        self.assertAlmostEqual(coverage, 0.959, places=3)

    def test_median_interval_never_covers_less_than_95_percent(self):
        for n in range(6, 60):
            lower, upper, coverage = at.median_ci_ranks(n)
            self.assertGreaterEqual(coverage, 0.95, n)
            self.assertEqual(lower + upper, n + 1)

    def test_too_few_values_for_an_interval(self):
        with self.assertRaises(ValueError):
            at.median_ci_ranks(5)

    def test_p90_type_7(self):
        # position 1 + 0.9 * 19 = 18.1, so 18 + 0.1 * (19 - 18)
        self.assertAlmostEqual(at.describe(range(1, 21))["p90"], 18.1)

    def test_critical_values_of_mann_whitney_tables(self):
        self.assertEqual(at.critical_u(20, 20), 127)
        self.assertEqual(at.critical_u(10, 10), 23)
        self.assertEqual(at.critical_u(5, 8), 6)

    def test_u_distribution_against_enumeration(self):
        m, n = 3, 4
        counts = [0] * (m * n + 1)
        for chosen in itertools.combinations(range(m + n), n):
            rest = [i for i in range(m + n) if i not in chosen]
            counts[sum(b > a for b in chosen for a in rest)] += 1
        np.testing.assert_allclose(at.u_distribution(m, n), np.array(counts) / sum(counts))

    def test_constant_shift(self):
        a = np.arange(20) * 1.5
        shift, low, high = at.hodges_lehmann(a, a + 7)
        self.assertAlmostEqual(shift, 7)
        self.assertLess(low, 7)
        self.assertGreater(high, 7)

    def test_a12(self):
        a = list(range(20))
        self.assertEqual(at.compare(a, a)["a12"], 0.5)
        self.assertEqual(at.compare(a, [x + 100 for x in a])["a12"], 1)
        self.assertEqual(at.compare([x + 100 for x in a], a)["a12"], 0)

    def test_h2a_rule(self):
        self.assertEqual(at.h2a(500, 600), "potwierdzona")
        self.assertEqual(at.h2a(500, 601), "nierozstrzygnięta")
        self.assertEqual(at.h2a(600, 700), "nierozstrzygnięta")
        self.assertEqual(at.h2a(601, 700), "odrzucona")


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs, cls.jobs, cls.steps = at.load()
        cls.results = at.analyze(cls.runs, cls.jobs, cls.steps)

    def test_unknown_step(self):
        with self.assertRaises(at.DataError):
            at.phase_of("Mine bitcoin")

    def test_summary_agrees_with_series_readmes(self):
        # README.md of time-pr-v1 and time-main-b-v1, computed before this script existed
        expected = {
            ("t_wait_s", "pr", "A"): (64, 58, 67, 71.0, 55, 72),
            ("t_wait_s", "pr", "B"): (223, 216, 229, 235.8, 210, 245),
            ("t_exec_s", "pr", "A"): (62, 57, 65, 69.0, 53, 70),
            ("t_exec_s", "pr", "B"): (221, 214, 227, 233.9, 209, 243),
            ("t_wait_s", "main", "A"): (77, 73, 79, 101.1, 67, 132),
            ("t_wait_s", "main", "B"): (259.5, 255, 271, 281.5, 238, 294),
            ("t_exec_s", "main", "A"): (75, 71, 77, 99.1, 65, 130),
            ("t_exec_s", "main", "B"): (257.5, 253, 269, 279.6, 236, 292),
        }
        summary = self.results["summary"].set_index(["measure", "trigger", "variant"])
        for key, values in expected.items():
            row = summary.loc[key]
            found = [row["median"], row.ci_low, row.ci_high, round(row.p90 + 1e-9, 1), row["min"], row["max"]]
            self.assertEqual(found, list(values), key)

    def test_kinds_of_work_add_up_to_jobs(self):
        found = self.results["per_run"].sum(axis=1)
        expected = self.jobs.set_index(["trigger", "variant", "job_name", "run_id"]).duration_s
        self.assertEqual(len(found), len(expected))
        self.assertTrue((found == expected.reindex(found.index)).all())

    def test_needs_match_the_workflow_of_variant_b(self):
        workflow = yaml.safe_load((REPOSITORY / ".github/workflows/devsecops-ci.yml").read_text(encoding="utf-8"))
        needs = {name: [job["needs"]] if isinstance(job["needs"], str) else job["needs"]
                 for name, job in workflow["jobs"].items() if "needs" in job}
        self.assertEqual(needs, at.NEEDS["B"])

    def test_critical_path(self):
        times = {"lint": 10, "test": 40, "build": 100, "sbom": 120, "dast": 190, "report": 210}
        jobs = pd.DataFrame({"job_name": times.keys(), "completed_at": times.values()})
        self.assertEqual(at.critical_path(jobs, "B"), "test → build → dast → report")


if __name__ == "__main__":
    unittest.main()
