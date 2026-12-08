"""Trigger the runs of the timing series one at a time (experiment/PROTOCOL.md, 2.2 and 2.3).

Each run is triggered by a new empty commit (same tree as its parent), built with
`git commit-tree` from the remote branch tip, so the working tree and the checked-out branch
are never touched:
  pr    the commit goes to the measurement branch exp/timing-<series>-<v>; the first one creates
        the branch and opens a pull request into the variant's base branch (event pull_request),
        the next ones update it (synchronize). The pull request is never merged.
  main  the commit goes straight to the variant's base branch (event push, with deployment).
        The rulesets of the base branches require a pull request, so this works only with the
        admin bypass of the author's account (PROTOCOL 2.2). The deploy agent follows one branch,
        so a main series covers one variant (PROTOCOL 2.4); --version-url is required and the
        next commit waits until /version on the instance reports the new revision.

Rules (PROTOCOL 2.2, pilot E09-01):
  1. the run of a commit is looked up by its head_sha and event, never by branch name;
  2. one run at a time: nothing is pushed while any workflow run of the repository is not
     completed; in pr mode the variants are interleaved: warmup A, warmup B, A1, B1, A2, B2...;
  3. every successful run is appended to OUT/manifest.csv, the input of collect_timings.py
     (role warmup for seq 0, measure for 1..N);
  4. a run that ends other than success, a commit without a run, or a deployment that is not
     confirmed stops the series (PROTOCOL 2.3, rule 5); the author decides what happened.

Every step is also appended to OUT/series.jsonl ("pushed", then "finished"). A rerun with the
same arguments resumes: slots already in the manifest are skipped, and a commit that was pushed
but not finished (the script was interrupted) is followed up instead of pushing a new one.
A failed run is not retried automatically: rerun with --retry to push a new commit for the slot.

Usage:
  python experiment/scripts/run_timing_series.py --series NAME --trigger pr --variants A B
         [--runs 20] [--warmup 1] [--dry-run]
  python experiment/scripts/run_timing_series.py --series NAME --trigger main --variants A \\
         --version-url http://<instance>/version [--runs 20] [--warmup 1] [--dry-run]

Token: GH_TOKEN or GITHUB_TOKEN, otherwise `gh auth token`. Pushes use the git credentials of
the local repository; pull requests are opened with `gh`. Standard library only.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect_timings import (
    API,
    DEFAULT_REPO,
    MANIFEST_FIELDS,
    TRIGGERS,
    CollectError,
    get_token,
    http_get,
)

BASE_BRANCHES = {"A": "exp/variant-a", "B": "exp/variant-b"}  # ADR-0062
WORKFLOWS = {"A": "baseline-ci.yml", "B": "devsecops-ci.yml"}
SERIES_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
PR_URL_RE = re.compile(r"/pull/(\d+)\b")
LOG = "series.jsonl"
MANIFEST = "manifest.csv"


class SeriesError(Exception):
    """The series cannot continue; the message says why."""


def now():
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- plan


def build_plan(variants, trigger, runs, warmup):
    """Ordered slots (variant, trigger, role, seq): warmups (seq 0) first, then the measured
    runs (seq 1..runs), the variants interleaved in the given order."""
    plan = [(v, trigger, "warmup", 0) for v in variants] if warmup else []
    for seq in range(1, runs + 1):
        plan += [(v, trigger, "measure", seq) for v in variants]
    return plan


def slot_key(row):
    return (row["variant"], row["trigger"], row["role"], int(row["seq"]))


def read_manifest_rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != MANIFEST_FIELDS:
            raise SeriesError(f"{path}: header must be {','.join(MANIFEST_FIELDS)}")
        return list(reader)


def append_manifest(path, row):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow({k: row[k] for k in MANIFEST_FIELDS})


def read_log(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_log(path, record):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def pending_push(log):
    """The last 'pushed' record without a matching 'finished' one, or None."""
    finished = {r["head_sha"] for r in log if r["event"] == "finished"}
    pushed = [r for r in log if r["event"] == "pushed" and r["head_sha"] not in finished]
    if len(pushed) > 1:
        raise SeriesError(f"{len(pushed)} pushed commits without a result in {LOG}; "
                          "settle them by hand before resuming")
    return pushed[0] if pushed else None


def failed_slot(log, key):
    """The last 'finished' record of the slot, if it did not succeed."""
    done = [r for r in log if r["event"] == "finished" and slot_key(r) == key]
    return done[-1] if done and done[-1]["outcome"] != "ok" else None


# ---------------------------------------------------------------- git and gh


def run_cmd(args, cwd=None):
    proc = subprocess.run(args, capture_output=True, text=True, cwd=cwd)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip() or f"exit code {proc.returncode}"
        raise SeriesError(f"{' '.join(args)}: {detail}")
    return proc.stdout.strip()


class Backend:
    """Everything that touches git, gh, the GitHub API or the instance; tests replace it."""

    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def api(self, path):
        return json.loads(http_get(f"{API}/repos/{self.repo}/{path}", self.token))

    def remote_tip(self, branch):
        """(commit, tree) of the branch on origin, or None if it does not exist."""
        if not run_cmd(["git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}"]):
            return None
        run_cmd(["git", "fetch", "--quiet", "--no-tags", "origin", f"refs/heads/{branch}"])
        commit = run_cmd(["git", "rev-parse", "FETCH_HEAD^{commit}"])
        return commit, run_cmd(["git", "rev-parse", "FETCH_HEAD^{tree}"])

    def empty_commit(self, parent, tree, message):
        return run_cmd(["git", "commit-tree", tree, "-p", parent, "-m", message])

    def push(self, sha, branch):
        run_cmd(["git", "push", "--quiet", "origin", f"{sha}:refs/heads/{branch}"])

    def open_pr(self, base, head):
        out = run_cmd(["gh", "pr", "list", "--repo", self.repo, "--base", base, "--head", head,
                       "--state", "open", "--json", "number", "--jq", ".[].number"])
        if out:
            return int(out.splitlines()[0]), False
        out = run_cmd(["gh", "pr", "create", "--repo", self.repo, "--base", base, "--head", head,
                       "--title", f"exp: timing series measurement branch {head}",
                       "--body", "Empty commits of the timing series (experiment/PROTOCOL.md, "
                                 "2.2). Do not merge: close after the series."])
        m = PR_URL_RE.search(out)
        if not m:
            raise SeriesError(f"cannot read the pull request number from gh: {out!r}")
        return int(m.group(1)), True

    def active_runs(self):
        runs = self.api("actions/runs?per_page=50")["workflow_runs"]
        return [r for r in runs if r["status"] != "completed"]

    def runs_for(self, workflow, sha, event):
        q = urllib.parse.urlencode({"head_sha": sha, "event": event, "per_page": 10})
        return self.api(f"actions/workflows/{workflow}/runs?{q}")["workflow_runs"]

    def run(self, run_id):
        return self.api(f"actions/runs/{run_id}")

    def deployed_revision(self, url):
        """Revision reported by /version on the instance (no token is sent there)."""
        req = urllib.request.Request(url, headers={"User-Agent": "run-timing-series"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read()).get("revision")
        except (urllib.error.URLError, OSError, ValueError):
            return None


# ---------------------------------------------------------------- one run


def wait_until(check, timeout, interval, sleep, clock):
    """Call check() until it returns something truthy or the timeout passes; return the value."""
    deadline = clock() + timeout
    while True:
        value = check()
        if value:
            return value
        if clock() >= deadline:
            return None
        sleep(interval)


def push_slot(be, slot, series, out, sleep, clock, busy_timeout, poll):
    variant, trigger, role, seq = slot
    base = BASE_BRANCHES[variant]
    branch = f"exp/timing-{series}-{variant.lower()}" if trigger == "pr" else base

    def idle():
        return not be.active_runs()
    if not wait_until(idle, busy_timeout, poll, sleep, clock):
        raise SeriesError(f"other workflow runs still not completed after {busy_timeout}s; "
                          "one run at a time (PROTOCOL 2.3, rule 1)")

    tip = be.remote_tip(branch)
    if tip is None:
        if trigger != "pr":
            raise SeriesError(f"branch {branch} does not exist on origin")
        tip = be.remote_tip(base)
        if tip is None:
            raise SeriesError(f"base branch {base} does not exist on origin")
    parent, tree = tip
    message = f"exp: timing series {series}, {variant} {trigger} {role} {seq}"
    sha = be.empty_commit(parent, tree, message)
    be.push(sha, branch)
    pr = None
    if trigger == "pr":
        pr, _ = be.open_pr(base, branch)
    record = {"event": "pushed", "at": now(), "variant": variant, "trigger": trigger,
              "role": role, "seq": seq, "branch": branch, "parent_sha": parent, "tree": tree,
              "head_sha": sha, "pr": pr}
    append_log(out / LOG, record)
    print(f"[{variant} {trigger} {role} {seq}] pushed {sha[:12]} to {branch}"
          + (f" (PR #{pr})" if pr else ""))
    return record


def follow(be, pushed, out, version_url, sleep, clock, find_timeout, run_timeout,
           deploy_timeout, poll):
    """Wait for the run of a pushed commit (and its deployment); append 'finished'."""
    v, trigger, sha = pushed["variant"], pushed["trigger"], pushed["head_sha"]
    result = {k: pushed[k] for k in ("variant", "trigger", "role", "seq", "branch", "head_sha")}
    result.update(event="finished", run_id=None, conclusion=None, deployed_at=None)

    def stop(outcome, why):
        result.update(outcome=outcome, at=now(), reason=why)
        append_log(out / LOG, result)
        raise SeriesError(f"[{v} {trigger} {pushed['role']} {pushed['seq']}] {why}; series stopped")

    def found():
        runs = be.runs_for(WORKFLOWS[v], sha, TRIGGERS[trigger])
        if len(runs) > 1:
            stop("ambiguous", f"{len(runs)} runs of {WORKFLOWS[v]} for {sha[:12]}")
        return runs[0] if runs else None
    run = wait_until(found, find_timeout, poll, sleep, clock)
    if run is None:
        stop("no_run", f"no {TRIGGERS[trigger]} run of {WORKFLOWS[v]} for {sha[:12]} "
                       f"within {find_timeout}s")
    result["run_id"] = run["id"]
    print(f"    run {run['id']} {run.get('html_url', '')}")

    def completed():
        r = be.run(run["id"])
        return r if r["status"] == "completed" else None
    run = wait_until(completed, run_timeout, poll, sleep, clock)
    if run is None:
        stop("timeout", f"run {result['run_id']} not completed within {run_timeout}s")
    result["conclusion"] = run["conclusion"]
    if run["conclusion"] != "success":
        stop("failed", f"run {run['id']} ended with {run['conclusion']}")

    if trigger == "main":
        def deployed():
            return be.deployed_revision(version_url) == sha
        if not wait_until(deployed, deploy_timeout, poll, sleep, clock):
            stop("deploy_timeout", f"{version_url} did not report revision {sha[:12]} "
                                   f"within {deploy_timeout}s")
        result["deployed_at"] = now()

    result.update(outcome="ok", at=now())
    append_log(out / LOG, result)
    append_manifest(out / MANIFEST, {"run_id": run["id"], "variant": v, "trigger": trigger,
                                     "seq": pushed["seq"], "role": pushed["role"]})
    print(f"    {run['conclusion']}" + (f", deployed {result['deployed_at']}"
                                        if result["deployed_at"] else ""))
    return result


# ---------------------------------------------------------------- series


def run_series(be, args, sleep=time.sleep, clock=time.monotonic):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    plan = build_plan(args.variants, args.trigger, args.runs, args.warmup)
    done = {slot_key(r) for r in read_manifest_rows(out / MANIFEST)}
    log = read_log(out / LOG)
    todo = [s for s in plan if s not in done]
    timeouts = dict(find_timeout=args.find_timeout, run_timeout=args.run_timeout,
                    deploy_timeout=args.deploy_timeout, poll=args.poll)

    print(f"series {args.series}: {len(plan)} slot(s), {len(plan) - len(todo)} done, "
          f"{len(todo)} to go")
    if args.dry_run:
        for s in todo:
            print("  would push", *s)
        return 0

    pending = pending_push(log)
    if pending:
        key = slot_key(pending)
        if not todo or key != todo[0]:
            raise SeriesError(f"pushed commit {pending['head_sha'][:12]} without a result is for "
                              f"slot {key}, but the next slot is {todo[0] if todo else None}")
        print(f"resuming {pending['head_sha'][:12]} pushed at {pending['at']}")
        follow(be, pending, out, args.version_url, sleep, clock, **timeouts)
        todo = todo[1:]

    for slot in todo:
        failed = failed_slot(read_log(out / LOG), slot)
        if failed and not args.retry:
            raise SeriesError(f"slot {slot} failed before ({failed['outcome']}, run "
                              f"{failed['run_id']}); rerun with --retry after checking why")
        pushed = push_slot(be, slot, args.series, out, sleep, clock, args.busy_timeout,
                           args.poll)
        follow(be, pushed, out, args.version_url, sleep, clock, **timeouts)
    print(f"series {args.series}: all {len(plan)} slot(s) done; next: "
          f"collect_timings.py {out / MANIFEST}")
    return 0


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--series", required=True, help="series name, also the data directory")
    p.add_argument("--trigger", required=True, choices=sorted(TRIGGERS))
    p.add_argument("--variants", required=True, nargs="+", choices=sorted(BASE_BRANCHES),
                   help="order of interleaving, e.g. A B")
    p.add_argument("--runs", type=int, default=20, help="measured runs per variant (default 20)")
    p.add_argument("--warmup", type=int, default=1, choices=[0, 1],
                   help="warm-up runs per variant (default 1)")
    p.add_argument("--version-url", help="http://<instance>/version; required for --trigger main")
    p.add_argument("--out", type=Path, help="default: experiment/data/<series>")
    p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--retry", action="store_true",
                   help="push a new commit for a slot whose last run failed")
    p.add_argument("--dry-run", action="store_true", help="print the remaining slots only")
    p.add_argument("--poll", type=int, default=15, help="seconds between API checks")
    p.add_argument("--busy-timeout", type=int, default=1800)
    p.add_argument("--find-timeout", type=int, default=300)
    p.add_argument("--run-timeout", type=int, default=5400)
    p.add_argument("--deploy-timeout", type=int, default=1200)
    args = p.parse_args(argv)

    if not SERIES_RE.match(args.series):
        p.error("--series: letters, digits, '.', '_', '-' (max 64), first a letter or digit")
    if len(set(args.variants)) != len(args.variants):
        p.error("--variants: each variant once")
    if args.runs < 1:
        p.error("--runs must be at least 1")
    if args.trigger == "main":
        if len(args.variants) != 1:
            p.error("--trigger main: one variant per series, the instance follows one branch "
                    "(PROTOCOL 2.4)")
        if not args.version_url:
            p.error("--trigger main needs --version-url (the next run waits for the deployment)")
    elif args.version_url:
        p.error("--version-url is only for --trigger main")
    args.out = args.out or Path("experiment/data") / args.series
    return args


def main(argv=None):
    args = parse_args(argv)
    try:
        be = Backend(args.repo, None if args.dry_run else get_token())
        return run_series(be, args)
    except (SeriesError, CollectError) as e:
        print(f"run_timing_series: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nrun_timing_series: interrupted; rerun with the same arguments to resume",
              file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
