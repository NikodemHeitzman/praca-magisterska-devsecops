#!/usr/bin/env bash
# Driver of the effectiveness series eff-v1 (E09-02/E09-03, experiment/PROTOCOL.md 3.1-3.2).
#
# For each item GT-01..GT-20, one trial in A, then one in B (pairs, one trial at a time):
#   1. experiment/seed/apply_seed.py creates exp/trial-<v>-<GT-xx>, applies the patch, opens the PR
#      and appends the trial record to experiment/data/eff-v1/trials.jsonl;
#   2. the PR run is found by head_sha of the record and event pull_request (PROTOCOL 7, fix 3);
#   3. right after it completes, scripts/archive_run.py archives it into runs/ (PROTOCOL 7, fix 6);
#   4. the PR is closed without merging and the trial branch deleted (PROTOCOL 3.1, step 4).
# A trial whose workflow creates no run object (GT-16 in A in the pilot) is recorded after
# NO_RUN_WAIT seconds as "no run". Trials already in trials.jsonl are skipped (resumable).
# Stops at the first error. Run from the repository root of a dedicated worktree.
set -euo pipefail
export MSYS_NO_PATHCONV=1

SERIES=eff-v1
REPO=NikodemHeitzman/praca-magisterska-devsecops
DATA=experiment/data/$SERIES
TRIALS=$DATA/trials.jsonl
LOG=$DATA/series.log
POLL=20
NO_RUN_WAIT=240
RUN_TIMEOUT=2700

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$LOG"; }
py() { uv run --no-project python -I "$@"; }

mkdir -p "$DATA/runs"
touch "$TRIALS"

for n in $(seq 1 20); do
  item=$(printf 'GT-%02d' "$n")
  for v in a b; do
    if grep -q "\"variant\": \"$v\", \"item\": \"$item\"" "$TRIALS"; then
      continue
    fi
    log "start $v $item"
    py experiment/seed/apply_seed.py --variant "$v" --item "$item" --series "$SERIES" 2>&1 | tee -a "$LOG"
    rec=$(tail -n 1 "$TRIALS")
    grep -q "\"variant\": \"$v\", \"item\": \"$item\"" <<<"$rec" || { log "ERROR no trial record for $v $item"; exit 1; }
    sha=$(sed -E 's/.*"head_sha": "([0-9a-f]{40})".*/\1/' <<<"$rec")
    pr=$(sed -E 's/.*"pr_number": ([0-9]+).*/\1/' <<<"$rec")
    log "trial $v $item pr=#$pr head=$sha"

    start=$(date +%s); run_id=""; status=""
    while :; do
      line=$(gh run list --repo "$REPO" --commit "$sha" --event pull_request --limit 5 \
        --json databaseId,status,conclusion --jq '.[0] | select(.) | "\(.databaseId) \(.status) \(.conclusion)"' || true)
      if [[ -n "$line" ]]; then
        read -r run_id status concl <<<"$line"
        [[ "$status" == completed ]] && break
      fi
      el=$(( $(date +%s) - start ))
      if [[ -z "$run_id" && $el -ge $NO_RUN_WAIT ]]; then
        log "no run object for $v $item after ${el}s"
        break
      fi
      if [[ $el -ge $RUN_TIMEOUT ]]; then
        log "ERROR timeout waiting for run of $v $item (run=$run_id status=$status)"; exit 1
      fi
      sleep "$POLL"
    done

    if [[ -n "$run_id" ]]; then
      log "run $v $item id=$run_id conclusion=$concl"
      py experiment/scripts/archive_run.py "$run_id" --out "$DATA/runs" 2>&1 | tee -a "$LOG"
      [[ -f "$DATA/runs/$run_id/SHA256SUMS" ]] || { log "ERROR archive of $run_id missing"; exit 1; }
    else
      checks=$(gh api "repos/$REPO/commits/$sha/check-suites" --jq '[.check_suites[] | "\(.app.slug):\(.status):\(.conclusion)"] | join(",")' || true)
      log "check-suites $v $item: $checks"
    fi

    gh pr close "$pr" --repo "$REPO" --delete-branch 2>&1 | tee -a "$LOG"
    git branch -D "exp/trial-$v-$item" >/dev/null 2>&1 || true
    log "done $v $item"
  done
done
log "series complete"
