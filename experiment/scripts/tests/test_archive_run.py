"""Tests for experiment/scripts/archive_run.py (no network).

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import hashlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
