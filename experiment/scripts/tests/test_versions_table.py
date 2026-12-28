"""Tests for experiment/scripts/versions_table.py and the variant B manifest (no network; PyYAML).

The manifest is the only source of the versions (E07-13, P1), so besides checking that
docs/wersje.md is up to date, the tests check the manifest against the workflows: every pinned
action and every tool image of the variant B workflows must be listed with the same SHA or digest.

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import versions_table

REPO = versions_table.REPO
WORKFLOWS = REPO / ".github" / "workflows"
USES_RE = re.compile(r"uses:\s*([\w.-]+/[\w./-]+)@([0-9a-f]{40})")
IMAGE_RE = re.compile(r"^\s+(\w+_IMAGE):\s*(\S+)", re.MULTILINE)


def manifest_b():
    return versions_table.load(versions_table.MANIFESTS["B"])


class RenderTest(unittest.TestCase):
    def test_docs_up_to_date(self):
        self.assertEqual(versions_table.main(["--check"]), 0)

    def test_short_digest(self):
        ref = "img@sha256:" + "a" * 64
        self.assertEqual(versions_table.short_digest(ref), "img@sha256:aaaaaaaaaaaa…")
        self.assertEqual(versions_table.short_digest("plain"), "plain")

    def test_both_variants_frozen(self):
        for variant, path in versions_table.MANIFESTS.items():
            m = versions_table.load(path)
            with self.subTest(variant=variant):
                self.assertEqual(m["wariant"], variant)
                self.assertTrue(m["tag"])
                self.assertEqual(m["wersja"], m["tag"])
                self.assertTrue(m["przebieg_kontrolny"]["run_id"])


# Workflows added after the freeze that belong to no variant: the CodeQL comparison series (E09-07).
# The frozen variant B is the tag pipeline-b-v2, so its manifest does not list them.
NOT_IN_VARIANT_B = {"codeql-comparison.yml"}


def variant_b_workflows():
    return [p for p in sorted(WORKFLOWS.glob("*.yml")) if p.name not in NOT_IN_VARIANT_B]


class ManifestMatchesWorkflowsTest(unittest.TestCase):
    def test_every_pinned_action_listed_with_same_sha(self):
        listed = {a["nazwa"]: a["sha"] for a in manifest_b()["akcje"]}
        for wf in variant_b_workflows():
            for name, sha in USES_RE.findall(wf.read_text(encoding="utf-8")):
                with self.subTest(workflow=wf.name, action=name):
                    self.assertIn(name, listed)
                    self.assertEqual(listed[name], sha)

    def test_every_tool_image_listed(self):
        images = {
            t["obraz"] for t in manifest_b()["narzedzia"].values() if t.get("obraz")
        }
        text = (WORKFLOWS / "devsecops-ci.yml").read_text(encoding="utf-8")
        found = IMAGE_RE.findall(text)
        self.assertTrue(found)
        for var, ref in found:
            with self.subTest(env=var):
                self.assertIn(ref, images)

    def test_workflow_files_listed(self):
        listed = {w["plik"] for w in manifest_b()["workflow"]}
        present = {f".github/workflows/{p.name}" for p in variant_b_workflows()}
        self.assertEqual(listed, present)

    def test_comparison_workflow_uses_the_pins_of_variant_b(self):
        """Same commit per action repository (github/codeql-action/init, .../upload-sarif)."""
        def repo(name):
            return "/".join(name.split("/")[:2])

        listed = {repo(a["nazwa"]): a["sha"] for a in manifest_b()["akcje"]}
        for wf in sorted(NOT_IN_VARIANT_B):
            uses = USES_RE.findall((WORKFLOWS / wf).read_text(encoding="utf-8"))
            self.assertTrue(uses)
            for name, sha in uses:
                with self.subTest(workflow=wf, action=name):
                    self.assertEqual(listed[repo(name)], sha)


if __name__ == "__main__":
    unittest.main()
