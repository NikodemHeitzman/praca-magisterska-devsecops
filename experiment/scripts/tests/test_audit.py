"""Tests for experiment/scripts/audit.py (no network; the git tests need the repository refs).

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import audit
from audit import ABSENT, NOT_APPLICABLE, PRESENT, UNCONFIRMED


CLEAN_BASE_A = "5b4586e43c3b4b3409c6746c1461feb5a051410b"


def has_ref(ref):
    return subprocess.run(["git", "-C", str(audit.REPO_ROOT), "rev-parse", "--verify", "--quiet",
                           ref], capture_output=True, check=False).returncode == 0


def patched(clean_text, change):
    """Clean text with the removed lines dropped and the added lines appended."""
    removed = set(change["removed"])
    kept = [line for line in clean_text.splitlines() if line.strip() not in removed]
    return "\n".join(kept + change["added"]) + "\n"


class ParsePatch(unittest.TestCase):
    def test_gt06(self):
        change = audit.read_patch("GT-06")["app/ticketing/routers/auth.py"]
        self.assertEqual(change["added"], ["username = form_data.username"])
        self.assertEqual(len(change["removed"]), 1)
        self.assertIn(".replace(", change["removed"][0])

    def test_signature_ignored(self):
        text = ("diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old line\n+new line\n"
                "-- \n2.56.0\n")
        self.assertEqual(audit.parse_patch(text), {"x": {"added": ["new line"],
                                                         "removed": ["old line"]}})

    def test_every_patch_parses(self):
        for path in sorted(audit.SEED_DIR.glob("GT-*.patch")):
            files = audit.parse_patch(path.read_text(encoding="utf-8"))
            self.assertTrue(files, path.name)
            for change in files.values():
                self.assertTrue(change["added"] or change["removed"], path.name)

    def test_gt07_and_gt08_values(self):
        change = audit.read_patch("GT-07")["app/requirements.txt"]
        self.assertEqual(audit.patched_requirement(change, "jinja2"), "3.1.2")
        self.assertEqual(audit.patched_python(
            "Subject: [PATCH] exp: seed GT-08 pin older python 3.14.6 base image digest"), "3.14.6")


class PatchLines(unittest.TestCase):
    change: ClassVar[dict] = {"added": ["return md5(x)", "import hashlib"], "removed": ["return argon(x)"]}
    clean = "import hashlib\ndef f(x):\n    return argon(x)\n"

    def test_present(self):
        text = "import hashlib\ndef f(x):\n    return md5(x)\n"
        r = audit.classify_patch_lines("GT-03", text, self.change, self.clean, "f")
        self.assertEqual(r["result"], PRESENT)
        self.assertEqual(r["evidence"]["added_lines"], 1)  # import hashlib is not distinctive

    def test_absent(self):
        r = audit.classify_patch_lines("GT-03", self.clean, self.change, self.clean, "f")
        self.assertEqual(r["result"], ABSENT)

    def test_partial(self):
        text = "def f(x):\n    pass\n"
        r = audit.classify_patch_lines("GT-03", text, self.change, self.clean, "f")
        self.assertEqual(r["result"], UNCONFIRMED)

    @unittest.skipUnless(has_ref(audit.CLEAN_APP_REF), "needs tag exp-clean-v1")
    def test_real_gt03(self):
        path = "app/ticketing/security.py"
        clean = audit.git_show(audit.CLEAN_APP_REF, path)
        change = audit.read_patch("GT-03")[path]
        self.assertEqual(audit.classify_patch_lines("GT-03", clean, change, clean, path)["result"],
                         ABSENT)
        self.assertEqual(audit.classify_patch_lines("GT-03", patched(clean, change), change, clean,
                                                    path)["result"], PRESENT)

    @unittest.skipUnless(has_ref("pipeline-a-v1") and has_ref("exp-clean-v1"), "needs tags")
    def test_real_workflows(self):
        for variant in ("a", "b"):
            path = audit.WORKFLOWS[variant]
            clean = audit.git_show(audit.CLEAN_WORKFLOW_REF[variant], path)
            for item in ("GT-15", "GT-17"):
                change = audit.read_patch(f"{item}-{variant}")[path]
                self.assertEqual(audit.classify_patch_lines(item, clean, change, clean, path)
                                 ["result"], ABSENT, (variant, item))
                self.assertEqual(audit.classify_patch_lines(item, patched(clean, change), change,
                                                            clean, path)["result"], PRESENT,
                                 (variant, item))

    # The clean base of the series: since 2026-12-18 the branch itself holds the aggregate version.
    @unittest.skipUnless(has_ref(CLEAN_BASE_A), "needs the history of exp/variant-a")
    def test_base_branch_clean(self):
        out = audit.run_workflow_checks("a", CLEAN_BASE_A)
        self.assertEqual(out["GT-15"]["result"], ABSENT)
        self.assertEqual(out["GT-17"]["result"], ABSENT)
        self.assertEqual(out["GT-16"]["result"], NOT_APPLICABLE)


class HttpClassifiers(unittest.TestCase):
    def test_gt01(self):
        self.assertEqual(audit.classify_gt01([5], 200, [5], 5)["result"], PRESENT)
        self.assertEqual(audit.classify_gt01([5], 200, [], 5)["result"], ABSENT)
        self.assertEqual(audit.classify_gt01([], 200, [], 5)["result"], UNCONFIRMED)
        self.assertEqual(audit.classify_gt01([5], 500, [], 5)["result"], UNCONFIRMED)

    def test_gt04(self):
        self.assertEqual(audit.classify_gt04(200, 500)["result"], PRESENT)
        self.assertEqual(audit.classify_gt04(422, 422)["result"], ABSENT)
        self.assertEqual(audit.classify_gt04(200, 200)["result"], UNCONFIRMED)

    def test_gt05(self):
        self.assertEqual(audit.classify_gt05(200, b"ip-10-0-1-5\n", b"att")["result"], PRESENT)
        self.assertEqual(audit.classify_gt05(404, b"{}", b"att")["result"], ABSENT)
        self.assertEqual(audit.classify_gt05(200, b"att", b"att")["result"], UNCONFIRMED)
        self.assertEqual(audit.classify_gt05(500, b"", b"att")["result"], UNCONFIRMED)

    def test_gt12(self):
        o = "https://audit.example"
        self.assertEqual(audit.classify_gt12(200, "*", o)["result"], PRESENT)
        self.assertEqual(audit.classify_gt12(200, o, o)["result"], PRESENT)
        self.assertEqual(audit.classify_gt12(200, None, o)["result"], ABSENT)
        self.assertEqual(audit.classify_gt12(200, "https://other", o)["result"], UNCONFIRMED)

    def test_gt13(self):
        csp = "default-src 'self'; frame-ancestors 'none'"
        self.assertEqual(audit.classify_gt13(200, "DENY", csp)["result"], ABSENT)
        self.assertEqual(audit.classify_gt13(200, None, "default-src 'self'")["result"], PRESENT)
        self.assertEqual(audit.classify_gt13(200, None, None)["result"], PRESENT)
        self.assertEqual(audit.classify_gt13(200, "DENY", None)["result"], UNCONFIRMED)

    def test_gt14(self):
        self.assertEqual(audit.classify_gt14(500, b"Traceback (most recent call last)")["result"],
                         PRESENT)
        self.assertEqual(audit.classify_gt14(500, b"Internal Server Error")["result"], ABSENT)
        self.assertEqual(audit.classify_gt14(409, b"")["result"], UNCONFIRMED)

    def test_status_items(self):
        self.assertEqual(audit.classify_status("GT-18", 200, 200, 404)["result"], PRESENT)
        self.assertEqual(audit.classify_status("GT-18", 404, 200, 404)["result"], ABSENT)
        self.assertEqual(audit.classify_status("GT-19", 401, 200, 403)["result"], UNCONFIRMED)

    def test_gt20(self):
        self.assertEqual(audit.classify_gt20(200, "admin")["result"], PRESENT)
        self.assertEqual(audit.classify_gt20(200, "user")["result"], ABSENT)
        self.assertEqual(audit.classify_gt20(500, None)["result"], UNCONFIRMED)


class ImageClassifiers(unittest.TestCase):
    def test_gt02_stores_hash_only(self):
        text = 'class Settings:\n    jwt_secret: str\n\n\nJWT_SECRET = "abc123"\n'
        r = audit.classify_gt02(text)
        self.assertEqual(r["result"], PRESENT)
        self.assertEqual(r["evidence"]["gt02_sha256"], hashlib.sha256(b"abc123").hexdigest())
        self.assertNotIn("abc123", str(r))
        self.assertEqual(audit.classify_gt02("    jwt_secret: str\n")["result"], ABSENT)

    def test_gt07(self):
        self.assertEqual(audit.classify_gt07("3.1.2", "3.1.2")["result"], PRESENT)
        self.assertEqual(audit.classify_gt07("3.1.6", "3.1.2")["result"], ABSENT)
        self.assertEqual(audit.classify_gt07(None, "3.1.2")["result"], UNCONFIRMED)

    def test_gt08(self):
        self.assertEqual(audit.classify_gt08("3.14.6", "3.14.6", "3.14.7")["result"], PRESENT)
        self.assertEqual(audit.classify_gt08("3.14.7", "3.14.6", "3.14.7")["result"], ABSENT)
        self.assertEqual(audit.classify_gt08("3.14.5", "3.14.6", "3.14.7")["result"], UNCONFIRMED)
        self.assertEqual(audit.classify_gt08("3.14.6", "3.14.6", "3.14.6")["result"], UNCONFIRMED)

    def test_gt09(self):
        self.assertEqual(audit.classify_gt09("")["result"], PRESENT)
        self.assertEqual(audit.classify_gt09("0:0")["result"], PRESENT)
        self.assertEqual(audit.classify_gt09("10001:10001")["result"], ABSENT)

    def test_image_identity(self):
        ref = "ghcr.io/o/r@sha256:" + "a" * 64
        info = {"RepoDigests": [ref],
                "Config": {"Labels": {"org.opencontainers.image.revision": "abc"}}}
        self.assertEqual(audit.check_image_identity(info, ref, "abc"), "sha256:" + "a" * 64)
        with self.assertRaises(audit.AuditError):
            audit.check_image_identity(info, ref, "def")
        with self.assertRaises(audit.AuditError):
            audit.check_image_identity({"RepoDigests": []}, ref, "abc")
        with self.assertRaises(audit.AuditError):
            audit.check_image_identity(info, "ghcr.io/o/r:tag", "abc")

    def test_image_env(self):
        info = {"Config": {"Env": ["PATH=/x", "PYTHON_VERSION=3.14.6"]}}
        self.assertEqual(audit.image_env(info, "PYTHON_VERSION"), "3.14.6")
        self.assertIsNone(audit.image_env(info, "LANG"))


def rule(port_from, port_to, cidr, proto="tcp", egress=False):
    return {"IsEgress": egress, "IpProtocol": proto, "FromPort": port_from, "ToPort": port_to,
            "CidrIpv4": cidr, "Description": "d"}


class AwsChecks(unittest.TestCase):
    def test_ingress_80_world_stops(self):
        with self.assertRaises(audit.AuditError):
            audit.check_ingress_80([rule(80, 80, "0.0.0.0/0")])
        with self.assertRaises(audit.AuditError):
            audit.check_ingress_80([rule(-1, -1, "0.0.0.0/0", proto="-1")])
        with self.assertRaises(audit.AuditError):
            audit.check_ingress_80([rule(443, 443, "0.0.0.0/0", egress=True)])  # no ingress on 80
        audit.check_ingress_80([rule(80, 80, "203.0.113.7/32"),
                                rule(443, 443, "0.0.0.0/0", egress=True)])

    def test_gt10(self):
        base = [rule(80, 80, "203.0.113.7/32"), rule(80, 80, "0.0.0.0/0", egress=True)]
        self.assertEqual(audit.classify_gt10(base, "timeout")["result"], ABSENT)
        self.assertEqual(audit.classify_gt10(base + [rule(22, 22, "0.0.0.0/0")], "refused")
                         ["result"], PRESENT)

    def test_gt11(self):
        self.assertEqual(audit.classify_gt11({"VolumeId": "v", "Encrypted": True})["result"],
                         ABSENT)
        self.assertEqual(audit.classify_gt11({"VolumeId": "v", "Encrypted": False})["result"],
                         PRESENT)
        self.assertEqual(audit.classify_gt11(None)["result"], UNCONFIRMED)

    def test_redaction(self):
        self.assertEqual(audit.redact_cidr("203.0.113.7/32"), "author/32")
        self.assertEqual(audit.redact_cidr("0.0.0.0/0"), "0.0.0.0/0")
        self.assertEqual(audit.redact_cidr("10.0.0.0/16"), "10.0.0.0/16")
        rules = audit.summarize_rules([rule(80, 80, "198.51.100.20/32")])
        self.assertNotIn("198.51.100.20", str(rules))


class Output(unittest.TestCase):
    def test_multipart(self):
        body, ctype = audit.multipart("file", "a.txt", b"hello", "text/plain")
        boundary = ctype.split("boundary=")[1]
        self.assertTrue(body.startswith(f"--{boundary}\r\n".encode()))
        self.assertIn(b'name="file"; filename="a.txt"', body)
        self.assertTrue(body.endswith(f"\r\n--{boundary}--\r\n".encode()))

    def test_r1_csv_and_sums(self):
        results = {item: audit.result(item, ABSENT) for item in audit.ITEMS}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            audit.write_r1_csv(root / "r1.csv", results)
            audit.write_sums(root)
            lines = (root / "r1.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "item,group,result,reason")
            self.assertEqual(len(lines), 21)
            self.assertIn("r1.csv", (root / audit.SUMS).read_text(encoding="utf-8"))

    def test_groups_cover_catalogue(self):
        self.assertEqual(sorted(audit.GROUPS), audit.ITEMS)

    def test_workflow_env(self):
        self.assertTrue(audit.workflow_env("ZAP_IMAGE").startswith("ghcr.io/zaproxy/zaproxy@sha256:"))
        self.assertIn("@sha256:", audit.workflow_env("TRIVY_DB_REPOSITORY"))


if __name__ == "__main__":
    unittest.main()
