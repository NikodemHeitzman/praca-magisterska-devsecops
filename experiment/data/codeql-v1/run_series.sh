#!/usr/bin/env bash
# Driver of the CodeQL comparison series codeql-v1 (E09-07, docs/metodyka.md 4.3).
#
# For the clean base and each of the 14 items: dispatch codeql-comparison.yml on main with the
# head_sha of the variant B trial (experiment/data/eff-v1/trials.jsonl), wait for the run, record it in
# trials.jsonl, save its job times in jobs.jsonl and archive it with archive_run.py into runs/.
# One run at a time: the concurrency group of the workflow keeps only one pending run. The archive
# of a run is made while the next one is scanning. Items already in trials.jsonl are skipped.
# Stops at the first error. Usage, from the repository root: run_series.sh [ITEM ...]
set -euo pipefail
export MSYS_NO_PATHCONV=1

REPO=NikodemHeitzman/praca-magisterska-devsecops
WORKFLOW=codeql-comparison.yml
DATA=experiment/data/codeql-v1
EFF=experiment/data/eff-v1/trials.jsonl
TRIALS=$DATA/trials.jsonl
LOG=$DATA/series.log
CLEAN_SHA=487bf6c10e3a35e9018e9b0b505901aa5dc4d1e4
ITEMS=("$@")
[[ ${#ITEMS[@]} -gt 0 ]] || ITEMS=(clean GT-01 GT-02 GT-03 GT-04 GT-05 GT-06 GT-12 GT-14 GT-15 GT-16 GT-17 GT-18 GT-19 GT-20)

log() { printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$LOG"; }
archive_pid=""
archive_wait() { [[ -z "$archive_pid" ]] || wait "$archive_pid" || { log "ERROR archive failed"; exit 1; }; archive_pid=""; }

mkdir -p "$DATA/runs"
touch "$TRIALS"

for item in "${ITEMS[@]}"; do
  if grep -q "\"item\": \"$item\"" "$TRIALS"; then continue; fi
  if [[ $item == clean ]]; then
    sha=$CLEAN_SHA
  else
    sha=$(grep "\"variant\": \"b\", \"item\": \"$item\"" "$EFF" | sed -E 's/.*"head_sha": "([0-9a-f]{40})".*/\1/')
  fi
  [[ $sha =~ ^[0-9a-f]{40}$ ]] || { log "ERROR no commit for $item"; exit 1; }

  since=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  gh workflow run "$WORKFLOW" --repo "$REPO" --ref main -f item="$item" -f sha="$sha" >/dev/null
  run_id=""
  for _ in $(seq 1 30); do
    run_id=$(gh run list --repo "$REPO" --workflow "$WORKFLOW" --event workflow_dispatch --limit 5 \
      --json databaseId,displayTitle,createdAt \
      --jq "[.[] | select(.displayTitle == \"codeql-comparison $item $sha\" and .createdAt >= \"$since\")][0].databaseId // empty")
    [[ -n "$run_id" ]] && break
    sleep 2
  done
  [[ -n "$run_id" ]] || { log "ERROR no run for $item"; exit 1; }
  log "start $item sha=$sha run=$run_id"

  gh run watch "$run_id" --repo "$REPO" --interval 10 >/dev/null 2>&1 || true
  concl=$(gh run view "$run_id" --repo "$REPO" --json status,conclusion --jq '.status + " " + .conclusion')
  log "run $item id=$run_id $concl"
  [[ $concl == "completed success" ]] || { log "ERROR run of $item not successful"; exit 1; }

  gh api "repos/$REPO/actions/runs/$run_id/jobs" --jq "{item: \"$item\", run_id: $run_id, jobs: [.jobs[] | {name, conclusion, started_at, completed_at, steps: [.steps[] | {name, conclusion, started_at, completed_at}]}]}" >>"$DATA/jobs.jsonl"
  printf '{"series": "codeql-v1", "item": "%s", "sha": "%s", "run_id": %s, "dispatched_utc": "%s"}\n' \
    "$item" "$sha" "$run_id" "$since" >>"$TRIALS"
  archive_wait
  uv run --no-project python -I experiment/scripts/archive_run.py "$run_id" --out "$DATA/runs" >>"$LOG" 2>&1 &
  archive_pid=$!
done
archive_wait
log "series complete: ${ITEMS[*]}"
