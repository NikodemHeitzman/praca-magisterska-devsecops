"""Tests for analyze_codeql.py (no network, no git).

Run: uv run --project experiment --locked python -m unittest discover -s experiment/scripts/tests
The tests are skipped where the analysis environment is missing.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    import analyze_codeql as cq
    import pandas as pd
except ImportError as e:
    raise unittest.SkipTest(f"analysis environment not available: {e}") from e


def sarif(precision="high", severity="error", version=cq.CODEQL_VERSION, ok=True):
    return {"runs": [{
        "invocations": [{"executionSuccessful": ok}],
        "tool": {"driver": {"semanticVersion": version}, "extensions": [
            {"rules": [{"id": "q", "properties": {"precision": precision, "problem.severity": severity}}]}]},
        "results": [{"ruleId": "q", "message": {"text": "m"}, "partialFingerprints": {"primaryLocationLineHash": "h"},
                     "locations": [{"physicalLocation": {"artifactLocation": {"uri": "a.py"},
                                                         "region": {"startLine": 3}}}]}]}]}


class Findings(unittest.TestCase):
    def test_suite_of_a_query(self):
        self.assertEqual(cq.sarif_findings(sarif())[0]["suite"], "default")
        self.assertEqual(cq.sarif_findings(sarif("medium", "error"))[0]["suite"], "extended")
        self.assertEqual(cq.sarif_findings(sarif("high", "recommendation"))[0]["suite"], "extended")

    def test_failed_analysis_or_other_version(self):
        for document in (sarif(ok=False), sarif(version="2.0.0")):
            with self.assertRaises(cq.DataError):
                cq.sarif_findings(document)

    def test_finding_of_the_clean_version_is_not_new(self):
        f = cq.sarif_findings(sarif())[0]
        moved = f | {"line": 9}  # the same line content in another place
        self.assertEqual(cq.new_findings([moved], [f]), [])
        self.assertEqual(cq.new_findings([f, moved], [f]), [moved])

    def test_new_finding_has_to_be_judged(self):
        f = cq.sarif_findings(sarif())
        with self.assertRaisesRegex(cq.DataError, "not judged"):
            cq.judge("GT-01", f, {})
        self.assertFalse(cq.judge("GT-01", f, {("GT-01", "q", "a.py"): False})[0]["hit"])


class Comparison(unittest.TestCase):
    def test_gt16_counts_in_14_but_not_in_the_union_with_m1(self):
        found = cq.sarif_findings(sarif())
        findings = {"clean": [], **{i: [] for i in cq.ITEMS}, "GT-05": found, "GT-16": found}
        none = {"semgrep": False, "semgrep_registry": False, "workflow_linters": False}
        tools = {i: none for i in cq.ITEMS}
        r = cq.analyze(findings, pd.DataFrame(), tools, {"GT-01"}, dict.fromkeys(cq.ITEMS, "t"),
                       {("GT-05", "q", "a.py"): True, ("GT-16", "q", "a.py"): True})
        self.assertEqual(int(r["items"].codeql_default.sum()), 2)
        self.assertEqual((r["n"], r["union"]["default"], r["added"]["default"]), (13, 2, ["GT-05"]))


if __name__ == "__main__":
    unittest.main()
