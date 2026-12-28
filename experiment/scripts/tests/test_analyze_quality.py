"""Tests for analyze_precision.py, analyze_compliance.py and analyze_hypotheses.py (no network, no git).

Run: uv run --project experiment --locked python -m unittest discover -s experiment/scripts/tests
The tests are skipped where the analysis environment is missing.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import analyze_compliance as ac
    import analyze_hypotheses as ah
    import analyze_precision as ap
except ImportError as e:
    raise unittest.SkipTest(f"analysis environment not available: {e}") from e


def finding(cls, status="blocking", doubtful="", number=0):
    return {"status": status, "tool": "semgrep", "rule": "r", "location": f"x{number}", "trials": "control", "records": "1",
            "audit": "", "gate_key": f"k{number}", "class": cls, "item": "GT-01" if cls == "Z_kat" else "",
            "doubtful": doubtful, "justification": "j"}


class Precision(unittest.TestCase):
    def test_rule_of_h2b(self):
        self.assertEqual(ap.h2b(0.5, 0.5), "potwierdzona")
        self.assertEqual(ap.h2b(0.8, 0.49), "nierozstrzygnięta")
        self.assertEqual(ap.h2b(0.49, 0.2), "odrzucona")

    def test_flips_needed(self):
        self.assertEqual(ap.flips_needed(10, 0), 6)  # 5/10 still meets the threshold
        self.assertEqual(ap.flips_needed(10, 5), 1)
        self.assertEqual(ap.flips_needed(10, 6), 0)

    def test_doubtful_findings_decide(self):
        rows = [finding("Z_kat")] * 2 + [finding("Z_poza", doubtful="yes")] * 2 + [finding("Z_FP")]
        rows = [r | {"gate_key": str(i)} for i, r in enumerate(rows)]
        result = ap.analyze(rows + [finding("Z_FP", status="excepted")])
        main = result["sets"].iloc[0]
        self.assertEqual((main.m6, main.m6_pessimistic, result["h2b"]), (0.8, 0.4, "nierozstrzygnięta"))

    def test_gate_key_with_two_classes(self):
        with self.assertRaisesRegex(ap.DataError, "two classes"):
            ap.analyze([finding("Z_kat") | {"gate_key": "k"}, finding("Z_FP") | {"gate_key": "k"}])

    def test_current_classification(self):
        result = ap.analyze(ap.load())  # experiment/results/README.md, "triage.csv"
        got = {s.set: (s.findings, s.Z_kat, s.Z_poza, s.Z_FP, s.doubtful) for s in result["sets"].itertuples()}
        self.assertEqual(got, {"blocking": (171, 171, 0, 0, 0), "blocking_no_gt08": (41, 41, 0, 0, 0),
                               "blocking_gate_key": (88, 88, 0, 0, 0), "excepted_clean": (75, 0, 41, 34, 33),
                               "excepted": (101, 0, 67, 34, 33), "all": (272, 171, 67, 34, 33)})


class Compliance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ac.load()
        cls.results = ac.analyze(*cls.data)

    def test_missing_items(self):
        self.assertEqual(ac.missing_items((23, 24, 3, 50), 0.5), 2)
        self.assertEqual(ac.missing_items((25, 0, 25, 50), 0.5), 0)

    def test_decisions(self):
        self.assertEqual((self.results["h3a"], self.results["h3b"]), ("odrzucona", "potwierdzona"))
        self.assertEqual(self.results["missing"], {"MUST": 0, "SHOULD": 2})
        self.assertEqual(self.results["levels"], {"all": 3, "base": 2, "strict": 0, "A": 0})

    def test_changes_explain_the_difference_between_variants(self):
        changes, m7 = self.results["changes"], self.results["m7"]
        main = m7[m7.scope == m7.scope.iloc[0]].set_index(["strength", "variant"]).yes
        for strength in ("MUST", "SHOULD"):
            part = changes[changes.strength == strength]
            self.assertEqual((part.b == "yes").sum() - (part.a == "yes").sum(), main[strength, "B"] - main[strength, "A"])

    def test_level_needs_every_lower_level(self):
        rows = [{"id": "a", "level": 1, "mandatory": True, "state": "unmet"},
                {"id": "b", "level": 2, "mandatory": True, "state": "met"},
                {"id": "c", "level": 3, "mandatory": False, "state": "unmet"}]
        met = lambda r: r["state"] == "met"  # noqa: E731
        self.assertEqual(ac.slsa_level(rows, met), 0)
        rows[0]["state"] = "met"
        self.assertEqual(ac.slsa_level(rows, met), 3)  # a SHOULD requirement does not lower the level

    def test_unreadable_requirement_table(self):
        with self.assertRaisesRegex(ac.DataError, "cannot read"):
            ac.read_slsa("| SLSA-0 | x | L1 | ? | y |")
        with self.assertRaisesRegex(ac.DataError, "expected 15"):
            ac.read_slsa("| SLSA-0 | x | L1 | ✓ | y |")

    def test_attestation_from_another_runner(self):
        source = ac.EXPERIMENT / "data" / "compliance" / "attestation-b.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        data[0]["verificationResult"]["signature"]["certificate"]["runnerEnvironment"] = "self-hosted"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "attestation.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ac.DataError, "hosted runner"):
                ac.check_attestation(path)


class Hypotheses(unittest.TestCase):
    def test_clopper_pearson(self):
        # Closed form for k = n: (alpha / 2) ** (1 / n); k = 0 mirrors it.
        self.assertAlmostEqual(ah.clopper_pearson(20, 20)[0], 0.025 ** (1 / 20))
        self.assertAlmostEqual(ah.clopper_pearson(0, 19)[1], 1 - 0.025 ** (1 / 19))
        # Definition of the limits: the tails of the binomial distribution hold alpha / 2 each.
        low, high = ah.clopper_pearson(17, 20)
        self.assertAlmostEqual(ah.binomial_p(17, 20, low), 0.025)
        self.assertAlmostEqual(1 - ah.binomial_p(18, 20, high), 0.025)

    def test_claims_of_the_methodology(self):
        self.assertEqual([round(100 * ah.clopper_pearson(k, 20)[0], 1) for k in (17, 20)], [62.1, 83.2])
        self.assertEqual((ah.smallest_passing(20), ah.smallest_passing(19)), (20, 19))

    def test_all_hypotheses_are_decided(self):
        rows = ah.analyze()["hypotheses"].set_index("hypothesis")
        self.assertEqual(rows.state.to_dict(), {"H1": "odrzucona", "H2a": "potwierdzona", "H2b": "potwierdzona",
                                                "H3a": "odrzucona", "H3b": "potwierdzona"})
        self.assertIn("robocz", rows.loc["H2b", "status"])


if __name__ == "__main__":
    unittest.main()
