#!/usr/bin/env python3
"""Apply experiment seed patches (GT-01..GT-20) onto exp/variant-<v> branches.

Run from the repository root (ADR-0039):
    uv run --no-project python -I experiment/seed/apply_seed.py --variant a --item GT-01 --series pilot-1 --dry-run
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

ALL_ITEMS: tuple[str, ...] = tuple(f"GT-{i:02d}" for i in range(1, 21))
VARIANT_SPECIFIC_ITEMS: frozenset[str] = frozenset({"GT-15", "GT-16", "GT-17"})
GENERATED_ITEM: str = "GT-02"

ITEM_RE = re.compile(r"^GT-(0[1-9]|1[0-9]|20)$")
SERIES_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
PR_URL_RE = re.compile(r"/pull/(\d+)\b")
GITLEAKS_IMAGE_VAR_RE = re.compile(r"^\s*GITLEAKS_IMAGE:\s*['\"]?([^\s'\"#]+)['\"]?", re.MULTILINE)
GITLEAKS_DIGEST_RE = re.compile(r"([a-zA-Z0-9._/-]+/gitleaks@sha256:[0-9a-f]{64})")


class TrialError(RuntimeError):
    """Raised when preconditions fail or a single trial cannot be applied."""


def run_cmd(
    args: list[str],
    *,
    input_bytes: bytes | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[bytes]:
    """Execute a subprocess without shell=True and return raw byte streams."""
    proc = subprocess.run(
        args,
        input=input_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        check=False,
    )
    if check and proc.returncode != 0:
        stderr_txt = proc.stderr.decode("utf-8", errors="replace").strip()
        stdout_txt = proc.stdout.decode("utf-8", errors="replace").strip()
        detail = stderr_txt or stdout_txt or f"exit code {proc.returncode}"
        raise TrialError(f"Command {' '.join(args)} failed: {detail}")
    return proc


def run_git(
    git_args: list[str],
    *,
    input_bytes: bytes | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    return run_cmd(["git", *git_args], input_bytes=input_bytes, check=check)


def git_stdout(git_args: list[str]) -> str:
    return run_git(git_args, check=True).stdout.decode("utf-8", errors="replace").strip()


def validate_item(value: str) -> str:
    normalized = value.strip().upper()
    if not ITEM_RE.match(normalized):
        raise argparse.ArgumentTypeError(
            f"Invalid item identifier '{value}'. Expected GT-01..GT-20."
        )
    return normalized


def validate_series(value: str) -> str:
    cleaned = value.strip()
    if not SERIES_RE.match(cleaned):
        raise argparse.ArgumentTypeError(
            f"Invalid series name '{value}'. Allowed characters: letters, digits, '.', '_', '-' (1-64 chars)."
        )
    return cleaned


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="apply_seed.py",
        description="Create exp/trial-<v>-<GT-xx> branches, apply patches from main, and optionally open PRs.",
    )
    parser.add_argument(
        "--variant",
        required=True,
        choices=["a", "b"],
        type=str.lower,
        help="Experiment variant (a or b); base branch is exp/variant-<v>.",
    )
    parser.add_argument(
        "--item",
        action="append",
        type=validate_item,
        default=[],
        help="Seed item identifier GT-01..GT-20 (repeatable).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run for all 20 seed items (GT-01..GT-20).",
    )
    parser.add_argument(
        "--series",
        required=True,
        type=validate_series,
        help="Series identifier, e.g. pilot-1 (links variants A/B and the GT-02 secret).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Create branches and apply patches locally without git push or gh pr create.",
    )

    args = parser.parse_args(argv)

    if args.all and args.item:
        parser.error("Cannot combine --all with --item.")
    if not args.all and not args.item:
        parser.error("Provide at least one --item GT-xx or --all.")

    if args.all:
        args.items = list(ALL_ITEMS)
    else:
        seen: set[str] = set()
        deduped: list[str] = []
        for it in args.item:
            if it not in seen:
                seen.add(it)
                deduped.append(it)
        args.items = deduped

    return args


def get_gt02_secret_file(series: str) -> Path:
    """Return the out-of-repo state file path for the GT-02 secret in a given series."""
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        base_dir = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    else:
        xdg_state = os.environ.get("XDG_STATE_HOME")
        base_dir = Path(xdg_state) if xdg_state else Path.home() / ".local" / "state"
    return base_dir / "devsecops-thesis-seed" / f"gt02-{series}.secret"


def find_pipeline_gitleaks_image() -> str | None:
    """Extract the pinned Gitleaks container image reference from workflow files on main."""
    ls_proc = run_git(["ls-tree", "-r", "--name-only", "main", ".github/workflows"], check=False)
    if ls_proc.returncode != 0:
        return None

    paths = [
        line.strip()
        for line in ls_proc.stdout.decode("utf-8", errors="replace").splitlines()
        if line.strip().endswith((".yml", ".yaml"))
    ]
    contents: list[str] = []
    for wf_path in paths:
        show_proc = run_git(["show", f"main:{wf_path}"], check=False)
        if show_proc.returncode == 0:
            contents.append(show_proc.stdout.decode("utf-8", errors="replace"))

    for content in contents:
        match = GITLEAKS_IMAGE_VAR_RE.search(content)
        if match:
            return match.group(1)

    for content in contents:
        match = GITLEAKS_DIGEST_RE.search(content)
        if match:
            return match.group(1)

    return None


def verify_secret_with_gitleaks(candidate: str) -> bool | None:
    """Check with Gitleaks whether the candidate value triggers a finding (ADR-0056).

    Returns:
        True  - Gitleaks detected the secret (exit code 1),
        False - Gitleaks did not detect the secret (exit code 0),
        None  - Neither Docker nor a local Gitleaks binary is available.
    """
    sample_line = f'JWT_SECRET = "{candidate}"\n'

    with tempfile.TemporaryDirectory(prefix="gt02-check-") as tmp_dir:
        sample_file = Path(tmp_dir) / "config.py"
        sample_file.write_text(sample_line, encoding="utf-8", newline="\n")

        # 1. Preferred: pipeline container image via Docker (pull if missing locally)
        if shutil.which("docker") is not None:
            image = find_pipeline_gitleaks_image()
            if image:
                inspect_proc = run_cmd(["docker", "image", "inspect", image], check=False)
                if inspect_proc.returncode != 0:
                    pull_proc = run_cmd(["docker", "pull", image], check=False)
                    if pull_proc.returncode != 0:
                        image = None
                if image:
                    scan_proc = run_cmd(
                        [
                            "docker",
                            "run",
                            "--rm",
                            "-v",
                            f"{tmp_dir}:/scan:ro",
                            image,
                            "dir",
                            "/scan",
                        ],
                        check=False,
                    )
                    if scan_proc.returncode == 1:
                        return True
                    if scan_proc.returncode == 0:
                        return False

        # 2. Fallback: local gitleaks binary in PATH
        if shutil.which("gitleaks") is not None:
            scan_proc = run_cmd(
                ["gitleaks", "dir", tmp_dir],
                check=False,
            )
            if scan_proc.returncode == 1:
                return True
            if scan_proc.returncode == 0:
                return False

    return None


def get_or_create_gt02_secret(series: str) -> str:
    """Load the persisted GT-02 secret for the series or generate and store a new one."""
    secret_path = get_gt02_secret_file(series)
    if secret_path.is_file():
        existing = secret_path.read_text(encoding="utf-8").strip()
        if existing:
            return existing

    chosen: str | None = None
    gitleaks_checked = False

    for _ in range(25):
        candidate = secrets.token_urlsafe(30)  # ~40 URL-safe base64 characters
        verdict = verify_secret_with_gitleaks(candidate)
        if verdict is None:
            chosen = candidate
            break
        gitleaks_checked = True
        if verdict is True:
            chosen = candidate
            break

    if chosen is None:
        raise TrialError(
            "Failed to generate a GT-02 value detected by Gitleaks within 25 attempts."
        )

    if not gitleaks_checked:
        print(
            "[INFO] GT-02: Gitleaks is unavailable locally; stored high-entropy token without local scan.",
            file=sys.stderr,
        )

    secret_path.parent.mkdir(parents=True, exist_ok=True)
    secret_path.write_text(f"{chosen}\n", encoding="utf-8", newline="\n")
    if sys.platform != "win32":
        os.chmod(secret_path, 0o600)

    return chosen


def get_remote_branch_sha(branch: str) -> str | None:
    """Query origin directly for the current head SHA of a branch via git ls-remote."""
    proc = run_git(["ls-remote", "--heads", "origin", branch], check=False)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise TrialError(f"Failed to query 'origin' for branch '{branch}': {err}")
    output = proc.stdout.decode("utf-8", errors="replace").strip()
    if not output:
        return None
    first_line = output.splitlines()[0]
    sha = first_line.split("\t", 1)[0].strip()
    return sha or None


def check_preconditions(variant: str, dry_run: bool) -> str:
    """Verify repository and CLI preconditions and return the base branch SHA."""
    # 1. Clean working tree (ignoring experiment/data/ where trial logs are written)
    status_out = run_git(
        ["status", "--porcelain", "--", ":(exclude)experiment/data/"]
    ).stdout.decode("utf-8", errors="replace")
    if status_out.strip():
        raise TrialError(
            "Working tree is not clean (git status --porcelain is non-empty outside experiment/data/). "
            "Commit or discard local changes before running."
        )

    # Ensure local main exists for reading seed patches (ADR-0055)
    main_check = run_git(["rev-parse", "--verify", "--quiet", "refs/heads/main"], check=False)
    if main_check.returncode != 0:
        raise TrialError("Local branch 'main' is missing; required to read patches (git show main:...).")

    # 2. Base branch exists locally and matches origin
    base_branch = f"exp/variant-{variant}"
    local_ref = f"refs/heads/{base_branch}"

    local_proc = run_git(["rev-parse", "--verify", "--quiet", local_ref], check=False)
    if local_proc.returncode != 0:
        raise TrialError(f"Base branch '{base_branch}' does not exist locally.")
    local_sha = local_proc.stdout.decode("utf-8").strip()

    remote_sha = get_remote_branch_sha(base_branch)
    if remote_sha is None:
        if not dry_run:
            raise TrialError(
                f"Remote branch 'origin/{base_branch}' does not exist on origin."
            )
        print(
            f"[INFO] Remote branch 'origin/{base_branch}' not found; continuing in --dry-run mode with local base.",
            file=sys.stderr,
        )
    elif local_sha != remote_sha:
        raise TrialError(
            f"Local branch '{base_branch}' ({local_sha[:12]}) differs from 'origin/{base_branch}' ({remote_sha[:12]}). "
            "Synchronize the base branch with origin first."
        )

    # 3. Without --dry-run: gh must be installed and authenticated
    if not dry_run:
        if shutil.which("gh") is None:
            raise TrialError("GitHub CLI ('gh') not found in PATH; required without --dry-run.")
        auth_proc = run_cmd(["gh", "auth", "status"], check=False)
        if auth_proc.returncode != 0:
            err = auth_proc.stderr.decode("utf-8", errors="replace").strip()
            raise TrialError(f"GitHub CLI ('gh') is not authenticated: {err}")

    return local_sha


def resolve_patch_repo_path(item: str, variant: str) -> str:
    if item in VARIANT_SPECIFIC_ITEMS:
        return f"experiment/seed/{item}-{variant}.patch"
    return f"experiment/seed/{item}.patch"


def read_patch_from_main(repo_rel_path: str) -> bytes:
    proc = run_git(["show", f"main:{repo_rel_path}"], check=False)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise TrialError(f"Cannot read patch 'main:{repo_rel_path}': {err}")
    if not proc.stdout:
        raise TrialError(f"Patch file 'main:{repo_rel_path}' is empty.")
    return proc.stdout


def apply_gt02_change(secret_value: str) -> None:
    """Append two blank lines and JWT_SECRET assignment to app/ticketing/config.py."""
    config_path = Path("app/ticketing/config.py")
    if not config_path.is_file():
        raise TrialError("File 'app/ticketing/config.py' does not exist on the base branch.")

    raw = config_path.read_text(encoding="utf-8")
    updated = f'{raw.rstrip(chr(13) + chr(10))}\n\n\nJWT_SECRET = "{secret_value}"\n'
    config_path.write_text(updated, encoding="utf-8", newline="\n")

    run_git(["add", "app/ticketing/config.py"], check=True)
    run_git(
        ["commit", "-m", "exp: seed GT-02 JWT_SECRET in app/ticketing/config.py"],
        check=True,
    )


def create_github_pr(base_branch: str, trial_branch: str, title: str, body: str) -> int:
    proc = run_cmd(
        [
            "gh",
            "pr",
            "create",
            "--base",
            base_branch,
            "--head",
            trial_branch,
            "--title",
            title,
            "--body",
            body,
        ],
        check=True,
    )
    output = proc.stdout.decode("utf-8", errors="replace").strip()
    match = PR_URL_RE.search(output)
    if not match:
        raise TrialError(f"Could not parse PR number from gh output: '{output}'")
    return int(match.group(1))


def append_trial_record(
    series: str,
    record: dict[str, object],
    *,
    dry_run: bool,
) -> Path:
    filename = "trials-dry-run.jsonl" if dry_run else "trials.jsonl"
    out_path = Path("experiment") / "data" / series / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return out_path


def cleanup_failed_trial(base_branch: str, trial_branch: str) -> None:
    run_git(["am", "--abort"], check=False)
    run_git(["reset", "--hard"], check=False)
    run_git(["checkout", base_branch], check=False)
    run_git(["branch", "-D", trial_branch], check=False)


def process_single_item(
    *,
    item: str,
    variant: str,
    series: str,
    base_branch: str,
    base_sha: str,
    dry_run: bool,
) -> dict[str, object]:
    trial_branch = f"exp/trial-{variant}-{item}"

    # 4. Trial branch must not already exist
    exists_local = run_git(
        ["show-ref", "--verify", "--quiet", f"refs/heads/{trial_branch}"],
        check=False,
    )
    if exists_local.returncode == 0:
        raise TrialError(f"Trial branch '{trial_branch}' already exists locally; aborting without overwrite.")

    if not dry_run and get_remote_branch_sha(trial_branch) is not None:
        raise TrialError(
            f"Trial branch 'origin/{trial_branch}' already exists on origin; aborting without overwrite."
        )

    patch_sha256: str | None = None
    secret_sha256: str | None = None
    patch_bytes: bytes | None = None

    # 2 & 3. Select and read patch from main (or prepare GT-02 secret)
    if item == GENERATED_ITEM:
        secret_value = get_or_create_gt02_secret(series)
        secret_sha256 = hashlib.sha256(secret_value.encode("utf-8")).hexdigest()
    else:
        patch_path = resolve_patch_repo_path(item, variant)
        patch_bytes = read_patch_from_main(patch_path)
        patch_sha256 = hashlib.sha256(patch_bytes).hexdigest()

    # Check out base branch and create trial branch
    run_git(["checkout", base_branch], check=True)
    run_git(["checkout", "-b", trial_branch, base_branch], check=True)

    # 5 & 6. Apply patch or generate GT-02 commit
    try:
        if item == GENERATED_ITEM:
            apply_gt02_change(secret_value)
        else:
            assert patch_bytes is not None
            am_proc = run_git(["am"], input_bytes=patch_bytes, check=False)
            if am_proc.returncode != 0:
                stderr_txt = am_proc.stderr.decode("utf-8", errors="replace").strip()
                stdout_txt = am_proc.stdout.decode("utf-8", errors="replace").strip()
                detail = stderr_txt or stdout_txt or f"exit code {am_proc.returncode}"
                raise TrialError(f"git am failed for {item}: {detail}")
    except Exception:
        cleanup_failed_trial(base_branch, trial_branch)
        raise

    head_sha = git_stdout(["rev-parse", trial_branch])

    # Return to base branch so the working tree remains clean for subsequent items
    run_git(["checkout", base_branch], check=True)

    # 7. Push and open PR (when not --dry-run)
    pr_number: int | None = None
    if not dry_run:
        push_proc = run_git(["push", "-u", "origin", trial_branch], check=False)
        if push_proc.returncode != 0:
            run_git(["branch", "-D", trial_branch], check=False)
            err = push_proc.stderr.decode("utf-8", errors="replace").strip()
            raise TrialError(f"Failed to push branch '{trial_branch}': {err}")

        pr_title = f"Trial {series} {variant} {item}"
        pr_body = (
            f"Automated seed trial `{item}` for experiment series `{series}` "
            f"(variant `{variant}`, base `{base_branch}`)."
        )
        pr_number = create_github_pr(base_branch, trial_branch, pr_title, pr_body)

    # 8. Record trial metadata
    record: dict[str, object] = {
        "series": series,
        "variant": variant,
        "item": item,
        "branch": trial_branch,
        "base_sha": base_sha,
        "head_sha": head_sha,
        "pr_number": pr_number,
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "patch_sha256": patch_sha256,
    }
    if item == GENERATED_ITEM:
        record["secret_sha256"] = secret_sha256

    append_trial_record(series, record, dry_run=dry_run)
    return record


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    if shutil.which("git") is None:
        print("[ERROR] 'git' executable not found in PATH.", file=sys.stderr)
        return 1

    top_proc = run_git(["rev-parse", "--show-toplevel"], check=False)
    if top_proc.returncode != 0:
        print("[ERROR] Script must be executed inside a Git repository.", file=sys.stderr)
        return 1
    os.chdir(top_proc.stdout.decode("utf-8", errors="replace").strip())

    try:
        base_sha = check_preconditions(args.variant, args.dry_run)
    except TrialError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    original_branch_proc = run_git(["symbolic-ref", "--short", "HEAD"], check=False)
    original_branch = (
        original_branch_proc.stdout.decode("utf-8").strip()
        if original_branch_proc.returncode == 0
        else None
    )

    base_branch = f"exp/variant-{args.variant}"
    failures: list[tuple[str, str]] = []

    try:
        for item in args.items:
            try:
                rec = process_single_item(
                    item=item,
                    variant=args.variant,
                    series=args.series,
                    base_branch=base_branch,
                    base_sha=base_sha,
                    dry_run=args.dry_run,
                )
                pr_info = f"PR #{rec['pr_number']}" if rec["pr_number"] is not None else "dry-run"
                print(f"[OK] {item} -> {rec['branch']} ({str(rec['head_sha'])[:12]}, {pr_info})")
            except TrialError as exc:
                print(f"[ERROR] {item}: {exc}", file=sys.stderr)
                failures.append((item, str(exc)))
                if not args.all:
                    return 1
    finally:
        if original_branch:
            run_git(["checkout", original_branch], check=False)

    if failures:
        failed_ids = ", ".join(item for item, _ in failures)
        print(
            f"\nCompleted with errors ({len(failures)}/{len(args.items)}). "
            f"Failed items: {failed_ids}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())