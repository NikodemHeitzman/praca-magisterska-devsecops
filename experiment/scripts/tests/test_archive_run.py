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


class ExtractTest(unittest.TestCase):
    def test_extract_and_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive_run.extract(make_zip({"a.json": "{}", "sub/b.txt": "b"}), root / "art")
            (root / "archive.json").write_text("{}")
            hashes = archive_run.file_hashes(root)
            self.assertEqual(sorted(hashes), ["art/a.json", "art/sub/b.txt"])
            self.assertEqual(hashes["art/sub/b.txt"], hashlib.sha256(b"b").hexdigest())

    def test_rejects_path_outside_target(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(archive_run.ArchiveError):
            archive_run.extract(make_zip({"../evil.txt": "x"}), Path(tmp) / "art")


if __name__ == "__main__":
    unittest.main()
