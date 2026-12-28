#!/usr/bin/env bash
# Run or resume a main timing series and repeat a slot only after one known infrastructure failure
# (experiment/PROTOCOL.md 2.3, rule 5): the runner cannot connect to github.com:443 in
# actions/checkout, so no pipeline step of the variant has failed. Every such run is archived in
# OUT/failed-runs/ and stays in series.jsonl. It also continues after a network or HTTP 5xx error of
# the read-only `git ls-remote` before a push: the last slot is then complete and nothing is repeated.
# Any other failure (also of `git push` or while a run is followed), or more than MAX_RETRIES
# continuations, stops the script with exit 1 for a manual check.
# Usage (repository root): bash resume_series.sh SERIES VARIANT VERSION_URL [--retry]
set -uo pipefail
SERIES=$1 VARIANT=$2 URL=$3 RETRY=${4:-}
REPO=NikodemHeitzman/praca-magisterska-devsecops
OUT=experiment/data/$SERIES
MAX_RETRIES=5
py() { uv run --no-project python -I -u "$@"; }

known_failure() {  # RUN_ID: true only when every failed step is checkout and every error is the connection
  local steps errors i
  steps=$(gh run view "$1" --repo "$REPO" --json jobs \
    --jq '.jobs[].steps[] | select(.conclusion == "failure") | .name') || return 1
  [[ -n "$steps" ]] || return 1
  grep -qv '^Run actions/checkout@' <<<"$steps" && return 1
  for i in 1 2 3 4 5 6; do  # the log can appear a moment after the run ends
    errors=$(gh run view "$1" --repo "$REPO" --log-failed 2>/dev/null | grep -F '##[error]')
    [[ -n "$errors" ]] && break
    sleep 5
  done
  grep -qF 'Failed to connect to github.com port 443' <<<"$errors" || return 1
  ! grep -vF -e 'Failed to connect to github.com port 443' \
    -e "The process '/usr/bin/git' failed with exit code 128" <<<"$errors" | grep -q .
}

query_failure() {  # LOG LAST_RECORD: only ls-remote failed, after a completed slot
  local err
  err=$(grep '^run_timing_series: ' "$1" | tail -n 1)
  [[ "$err" == 'run_timing_series: git ls-remote --heads origin refs/heads/'* ]] || return 1
  grep -qE 'error: 5[0-9][0-9]|HTTP 5[0-9][0-9]|Failed to connect|Could not resolve host' "$1" || return 1
  grep -q '"outcome": "ok"' <<<"$2"
}

log=$(mktemp)
trap 'rm -f "$log"' EXIT
repeats=0
while :; do
  # shellcheck disable=SC2086
  py experiment/scripts/run_timing_series.py --series "$SERIES" --trigger main \
    --variants "$VARIANT" --version-url "$URL" $RETRY 2>&1 | tee "$log" && exit 0
  last=$(tail -n 1 "$OUT/series.jsonl")
  if query_failure "$log" "$last"; then
    repeats=$((repeats + 1))
    [[ $repeats -le $MAX_RETRIES ]] || { echo "STOP: $MAX_RETRIES continuations used"; exit 1; }
    echo "CONTINUE $repeats/$MAX_RETRIES: ls-remote failed before a push ($(date -u +%T))"
    RETRY=
    sleep 30
    continue
  fi
  grep -q '"outcome": "failed"' <<<"$last" || { echo "STOP: not a failed run: $last"; exit 1; }
  run=$(sed -E 's/.*"run_id": ([0-9]+).*/\1/' <<<"$last")
  known_failure "$run" || { echo "STOP: run $run failed for another reason"; exit 1; }
  py experiment/scripts/archive_run.py "$run" --out "$OUT/failed-runs" || exit 1
  repeats=$((repeats + 1))
  [[ $repeats -le $MAX_RETRIES ]] || { echo "STOP: $MAX_RETRIES repeats used"; exit 1; }
  echo "REPEAT $repeats/$MAX_RETRIES: run $run, runner could not reach github.com ($(date -u +%T))"
  RETRY=--retry
done
