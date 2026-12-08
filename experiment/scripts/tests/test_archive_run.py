"""Tests for experiment/scripts/archive_run.py (no network).

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import hashlib
import io
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import archive_run


def make_zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


def artifact(name, expired=False):
    return {"name": name, "id": 1, "size_in_bytes": 10, "expired": expired}


class SelectTest(unittest.TestCase):
    def test_skip_and_expired(self):
        take, left = archive_run.select_artifacts(
            [artifact("sbom"), artifact("image-archive"), artifact("dast-reports", expired=True)],
            {"image-archive"},
        )
        self.assertEqual([a["name"] for a in take], ["sbom"])
        self.assertEqual([(a["name"], r) for a, r in left],
                         [("dast-reports", "expired"), ("image-archive", "skipped")])

    def test_default_skip(self):
        self.assertEqual(archive_run.DEFAULT_SKIP, ["image-archive"])


class DigestTest(unittest.TestCase):
    def test_match_and_mismatch(self):
        data = b"zip bytes"
        good = "sha256:" + hashlib.sha256(data).hexdigest()
        self.assertTrue(archive_run.zip_digest_matches(data, good))
        self.assertFalse(archive_run.zip_digest_matches(data, "sha256:" + "0" * 64))

    def test_no_digest(self):
        self.assertIsNone(archive_run.zip_digest_matches(b"x", None))
        self.assertIsNone(archive_run.zip_digest_matches(b"x", "md5:abc"))


class ZipTest(unittest.TestCase):
    def test_valid_zip(self):
        archive_run.check_zip(make_zip({"a.json": "{}"}), "test")

    def test_not_a_zip(self):
        with self.assertRaises(archive_run.ArchiveError):
            archive_run.check_zip(b"not a zip", "test")


class SumsTest(unittest.TestCase):
    def test_write_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "artifacts").mkdir()
            (root / "artifacts" / "sbom.zip").write_bytes(make_zip({"sbom.json": "{}"}))
            (root / "run.json").write_text("{}")
            self.assertEqual(archive_run.write_sums(root), 2)
            sums = (root / archive_run.SUMS).read_text()
            self.assertIn(f"{hashlib.sha256(b'{}').hexdigest()}  run.json", sums)
            self.assertEqual(archive_run.verify_sums(root), [])

            (root / "run.json").write_text("{ }")
            (root / "extra.txt").write_text("x")
            (root / "artifacts" / "sbom.zip").unlink()
            self.assertEqual(sorted(archive_run.verify_sums(root)),
                             ["changed: run.json", "missing: artifacts/sbom.zip",
                              "not listed: extra.txt"])


def http_error(code):
    def raise_error(url, token):
        try:
            raise urllib.error.HTTPError(url, code, "error", None, None)
        except urllib.error.HTTPError as e:
            raise archive_run.CollectError(f"GET {url}: HTTP {code}") from e
    return raise_error


class LogsTest(unittest.TestCase):
    def run_logs(self, conclusion, getter):
        with mock.patch.object(archive_run, "http_get", getter):
            return archive_run.fetch_logs("o/r", {"id": 1, "conclusion": conclusion}, "t")

    def test_startup_failure_without_logs(self):
        self.assertIsNone(self.run_logs("startup_failure", http_error(404)))

    def test_404_of_a_started_run_is_an_error(self):
        with self.assertRaises(archive_run.CollectError):
            self.run_logs("failure", http_error(404))

    def test_other_error_of_startup_failure_is_an_error(self):
        with self.assertRaises(archive_run.CollectError):
            self.run_logs("startup_failure", http_error(500))

    def test_logs_returned(self):
        self.assertEqual(self.run_logs("success", lambda url, token: b"zip"), b"zip")


if __name__ == "__main__":
    unittest.main()
