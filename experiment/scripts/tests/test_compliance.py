"""Tests for experiment/scripts/compliance.py (no network, no git).

Run: python -m unittest discover -s experiment/scripts/tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import compliance  # noqa: E402

RESULTS = Path(__file__).resolve().parents[2] / "results"


def row(**changes):
    r = dict.fromkeys(compliance.FIELDS, "")
    r.update(id="X-1", source="204D-A", strength="SHOULD", strict_strength="SHOULD", applicability="T",
             requirement="req", a="no", a_evidence="{a:x}", b="yes", b_evidence="{b:y}")
    r.update(changes)
    return r


def not_applicable(**changes):
    return row(**{"applicability": "N", "a": "na", "b": "na", "note": "reason", **changes})


class ValidateTest(unittest.TestCase):
    def assert_invalid(self, text, *rows):
        with self.assertRaisesRegex(compliance.DataError, text):
            compliance.validate(list(rows))

    def test_valid(self):
        compliance.validate([row(), not_applicable(id="X-2"), row(id="X-3", b_alt="partial", note="why")])

    def test_invalid(self):
        self.assert_invalid("duplicate", row(), row())
        self.assert_invalid("unknown source", row(source="?"))
        self.assert_invalid("unknown applicability", row(applicability="?"))
        self.assert_invalid("strength must be", row(strength=""))
        self.assert_invalid("invalid rating", row(b="na"))
        self.assert_invalid("has no reference", row(a_evidence="trust me"))
        self.assert_invalid("needs a note", row(b_alt="partial"))
        self.assert_invalid("invalid alternative", row(b_alt="yes", note="why"))
        self.assert_invalid("must be rated na", not_applicable(b="yes"))
        self.assert_invalid("missing reason", not_applicable(note=""))
        self.assert_invalid("must not apply", row(source="OWASP-N"))


class CoverageTest(unittest.TestCase):
    ROWS = [row(id="1"), row(id="2", b="partial", b_alt="yes"), row(id="3", b_alt="partial"), row(id="4", b="no"),
            row(id="5", strength="MUST", strict_strength="MUST"), row(id="6", strict_strength="MUST"),
            not_applicable(id="7")]

    def test_counts_skip_not_applicable(self):
        self.assertEqual(compliance.coverage(self.ROWS, "b", "SHOULD"), (3, 1, 1, 5))
        self.assertEqual(compliance.coverage(self.ROWS, "b", "MUST"), (1, 0, 0, 1))

    def test_bounds(self):
        self.assertEqual(compliance.coverage(self.ROWS, "b", "SHOULD", "low"), (2, 2, 1, 5))
        self.assertEqual(compliance.coverage(self.ROWS, "b", "SHOULD", "high"), (4, 0, 1, 5))

    def test_strict_strength(self):
        self.assertEqual(compliance.coverage(self.ROWS, "b", "MUST", field="strict_strength"), (2, 0, 0, 2))

    def test_m7(self):
        self.assertEqual(compliance.m7((3, 1, 1, 5)), (0.6, 0.7))

    def test_h3a_ignores_partial_and_includes_the_threshold(self):
        must = [row(id=f"m{i}", strength="MUST", b="yes" if i < 4 else "no") for i in range(5)]
        half = [row(id="s1"), row(id="s2", b="partial")]
        self.assertTrue(compliance.h3a(must + half, "b"))
        self.assertFalse(compliance.h3a(must + half + [row(id="s3", b="partial")], "b"))


class RenderTest(unittest.TestCase):
    def test_links(self):
        self.assertIn("/blob/pipeline-a-v1/d/x.yml)", compliance.cell("{a:d/x.yml}"))
        self.assertIn("(../../docs/x.md)", compliance.cell("{f:docs/x.md}"))
        self.assertIn("/actions/runs/12)", compliance.cell("{run:12}"))

    def test_insert_is_repeatable(self):
        text = f"head\n{compliance.BEGIN}\nold\n{compliance.END}\ntail\n"
        once = compliance.insert(text, "new")
        self.assertEqual(compliance.insert(once, "new"), once)
        self.assertTrue(once.startswith("head\n") and once.endswith("\ntail\n"))
        with self.assertRaises(compliance.DataError):
            compliance.insert("no markers", "new")


class ChecklistTest(unittest.TestCase):
    def setUp(self):
        self.rows = compliance.read_rows(RESULTS / "compliance.csv")

    def test_composition(self):
        compliance.validate(self.rows)
        listed = [r for r in self.rows if r["source"] != compliance.EXCLUDED]
        self.assertEqual((len(listed), len(self.rows) - len(listed)), (59, 14))
        self.assertEqual([r["id"] for r in listed if r["applicability"] == "N"], ["UPD-3*", "GitOps-REQ-4"])
        self.assertEqual(compliance.coverage(listed, "b", "MUST")[3], 7)
        self.assertEqual(compliance.coverage(listed, "b", "SHOULD")[3], 50)

    def test_report_is_current(self):
        report = (RESULTS / "compliance.md").read_text(encoding="utf-8")
        self.assertEqual(compliance.insert(report, compliance.tables(self.rows)), report)


if __name__ == "__main__":
    unittest.main()
