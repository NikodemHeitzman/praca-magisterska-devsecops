"""Archive the artifacts and job logs of GitHub Actions runs into experiment/data (task E08-03).

GitHub keeps artifacts and job logs of a public repository for at most 90 days, so everything the
analysis and the audit path need is copied into the repository right after a run
(docs/adr/0059-retencja-i-archiwizacja-artefaktow.md, docs/audyt.md).

For each run ID, under OUT/<run_id>/:
  run.json                  run object, as returned by the API
  artifacts/<name>/...      contents of every artifact that has not expired, except --skip
                            (default: image-archive, an intermediate file of 1 day, ADR-0049)
  logs/...                  job logs of attempt 1 (the zip from the API, extracted)
  archive.json              when and what was archived: per artifact its API id, size, expiry,
                            the API digest of the zip and whether the downloaded zip matched it;
                            sha256 of every extracted file

Usage:
  python experiment/scripts/archive_run.py RUN_ID [RUN_ID ...] --out DIR [--repo OWNER/NAME]
         [--skip NAME ...] [--force]

Token: GH_TOKEN or GITHUB_TOKEN, otherwise `gh auth token`. Standard library only.
"""

import argparse
import hashlib
import io
import json
import shutil
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collect_timings import API, DEFAULT_REPO, CollectError, get_token, http_get

DEFAULT_SKIP = ["image-archive"]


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


def extract(data, dest):
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for member in zf.infolist():
            target = (dest / member.filename).resolve()
            if not target.is_relative_to(dest.resolve()):
                raise ArchiveError(f"zip entry outside the target directory: {member.filename}")
        zf.extractall(dest)


def file_hashes(root):
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.name != "archive.json"
    }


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


def archive_run(repo, run_id, out, skip, token, force=False):
    dest = out / str(run_id)
    if dest.exists():
        if not force:
            raise ArchiveError(f"{dest} exists; use --force to archive the run again")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)

    run = json.loads(http_get(f"{API}/repos/{repo}/actions/runs/{run_id}", token))
    if run.get("status") != "completed":
        raise ArchiveError(f"run {run_id} is not completed (status {run.get('status')})")
    (dest / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")

    take, left = select_artifacts(fetch_artifacts(repo, run_id, token), skip)
    records = [artifact_record(a, reason) for a, reason in left]
    for a in take:
        data = http_get(f"{API}/repos/{repo}/actions/artifacts/{a['id']}/zip", token)
        matches = zip_digest_matches(data, a.get("digest"))
        if matches is False:
            raise ArchiveError(f"artifact {a['name']} of run {run_id}: zip digest differs from the API")
        extract(data, dest / "artifacts" / a["name"])
        records.append(artifact_record(a, "archived", matches))

    logs = http_get(f"{API}/repos/{repo}/actions/runs/{run_id}/attempts/1/logs", token)
    extract(logs, dest / "logs")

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
        "files": file_hashes(dest),
    }
    (dest / "archive.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_ids", nargs="+", type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--skip", nargs="*", default=DEFAULT_SKIP,
                        help="artifact names not to archive (default: %(default)s)")
    parser.add_argument("--force", action="store_true", help="replace an existing archive of a run")
    args = parser.parse_args(argv)

    try:
        token = get_token()
        for run_id in args.run_ids:
            m = archive_run(args.repo, run_id, args.out, set(args.skip), token, args.force)
            archived = [a["name"] for a in m["artifacts"] if a["status"] == "archived"]
            other = [f"{a['name']} ({a['status']})" for a in m["artifacts"] if a["status"] != "archived"]
            print(f"{run_id}: {len(archived)} artifact(s), {len(m['files'])} file(s)"
                  + (f"; not archived: {', '.join(other)}" if other else ""))
    except (ArchiveError, CollectError) as e:
        print(f"archive_run: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
