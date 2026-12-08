"""Archive the artifacts and job logs of GitHub Actions runs into experiment/data (task E08-03).

GitHub keeps artifacts and job logs of a public repository for at most 90 days, so everything the
analysis and the audit path need is copied into the repository right after a run
(docs/adr/0059-retencja-i-archiwizacja-artefaktow.md, docs/audyt.md).

The zips are stored exactly as the API returned them (R6 in ADR-0059): the artifact zips keep
the digest the API reports, and their contents (rule sets, reports) do not trip the Gitleaks gate
of the repository, which skips binary files.

For each run ID, under OUT/<run_id>/:
  run.json                  run object, as returned by the API
  artifacts/<name>.zip      every artifact that has not expired, except --skip
                            (default: image-archive, an intermediate file of 1 day, ADR-0049)
  logs.zip                  job logs of attempt 1, as returned by the API; absent for a run with
                            conclusion startup_failure, whose logs the API does not have (HTTP 404)
  archive.json              when and what was archived: per artifact its API id, size, expiry,
                            the API digest of the zip and whether the downloaded zip matched it;
                            "logs": archived or unavailable (with the reason)
  SHA256SUMS                sha256 of every other file, in the format of `sha256sum -c`

Usage:
  python experiment/scripts/archive_run.py RUN_ID [RUN_ID ...] --out DIR [--repo OWNER/NAME]
         [--skip NAME ...] [--force]
  python experiment/scripts/archive_run.py RUN_ID [RUN_ID ...] --out DIR --verify   # no network

The run is written to OUT/.<run_id>.partial/ and moved to OUT/<run_id>/ only when complete;
a failed run leaves nothing behind. Transient network errors are retried (collect_timings.http_get).

Token: GH_TOKEN or GITHUB_TOKEN, otherwise `gh auth token`. Standard library only.
"""

import argparse
import hashlib
import io
import json
import shutil
import sys
import urllib.error
import zipfile
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect_timings import API, DEFAULT_REPO, CollectError, get_token, http_get

DEFAULT_SKIP = ["image-archive"]
SUMS = "SHA256SUMS"


class ArchiveError(Exception):
    pass


def fetch_artifacts(repo, run_id, token):
    items, page = [], 1
    while True:
        url = f"{API}/repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100&page={page}"
        data = json.loads(http_get(url, token))
        items.extend(data["artifacts"])
        if len(items) >= data["total_count"] or not data["artifacts"]:
            return items
        page += 1


def select_artifacts(artifacts, skip):
    """(to_download, not_downloaded): skipped names and expired artifacts are listed with a reason."""
    take, left = [], []
    for a in sorted(artifacts, key=lambda a: a["name"]):
        if a["name"] in skip:
            left.append((a, "skipped"))
        elif a.get("expired"):
            left.append((a, "expired"))
        else:
            take.append(a)
    return take, left


def zip_digest_matches(data, api_digest):
    """True or False when the API gives a sha256 digest of the zip, None when it gives none."""
    if not api_digest:
        return None
    algo, _, value = api_digest.partition(":")
    if algo != "sha256":
        return None
    return hashlib.sha256(data).hexdigest() == value


def check_zip(data, what):
    """The download is a readable zip with intact members (CRC of every member checked)."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            bad = zf.testzip()
    except zipfile.BadZipFile as e:
        raise ArchiveError(f"{what}: not a zip file") from e
    if bad is not None:
        raise ArchiveError(f"{what}: corrupt member {bad}")


def write_sums(root):
    lines = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}"
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.name != SUMS
    ]
    (root / SUMS).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return len(lines)


def verify_sums(root):
    """List of problems; empty when every file in SHA256SUMS exists with the same sha256."""
    problems = []
    listed = set()
    for line in (root / SUMS).read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        listed.add(name)
        path = root / name
        if not path.is_file():
            problems.append(f"missing: {name}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            problems.append(f"changed: {name}")
    for p in sorted(root.rglob("*")):
        name = p.relative_to(root).as_posix()
        if p.is_file() and p.name != SUMS and name not in listed:
            problems.append(f"not listed: {name}")
    return problems


def artifact_record(a, status, matches=None):
    return {
        "name": a["name"],
        "id": a["id"],
        "size_in_bytes": a["size_in_bytes"],
        "created_at": a.get("created_at"),
        "expires_at": a.get("expires_at"),
        "api_digest": a.get("digest"),
        "status": status,
        "zip_digest_matches": matches,
    }


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                    newline="\n")


def fetch_logs(repo, run, token):
    """Logs zip of attempt 1, or None for a startup_failure run the API has no logs for.

    A run that GitHub rejected before any job started (e.g. an action not pinned to a full SHA,
    pilot E09-01, GT-16) ends with conclusion startup_failure and the logs endpoint answers 404.
    Any other error, and a 404 for a run that did start, is still an error.
    """
    url = f"{API}/repos/{repo}/actions/runs/{run['id']}/attempts/1/logs"
    try:
        return http_get(url, token)
    except CollectError as e:
        cause = e.__cause__
        if (run.get("conclusion") == "startup_failure"
                and isinstance(cause, urllib.error.HTTPError) and cause.code == 404):
            return None
        raise


def archive_run(repo, run_id, out, skip, token, force=False):
    """Archive one run into OUT/<run_id>/ all at once: the files are written to a hidden
    OUT/.<run_id>.partial/ and moved into place only after SHA256SUMS, so a failed download
    leaves no incomplete directory (pilot E09-01), and --force keeps the old archive until the
    new one is complete."""
    dest = out / str(run_id)
    if dest.exists() and not force:
        raise ArchiveError(f"{dest} exists; use --force to archive the run again")
    partial = out / f".{run_id}.partial"
    if partial.exists():
        shutil.rmtree(partial)
    partial.mkdir(parents=True)
    try:
        manifest = build_archive(repo, run_id, partial, skip, token)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    if dest.exists():
        shutil.rmtree(dest)
    partial.rename(dest)
    return manifest


def build_archive(repo, run_id, dest, skip, token):

    run = json.loads(http_get(f"{API}/repos/{repo}/actions/runs/{run_id}", token))
    if run.get("status") != "completed":
        raise ArchiveError(f"run {run_id} is not completed (status {run.get('status')})")
    write_json(dest / "run.json", run)

    take, left = select_artifacts(fetch_artifacts(repo, run_id, token), skip)
    records = [artifact_record(a, reason) for a, reason in left]
    if take:
        (dest / "artifacts").mkdir()
    for a in take:
        data = http_get(f"{API}/repos/{repo}/actions/artifacts/{a['id']}/zip", token)
        matches = zip_digest_matches(data, a.get("digest"))
        if matches is False:
            raise ArchiveError(f"artifact {a['name']} of run {run_id}: zip digest differs from the API")
        check_zip(data, f"artifact {a['name']} of run {run_id}")
        (dest / "artifacts" / f"{a['name']}.zip").write_bytes(data)
        records.append(artifact_record(a, "archived", matches))

    logs = fetch_logs(repo, run, token)
    if logs is None:
        logs_record = {"status": "unavailable",
                       "reason": "startup_failure: the API has no logs (HTTP 404)"}
    else:
        check_zip(logs, f"logs of run {run_id}")
        (dest / "logs.zip").write_bytes(logs)
        logs_record = {"status": "archived"}

    manifest = {
        "archived_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repository": repo,
        "run_id": run["id"],
        "run_url": run["html_url"],
        "workflow_path": run.get("path"),
        "event": run.get("event"),
        "head_branch": run.get("head_branch"),
        "head_sha": run.get("head_sha"),
        "run_attempt": run.get("run_attempt"),
        "conclusion": run.get("conclusion"),
        "run_created_at": run.get("created_at"),
        "artifacts": sorted(records, key=lambda r: r["name"]),
        "logs": logs_record,
    }
    write_json(dest / "archive.json", manifest)
    manifest["files"] = write_sums(dest)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_ids", nargs="+", type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--skip", nargs="*", default=DEFAULT_SKIP,
                        help="artifact names not to archive (default: %(default)s)")
    parser.add_argument("--force", action="store_true", help="replace an existing archive of a run")
    parser.add_argument("--verify", action="store_true",
                        help="only check OUT/<run_id>/SHA256SUMS, without the network")
    args = parser.parse_args(argv)

    if args.verify:
        failed = False
        for run_id in args.run_ids:
            problems = verify_sums(args.out / str(run_id))
            failed |= bool(problems)
            print(f"{run_id}: " + ("OK" if not problems else "; ".join(problems)))
        return 1 if failed else 0

    try:
        token = get_token()
        for run_id in args.run_ids:
            m = archive_run(args.repo, run_id, args.out, set(args.skip), token, args.force)
            archived = [a["name"] for a in m["artifacts"] if a["status"] == "archived"]
            other = [f"{a['name']} ({a['status']})" for a in m["artifacts"] if a["status"] != "archived"]
            print(f"{run_id}: {len(archived)} artifact(s), {m['files']} file(s)"
                  + (f"; not archived: {', '.join(other)}" if other else ""))
    except (ArchiveError, CollectError) as e:
        print(f"archive_run: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
