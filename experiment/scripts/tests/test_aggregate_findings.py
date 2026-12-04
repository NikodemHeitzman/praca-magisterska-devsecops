"""Tests for experiment/scripts/aggregate_findings.py (no network; needs PyYAML).

Fixtures (fixtures/findings/<run>/<artifact>/<report>): reports from the artifacts of real runs of
devsecops-ci, devsecops-gates and workflow-lint, trimmed to the fields the aggregator and the gate
scripts read. Gitleaks ran with --redact, so its report holds no secret value.
  clean-main     push on main, 46509537694 (all devsecops-ci reports) + workflow-lint 46511588616
  pr45-expired   PR #45, 46508028983: the B108 exception expired (its gate-exceptions.yaml)
  pr42-gt12-13   PR #42, 46481931682: GT-12 and GT-13 (sast, dast)
  pr32-gt08      PR #32, 45624539051: GT-08 (image)
  pr29-gt09-11   PR #29, 45481094159: GT-09, GT-10, GT-11 (iac)
  pr26-gt07      PR #26, 45430653098: GT-07 (sca)
  pr19-gt02      PR #19, 45386949610: GT-02 (secrets)
  pr12-gt15-17   PR #12, 45192614579: unpinned action (workflow-lint, zizmor)
Runs before E07-11 used an exceptions file without owner and expiry, which gate_exceptions.py now
rejects. All fixtures are read with gate-exceptions-b-v1.yaml, the exceptions file of the frozen
pipeline-b-v1 (git show pipeline-b-v1:.github/gate-exceptions.yaml): it has the entries of those
runs. Later entries (E08-01, E08-02) cover new Terraform files and drop CKV2_AWS_11 and
AWS-0178 for work/network.tf, which the fixture reports still contain. LiveExceptionsFile checks
the current file.

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import aggregate_findings as af  # noqa: E402
import dast_gate  # noqa: E402  (on sys.path through aggregate_findings)
import gate_exceptions  # noqa: E402
import iac_gate  # noqa: E402
import image_gate  # noqa: E402
import sast_gate  # noqa: E402
import sca_gate  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "findings"
EXCEPTIONS = FIXTURES / "gate-exceptions-b-v1.yaml"
LIVE_EXCEPTIONS = af.REPO / ".github" / "gate-exceptions.yaml"
TODAY = datetime.date(2026, 11, 30)


def run_aggregator(test, run, *extra, exceptions=None, reports=None):
    """Run main() on a fixture run; return (exit code, findings.json document, stdout)."""
    d = tempfile.TemporaryDirectory()
    test.addCleanup(d.cleanup)
    out = Path(d.name) / "findings.json"
    summary = Path(d.name) / "summary.md"
    argv = [
        "--reports",
        str(reports or FIXTURES / run),
        "--out",
        str(out),
        "--exceptions",
        str(exceptions or EXCEPTIONS),
        "--today",
        TODAY.isoformat(),
        "--run-id",
        "1",
        *extra,
    ]
    buf = io.StringIO()
    with (
        mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}),
        contextlib.redirect_stdout(buf),
    ):
        code = af.main(argv)
    doc = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    test.summary = summary.read_text(encoding="utf-8") if summary.exists() else ""
    return code, doc, buf.getvalue()


def of(doc, tool, status=None):
    return [
        f
        for f in doc["findings"]
        if f["tool"] == tool and (status is None or f["status"] == status)
    ]


class CleanVersion(unittest.TestCase):
    def setUp(self):
        self.code, self.doc, _ = run_aggregator(self, "clean-main", "--with-workflow-lint")

    def test_every_tool_read_and_nothing_blocks(self):
        self.assertEqual(self.code, 0)
        self.assertEqual({e["status"] for e in self.doc["tools"].values()}, {"ok"})
        self.assertEqual([f for f in self.doc["findings"] if f["status"] == "blocking"], [])

    def test_counts_match_the_exception_list(self):
        t = self.doc["tools"]
        self.assertEqual((t["semgrep"]["excepted"], t["bandit"]["excepted"]), (2, 1))
        self.assertEqual((t["checkov"]["excepted"], t["trivy-config"]["excepted"]), (15, 8))
        # Trivy image: every (CVE, package) entry; 29 package entries behind 16 exceptions
        self.assertEqual(t["trivy-image"]["findings"], 254)
        self.assertEqual(t["trivy-image"]["excepted"], 29)
        excepted_keys = {tuple(f["gate_key"]) for f in of(self.doc, "trivy-image", "excepted")}
        self.assertEqual(len(excepted_keys), 16)
        self.assertEqual((t["zap"]["excepted"], t["zap"]["below_threshold"]), (4, 3))

    def test_record_fields(self):
        semgrep = of(self.doc, "semgrep")[0]
        for field in (
            "tool",
            "gate",
            "rule",
            "path",
            "line",
            "severity",
            "severity_native",
            "cwe",
            "status",
            "gate_key",
            "exception",
        ):
            self.assertIn(field, semgrep)
        self.assertNotIn("blocks", semgrep)
        bandit = of(self.doc, "bandit")[0]
        self.assertEqual(
            (bandit["rule"], bandit["cwe"], bandit["severity"]), ("B108", ["CWE-377"], "medium")
        )
        self.assertEqual(
            bandit["exception"], {"owner": "author", "expires": "2027-05-31", "state": "active"}
        )
        checkov = of(self.doc, "checkov")[0]
        self.assertFalse(checkov["path"].startswith("/"))
        self.assertEqual((checkov["severity"], checkov["cwe"]), ("unknown", []))

    def test_metadata(self):
        self.assertEqual(self.doc["schema"], "findings/1")
        self.assertEqual(
            self.doc["metadata"]["trivy_db"]["UpdatedAt"], "2026-11-25T07:11:44.18325427Z"
        )
        self.assertEqual(self.doc["metadata"]["semgrep_ruleset"]["rule_count"], 1074)
        self.assertEqual(self.doc["exceptions"]["date"], "2026-11-30")
        # Every entry of pipeline-b-v1 is active until 2027-05-31; the count follows the file.
        entries = EXCEPTIONS.read_text(encoding="utf-8").count("\n  - tool: ")
        self.assertEqual(self.doc["exceptions"]["active"], entries)
        self.assertEqual(self.doc["tools"]["zap"]["version"], "2.17.0")

    def test_job_summary(self):
        self.assertIn("### Security findings of the run", self.summary)
        self.assertIn("| trivy-image | build | ok | 254 | 0 | 29 | 225 |", self.summary)


class CatalogItems(unittest.TestCase):
    def test_gt02_gitleaks_blocks_without_secret(self):
        code, doc, out = run_aggregator(self, "pr19-gt02")
        [f] = of(doc, "gitleaks")
        self.assertEqual(
            (f["rule"], f["path"], f["line"], f["status"]),
            ("generic-api-key", "app/ticketing/config.py", 11, "blocking"),
        )
        text = json.dumps(doc)
        self.assertNotIn("REDACTED", text)
        self.assertNotIn("JWT_SECRET", text)

    def test_gt07_pip_audit_without_duplicates(self):
        _, doc, _ = run_aggregator(self, "pr26-gt07")
        found = of(doc, "pip-audit", "blocking")
        self.assertEqual(len(found), 5)
        self.assertEqual(doc["tools"]["pip-audit"]["duplicates"], 5)
        self.assertEqual({f["package"] for f in found}, {"jinja2==3.1.2"})
        aliases = {a for f in found for a in f["aliases"]}
        self.assertIn("CVE-2024-22195", aliases)

    def test_gt08_trivy_image_blocks_49_cves(self):
        _, doc, _ = run_aggregator(self, "pr32-gt08")
        keys = {tuple(f["gate_key"]) for f in of(doc, "trivy-image", "blocking")}
        self.assertEqual(len(keys), 49)  # E07-07: 65 above threshold, 16 excepted
        above = {
            tuple(f["gate_key"]) for f in of(doc, "trivy-image") if f["status"] != "below_threshold"
        }
        self.assertEqual(len(above), 65)

    def test_gt09_to_gt11_iac(self):
        _, doc, _ = run_aggregator(self, "pr29-gt09-11")
        blocking = {(f["tool"], f["rule"]) for f in doc["findings"] if f["status"] == "blocking"}
        self.assertEqual(
            blocking,
            {
                ("checkov", "CKV_DOCKER_3"),
                ("checkov", "CKV_AWS_24"),
                ("checkov", "CKV_AWS_8"),
                ("trivy-config", "DS-0002"),
                ("trivy-config", "AWS-0107"),
                ("trivy-config", "AWS-0131"),
            },
        )

    def test_gt12_gt13_zap_and_semgrep(self):
        _, doc, _ = run_aggregator(self, "pr42-gt12-13")
        zap = {f["rule"] for f in of(doc, "zap", "blocking")}
        self.assertTrue({"10098", "10020-1"} <= zap)
        self.assertEqual(
            {f["path"] for f in of(doc, "zap") if f["rule"] == "10098"},
            {"/", "/login", "/static/style.css"},
        )
        [cors] = of(doc, "semgrep", "blocking")
        self.assertEqual((cors["cwe"], cors["severity"]), (["CWE-942"], "medium"))

    def test_expired_exception_blocks(self):
        _, doc, _ = run_aggregator(
            self, "pr45-expired", exceptions=FIXTURES / "pr45-expired" / "gate-exceptions.yaml"
        )
        [b108] = of(doc, "bandit")
        self.assertEqual(b108["status"], "blocking")
        self.assertEqual(b108["exception"]["state"], "expired")
        self.assertEqual(doc["tools"]["bandit"]["expired_exceptions"], 1)
        self.assertEqual(doc["exceptions"]["expired"], 1)

    def test_zizmor_local_mode(self):
        _, doc, _ = run_aggregator(self, "pr12-gt15-17", "--with-workflow-lint")
        [f] = of(doc, "zizmor")
        self.assertEqual(
            (f["rule"], f["path"], f["line"], f["status"], f["severity"]),
            ("unpinned-uses", ".github/workflows/neg-unpinned.yml", 12, "blocking", "high"),
        )


class MissingData(unittest.TestCase):
    def test_missing_report_is_listed_not_zero(self):
        code, doc, out = run_aggregator(self, "pr26-gt07")
        self.assertEqual(code, 0)
        semgrep = doc["tools"]["semgrep"]
        self.assertEqual(semgrep["status"], "missing")
        self.assertNotIn("findings", semgrep)
        self.assertIn("::warning::semgrep report missing", out)
        self.assertIn("No data (not the same as no findings)", self.summary)
        self.assertNotIn("zizmor", doc["tools"])  # workflow-lint only with --with-workflow-lint

    def test_unusable_report(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "sast-reports").mkdir()
            (Path(d) / "sast-reports" / "semgrep.json").write_text("{not json", encoding="utf-8")
            (Path(d) / "sast-reports" / "bandit.json").write_text(
                '{"results": 1}', encoding="utf-8"
            )
            code, doc, _ = run_aggregator(self, None, reports=Path(d))
        self.assertEqual(code, 0)
        self.assertEqual(doc["tools"]["semgrep"]["status"], "unusable")
        self.assertEqual(doc["tools"]["bandit"]["status"], "unusable")

    def test_unusable_exceptions_file_fails(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "exceptions.yaml"
            bad.write_text("exceptions:\n  - tool: semgrep\n", encoding="utf-8")
            code, doc, out = run_aggregator(self, "clean-main", exceptions=bad)
        self.assertEqual(code, 2)
        self.assertIsNone(doc)
        self.assertIn("exceptions file unusable", out)


class LiveExceptionsFile(unittest.TestCase):
    """The current .github/gate-exceptions.yaml is valid and every entry is active on TODAY."""

    def test_loads_and_all_active(self):
        active, expired = gate_exceptions.load(LIVE_EXCEPTIONS, gate_exceptions.TOOLS, today=TODAY)
        entries = LIVE_EXCEPTIONS.read_text(encoding="utf-8").count("\n  - tool: ")
        self.assertEqual((len(active), expired), (entries, []))


class Normalisation(unittest.TestCase):
    def test_cwe(self):
        self.assertEqual(af.cwe_list("CWE-352: Cross-Site Request Forgery (CSRF)"), ["CWE-352"])
        self.assertEqual(af.cwe_list(["CWE-209: x", "CWE-489: y"]), ["CWE-209", "CWE-489"])
        self.assertEqual(af.cwe_list(377), ["CWE-377"])
        self.assertEqual(af.cwe_list("-1"), [])
        self.assertEqual(af.cwe_list(None), [])

    def test_severity(self):
        self.assertEqual(af.common_severity("semgrep", "ERROR"), "high")
        self.assertEqual(af.common_severity("semgrep", "MEDIUM"), "medium")
        self.assertEqual(af.common_severity("zap", "Informational"), "info")
        self.assertEqual(af.common_severity("checkov", None), "unknown")
        self.assertEqual(af.common_severity("trivy-image", "UNKNOWN"), "unknown")


class AgreesWithGates(unittest.TestCase):
    """R1: the status in findings.json gives the same decision as the gate script."""

    def gate(self, module, argv):
        buf = io.StringIO()
        with (
            mock.patch.object(gate_exceptions, "today_utc", return_value=TODAY),
            mock.patch.object(sys, "argv", ["gate", *argv]),
            mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}),
            contextlib.redirect_stdout(buf),
        ):
            code = module.main()
        # one ::error line per blocking finding (per gate unit in sca, image and dast)
        errors = [
            line
            for line in buf.getvalue().splitlines()
            if line.startswith("::error") and "input unusable" not in line
        ]
        return code, len(errors)

    def check(self, run, gate, module, argv, exceptions=EXCEPTIONS, unique=False):
        _, doc, _ = run_aggregator(self, run, exceptions=exceptions)
        blocking = [f for f in doc["findings"] if f["gate"] == gate and f["status"] == "blocking"]
        n = len({tuple(f["gate_key"]) for f in blocking}) if unique else len(blocking)
        code, errors = self.gate(module, [*argv, "--exceptions", str(exceptions)])
        self.assertEqual(code, 1 if blocking else 0, f"{run} {gate}")
        self.assertEqual(errors, n, f"{run} {gate}")

    def test_sast(self):
        for run, exc in (
            ("clean-main", EXCEPTIONS),
            ("pr42-gt12-13", EXCEPTIONS),
            ("pr45-expired", FIXTURES / "pr45-expired" / "gate-exceptions.yaml"),
        ):
            r = FIXTURES / run / "sast-reports"
            self.check(
                run,
                "sast",
                sast_gate,
                ["--semgrep", str(r / "semgrep.json"), "--bandit", str(r / "bandit.json")],
                exceptions=exc,
            )

    def test_sca(self):
        for run in ("clean-main", "pr26-gt07"):
            r = FIXTURES / run / "sca-reports"
            self.check(
                run,
                "sca",
                sca_gate,
                ["--pip-audit", str(r / "pip-audit.json"), "--path", af.SCA_PATH],
                unique=True,
            )

    def test_iac(self):
        with tempfile.TemporaryDirectory() as root:  # no trivy:ignore, no scanner config files
            for run in ("clean-main", "pr29-gt09-11"):
                r = FIXTURES / run / "iac-reports"
                self.check(
                    run,
                    "iac",
                    iac_gate,
                    [
                        "--checkov",
                        str(r / "checkov.json"),
                        "--trivy",
                        str(r / "trivy-config.json"),
                        "--hadolint",
                        str(r / "hadolint.json"),
                        "--scan-path",
                        ".",
                        "--repo-root",
                        root,
                    ],
                )

    def test_image(self):
        for run in ("clean-main", "pr32-gt08"):
            r = FIXTURES / run / "image-scan-reports"
            self.check(
                run,
                "build",
                image_gate,
                ["--trivy", str(r / "trivy-image.json"), "--db-metadata", str(r / "trivy-db.json")],
                unique=True,
            )

    def test_dast(self):
        for run in ("clean-main", "pr42-gt12-13"):
            r = FIXTURES / run / "dast-reports"
            self.check(
                run,
                "dast",
                dast_gate,
                [
                    "--report",
                    str(r / "zap.json"),
                    "--target",
                    af.ZAP_TARGET,
                    "--zap-version",
                    "2.17.0",
                ],
                unique=True,
            )


if __name__ == "__main__":
    unittest.main()
