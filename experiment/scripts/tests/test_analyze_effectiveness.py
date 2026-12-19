"""Tests for experiment/scripts/analyze_effectiveness.py (no network; need pandas and PyYAML).

Run: uv run --project experiment --locked python -m unittest discover -s experiment/scripts/tests
The tests are skipped where the analysis environment is missing.
"""

import copy
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import analyze_effectiveness as ae
except ImportError as e:
    raise unittest.SkipTest(f"analysis environment not available: {e}") from e


def finding(status, tool="semgrep", rule="r", path="app/x.py"):
    return {"tool": tool, "rule": rule, "path": path, "package": None, "status": status}


class Trials(unittest.TestCase):
    LABELS = {("semgrep", "r", "app/x.py"): "GT-01", ("semgrep", "fp", "app/x.py"): "Z_FP"}

    def hits(self, findings, control=()):
        return ae.trial_hits("GT-01", findings, Counter(map(ae.key, control)), self.LABELS)

    def test_classes(self):
        hit = {"semgrep": {"r": "blocking"}}
        below = {"bandit": {"B608": "below_threshold"}}
        self.assertEqual(ae.trial_class(True, hit), "Z1")
        self.assertEqual(ae.trial_class(True, below), "Z3")
        self.assertEqual(ae.trial_class(True, {}), "Z3")
        self.assertEqual(ae.trial_class(False, below), "Z2")
        self.assertEqual(ae.trial_class(False, {}), "Z4")

    def test_blocking_hit_in_a_passing_run(self):
        with self.assertRaises(ae.DataError):
            ae.trial_class(False, {"semgrep": {"r": "blocking"}})

    def test_false_alarm_is_not_a_hit(self):
        self.assertEqual(self.hits([finding("blocking", rule="fp")]), {})

    def test_blocking_finding_without_a_label(self):
        with self.assertRaisesRegex(ae.DataError, "no label"):
            self.hits([finding("blocking", rule="unknown")])

    def test_finding_of_the_clean_version_is_not_a_hit(self):
        old = finding("below_threshold", rule="old")
        self.assertEqual(self.hits([old], control=[old]), {})

    def test_new_finding_below_the_threshold_needs_a_decision(self):
        with self.assertRaisesRegex(ae.DataError, "not classified"):
            self.hits([finding("below_threshold", rule="new")])

    def test_without_custom_rules(self):
        hits = {"semgrep": {"own": "blocking"}, "bandit": {"B1": "blocking"}}
        self.assertEqual(ae.without_rules(hits, {"own"}), {"bandit": {"B1": "blocking"}})


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ae.load()
        cls.results = ae.analyze(*cls.data)

    def test_metrics_of_the_series(self):
        # README.md of eff-v1, results/A, results/B and results/README.md
        expected = {"n": 19, "n_scope": 16, "m1": 15, "m1_scope": 15, "m3_a": 19, "m3_b": 4, "stopped": 15,
                    "needed": 16, "h1": "odrzucona", "n_blocked": 15, "n_false_alarm": 0}
        self.assertEqual({k: self.results["metrics"][k] for k in expected}, expected)

    def test_custom_rules_decide_exactly_where_the_catalogue_says(self):
        catalogue, custom = self.data[0], self.data[4]
        expected = {p["id"] for p in catalogue if any(d.get("regula_wlasna") for d in p["oczekiwany_detektor"] or [])}
        items = self.results["items"]
        changed = set(items[(items.class_b == "Z1") & (items.class_b_no_custom != "Z1")].item)
        self.assertEqual(changed, expected)
        self.assertEqual(len(custom), 2)
        self.assertEqual(self.results["metrics"]["stopped_no_custom"], 13)

    def test_class_different_from_the_confirmed_one(self):
        data = copy.deepcopy(self.data[:4])
        data[1]["B"]["GT-01"]["class"] = "Z4"
        with self.assertRaisesRegex(ae.DataError, "GT-01"):
            ae.analyze(*data, self.data[4])

    def test_audit_contradicting_a_trial(self):
        data = copy.deepcopy(self.data[:4])
        data[1]["B"]["GT-05"]["audit_r1"] = "absent"
        with self.assertRaisesRegex(ae.DataError, "audit contradicts"):
            ae.analyze(*data, self.data[4])

    def test_trial_blocked_only_by_false_alarms(self):
        data = copy.deepcopy(self.data[:4])
        data[2].update({k: "Z_FP" for k, item in data[2].items() if item == "GT-14"})
        data[1]["B"]["GT-14"].update({"class": "Z3", "audit_r1": "present"})
        metrics = ae.analyze(*data, self.data[4])["metrics"]
        self.assertEqual((metrics["n_blocked"], metrics["n_false_alarm"], metrics["stopped"]), (15, 1, 14))

    def test_local_scan_of_gt16(self):
        scan = ae.load_gt16()
        self.assertEqual(scan, {"clean": [], "gt-16": [("unpinned-uses", "High", "High")]})
        ae.report(self.results, scan)
        with self.assertRaisesRegex(ae.DataError, "GT-16"):
            ae.report(self.results, {"clean": [], "gt-16": []})

    def test_detectors_different_from_the_catalogue(self):
        # README.md of eff-v1: GT-05 had no hit, GT-09 was also hit by Semgrep (decision D4 of E09-01)
        rows = {r["item"]: (r["missing"], r["extra"]) for r in self.results["detectors"]}
        self.assertEqual(rows["GT-05"], (["OWASP ZAP", "Semgrep"], []))
        self.assertEqual(rows["GT-09"], ([], ["Semgrep"]))
        self.assertNotIn("GT-10", rows)

    def test_stages_cover_every_item(self):
        groups = self.results["groups"]
        for variant in "ab":
            total = sum(groups[f"stage_{variant}_{s}"] for s in ("PR", "audit", "none"))
            self.assertTrue((total == groups["items"]).all())


if __name__ == "__main__":
    unittest.main()
