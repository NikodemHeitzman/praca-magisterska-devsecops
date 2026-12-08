"""Tests for experiment/scripts/run_timing_series.py (no network, no git).

Run: uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests
"""

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import collect_timings
import run_timing_series as rts


class FakeBackend:
    """Remote branches, runs and the instance's /version, all in memory.

    conclusions: per pushed commit (in push order), the conclusion of its run; None = no run.
    """

    def __init__(self, conclusions=None, busy=0, deploy_lag=0):
        self.tips = {"exp/variant-a": ("a0", "treeA"), "exp/variant-b": ("b0", "treeB")}
        self.conclusions = list(conclusions or [])
        self.busy = busy              # active_runs() reports a run this many times
        self.deploy_lag = deploy_lag  # /version reports the old revision this many times
        self.pushes, self.prs, self.runs, self.by_sha = [], {}, {}, {}
        self.deployed = None
        self.n = 0

    def remote_tip(self, branch):
        return self.tips.get(branch)

    def empty_commit(self, parent, tree, message):
        self.n += 1
        return f"{self.n:040x}"

    def push(self, sha, branch):
        parent = self.tips.get(branch)
        self.tips[branch] = (sha, parent[1] if parent else self._tree_of_base(branch))
        self.pushes.append((sha, branch))
        conclusion = self.conclusions.pop(0) if self.conclusions else "success"
        if conclusion is not None:
            run_id = 1000 + len(self.pushes)
            self.runs[run_id] = {"id": run_id, "status": "completed", "conclusion": conclusion}
            self.by_sha[sha] = run_id
        if branch.startswith("exp/variant-"):
            self._deploy_sha = sha

    def _tree_of_base(self, branch):
        return "treeA" if branch.endswith("-a") else "treeB"

    def open_pr(self, base, head):
        if head in self.prs:
            return self.prs[head], False
        self.prs[head] = 70 + len(self.prs)
        return self.prs[head], True

    def active_runs(self):
        if self.busy:
            self.busy -= 1
            return [{"id": 1}]
        return []

    def runs_for(self, workflow, sha, event):
        rid = self.by_sha.get(sha)
        return [self.runs[rid] | {"workflow": workflow, "event": event}] if rid else []

    def run(self, run_id):
        return self.runs[run_id]

    def deployed_revision(self, url):
        if self.deploy_lag:
            self.deploy_lag -= 1
            return "old"
        return getattr(self, "_deploy_sha", None)


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def args_for(out, *extra):
    return rts.parse_args(["--series", "t1", "--out", str(out), "--poll", "1", *extra])


def run(be, args):
    clock = Clock()
    with contextlib.redirect_stdout(io.StringIO()):
        return rts.run_series(be, args, sleep=clock.sleep, clock=clock)


def manifest(out):
    with open(out / "manifest.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class PlanTest(unittest.TestCase):
    def test_interleaved_with_warmups_first(self):
        plan = rts.build_plan(["A", "B"], "pr", 2, 1)
        self.assertEqual(plan, [("A", "pr", "warmup", 0), ("B", "pr", "warmup", 0),
                                ("A", "pr", "measure", 1), ("B", "pr", "measure", 1),
                                ("A", "pr", "measure", 2), ("B", "pr", "measure", 2)])

    def test_order_follows_variants_and_no_warmup(self):
        self.assertEqual(rts.build_plan(["B", "A"], "pr", 1, 0),
                         [("B", "pr", "measure", 1), ("A", "pr", "measure", 1)])


class ArgsTest(unittest.TestCase):
    def check_error(self, *argv):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            rts.parse_args(["--series", "t1", *argv])

    def test_main_needs_one_variant_and_version_url(self):
        self.check_error("--trigger", "main", "--variants", "A", "B", "--version-url", "http://x")
        self.check_error("--trigger", "main", "--variants", "A")

    def test_version_url_only_for_main(self):
        self.check_error("--trigger", "pr", "--variants", "A", "--version-url", "http://x")

    def test_duplicate_variant(self):
        self.check_error("--trigger", "pr", "--variants", "A", "A")

    def test_default_out(self):
        a = rts.parse_args(["--series", "t1", "--trigger", "pr", "--variants", "A", "B"])
        self.assertEqual(a.out, Path("experiment/data/t1"))


class SeriesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pr_series_writes_manifest_readable_by_collect_timings(self):
        be = FakeBackend()
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "B", "--runs", "2")
        self.assertEqual(run(be, args), 0)
        rows = manifest(self.out)
        self.assertEqual([(r["variant"], r["role"], r["seq"]) for r in rows],
                         [("A", "warmup", "0"), ("B", "warmup", "0"), ("A", "measure", "1"),
                          ("B", "measure", "1"), ("A", "measure", "2"), ("B", "measure", "2")])
        self.assertEqual(len(collect_timings.read_manifest(self.out / "manifest.csv")), 6)
        # measurement branches, one pull request each, never the base branches
        self.assertEqual({b for _, b in be.pushes}, {"exp/timing-t1-a", "exp/timing-t1-b"})
        self.assertEqual(len(be.prs), 2)
        # every commit keeps the tree of the base branch
        log = rts.read_log(self.out / "series.jsonl")
        trees = {r["variant"]: r["tree"] for r in log if r["event"] == "pushed"}
        self.assertEqual(trees, {"A": "treeA", "B": "treeB"})

    def test_failed_run_stops_and_needs_retry(self):
        be = FakeBackend(conclusions=["success", "failure"])
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "B", "--runs", "1")
        with self.assertRaisesRegex(rts.SeriesError, "ended with failure"):
            run(be, args)
        self.assertEqual(len(manifest(self.out)), 1)
        with self.assertRaisesRegex(rts.SeriesError, "--retry"):
            run(be, args)
        self.assertEqual(len(be.pushes), 2)  # nothing pushed without --retry
        retry = args_for(self.out, "--trigger", "pr", "--variants", "A", "B", "--runs", "1",
                         "--retry")
        run(be, retry)
        self.assertEqual([(r["variant"], r["role"]) for r in manifest(self.out)],
                         [("A", "warmup"), ("B", "warmup"), ("A", "measure"), ("B", "measure")])
        finished = [r for r in rts.read_log(self.out / "series.jsonl") if r["event"] == "finished"]
        self.assertEqual([r["outcome"] for r in finished], ["ok", "failed", "ok", "ok", "ok"])

    def test_commit_without_run_stops(self):
        be = FakeBackend(conclusions=[None])
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "--runs", "1",
                        "--find-timeout", "5")
        with self.assertRaisesRegex(rts.SeriesError, "no pull_request run"):
            run(be, args)
        self.assertFalse((self.out / "manifest.csv").exists())

    def test_waits_while_other_runs_are_active(self):
        be = FakeBackend(busy=3)
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "--runs", "1",
                        "--warmup", "0")
        run(be, args)
        self.assertEqual(len(manifest(self.out)), 1)

    def test_busy_timeout_stops_before_push(self):
        be = FakeBackend(busy=100)
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "--runs", "1",
                        "--busy-timeout", "10")
        with self.assertRaisesRegex(rts.SeriesError, "one run at a time"):
            run(be, args)
        self.assertEqual(be.pushes, [])

    def test_main_waits_for_deployment(self):
        be = FakeBackend(deploy_lag=4)
        args = args_for(self.out, "--trigger", "main", "--variants", "B", "--runs", "1",
                        "--version-url", "http://instance/version")
        run(be, args)
        self.assertEqual({b for _, b in be.pushes}, {"exp/variant-b"})
        self.assertEqual(be.prs, {})
        finished = [r for r in rts.read_log(self.out / "series.jsonl") if r["event"] == "finished"]
        self.assertTrue(all(r["deployed_at"] for r in finished))

    def test_main_deploy_timeout_stops(self):
        be = FakeBackend(deploy_lag=1000)
        args = args_for(self.out, "--trigger", "main", "--variants", "A", "--runs", "1",
                        "--version-url", "http://instance/version", "--deploy-timeout", "5")
        with self.assertRaisesRegex(rts.SeriesError, "did not report revision"):
            run(be, args)
        self.assertFalse((self.out / "manifest.csv").exists())

    def test_resume_follows_pushed_commit_instead_of_pushing(self):
        be = FakeBackend()
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "--runs", "1",
                        "--warmup", "0")
        # interrupted right after the push: only the "pushed" record exists
        with contextlib.redirect_stdout(io.StringIO()):
            pushed = rts.push_slot(be, ("A", "pr", "measure", 1), "t1", self.out,
                                   Clock().sleep, Clock(), 10, 1)
        self.assertEqual(len(be.pushes), 1)
        run(be, args)
        self.assertEqual(len(be.pushes), 1)
        self.assertEqual(manifest(self.out)[0]["run_id"], str(be.by_sha[pushed["head_sha"]]))

    def test_dry_run_pushes_nothing(self):
        be = FakeBackend()
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "B", "--dry-run")
        run(be, args)
        self.assertEqual(be.pushes, [])

    def test_ambiguous_runs_stop(self):
        be = FakeBackend()
        be.runs_for = lambda wf, sha, ev: [{"id": 1}, {"id": 2}]
        args = args_for(self.out, "--trigger", "pr", "--variants", "A", "--runs", "1")
        with self.assertRaisesRegex(rts.SeriesError, "2 runs of baseline-ci.yml"):
            run(be, args)


class LogTest(unittest.TestCase):
    def test_two_pending_pushes_are_an_error(self):
        log = [{"event": "pushed", "head_sha": "x"}, {"event": "pushed", "head_sha": "y"}]
        with self.assertRaises(rts.SeriesError):
            rts.pending_push(log)

    def test_log_is_json_lines(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "series.jsonl"
            rts.append_log(p, {"event": "pushed", "head_sha": "x"})
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["head_sha"], "x")


if __name__ == "__main__":
    unittest.main()
