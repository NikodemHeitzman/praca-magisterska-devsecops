"""Tests for experiment/scripts/triage.py (no network, no git).

Run: python -m unittest discover -s experiment/scripts/tests
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import triage  # noqa: E402

EXPERIMENT = Path(__file__).resolve().parents[2]
SERIES = EXPERIMENT / "data" / "eff-v1"
CONTROL = "48157746542"
SHEET = EXPERIMENT / "results" / "triage.csv"

PYTHON = """import os
SECRET = "x"

class Settings:
    @property
    def path(self):
        return "/tmp"

async def login():
    return 1
"""
TERRAFORM = """# comment
resource "aws_instance" "app" {
  root_block_device {
    encrypted = false
  }
}

locals {
  a = 1
}
"""


def finding(**changes):
    f = {"tool": "bandit", "rule": "B1", "path": "a.py", "line": 7, "package": None,
         "status": "blocking", "gate_key": ["bandit", "B1", "a.py"]}
    return f | changes


def label(cls, status="blocking", doubtful="", **changes):
    row = {"status": status, "tool": "t", "rule": "r", "location": "l", "trials": "GT-01",
           "gate_key": "k", "class": cls, "doubtful": doubtful}
    return row | changes


class Location(unittest.TestCase):
    def test_python_scope(self):
        for line, scope in [(2, ""), (5, "Settings.path"), (7, "Settings.path"), (10, "login")]:
            self.assertEqual(triage.python_scope(PYTHON, line), scope)

    def test_terraform_block(self):
        for line, block in [(1, ""), (2, "aws_instance.app"), (4, "aws_instance.app"),
                            (6, "aws_instance.app"), (7, ""), (9, "locals")]:
            self.assertEqual(triage.terraform_block(TERRAFORM, line), block)

    def test_package_and_plain_file(self):
        image = finding(tool="trivy-image", package="zlib1g==1", path="Debian")
        self.assertEqual(triage.location(image, None), "zlib1g==1")
        self.assertEqual(triage.location(finding(path="Dockerfile"), None), "Dockerfile")


class Rows(unittest.TestCase):
    def build(self, runs, audit=None):
        return triage.build_rows(runs, audit or {}, source=lambda commit: lambda path: PYTHON)

    def test_moved_line_is_one_finding_and_other_function_is_another(self):
        rows = self.build([("GT-01", "c", [finding(line=5)]),
                           ("GT-02", "c", [finding(line=7), finding(line=10)])])
        self.assertEqual([(r["location"], r["trials"], r["records"]) for r in rows],
                         [("a.py::Settings.path", "GT-01 GT-02", "2"), ("a.py::login", "GT-02", "1")])

    def test_below_threshold_is_out_of_scope(self):
        self.assertEqual(self.build([("GT-01", "c", [finding(status="below_threshold")])]), [])

    def test_status_conflict(self):
        with self.assertRaisesRegex(triage.DataError, "both"):
            self.build([("GT-01", "c", [finding(), finding(status="excepted")])])

    def test_audit_marks_known_findings_and_adds_new_ones(self):
        zap = finding(tool="zap", rule="10098", path="/", line=None)
        rows = self.build([("GT-12", "c", [zap])],
                          {("zap", "10098", "/"): {"agg-a"}, ("zap", "10098", "/x"): {"agg-a"}})
        self.assertEqual([(r["status"], r["location"], r["audit"]) for r in rows],
                         [("blocking", "/", "agg-a"), ("audit", "/x", "agg-a")])


class Precision(unittest.TestCase):
    def test_doubtful_true_findings_count_as_false_alarms_in_pessimistic_variant(self):
        rows = [label("Z_kat"), label("Z_poza"), label("Z_poza", doubtful="yes"), label("Z_FP", doubtful="yes")]
        self.assertEqual(triage.precision(rows), (0.75, 0.5))

    def test_excepted_findings_do_not_change_m6(self):
        first = triage.summary([label("Z_kat"), label("Z_FP", status="excepted")])[0]
        self.assertIn("|Z| = 1,", first)
        self.assertIn("M6 100.0%", first)


class CommittedSheet(unittest.TestCase):
    def setUp(self):
        self.sheet = triage.read_sheet(SHEET)

    def assert_rejected(self, message):
        with self.assertRaisesRegex(triage.DataError, message):
            triage.check(self.sheet, SERIES, CONTROL)

    def test_sheet_covers_the_raw_data(self):
        triage.check(self.sheet, SERIES, CONTROL)

    def test_missing_finding(self):
        del self.sheet[0]
        self.assert_rejected("differs from the raw data")

    def test_missing_audit_finding(self):
        self.sheet = [r for r in self.sheet if r["status"] != "audit"]
        self.assert_rejected("audit findings missing")

    def test_missing_label(self):
        self.sheet[0]["class"] = ""
        self.assert_rejected("invalid label")

    def test_catalogue_item_only_with_z_kat(self):
        self.sheet[0]["class"] = "Z_poza"
        self.assert_rejected("invalid label")


if __name__ == "__main__":
    unittest.main()
