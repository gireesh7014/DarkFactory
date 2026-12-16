#!/usr/bin/env bash
# Run from a prepared result checkout. Reports and the lock live outside Git.
set -euo pipefail
cd "$(dirname "$0")"
root="$PWD"
track=$(cat track.txt)
[[ $track == toy || $track == exposure ]] || exit 2
[[ ${1:-} =~ ^[1-4]$ ]] || exit 2
stage=$1
checks="$root/band-work/checks"
exec 9>"$checks/harness.lock"
flock -n 9 || { echo "An official check is already running" >&2; exit 1; }
if [[ -x "$root/venv/bin/python" ]]; then
    python="$root/venv/bin/python"
else
    python="$root/../../.practice/infrastructure/.local/venv/bin/python"
fi
run="$(date -u +%Y%m%dT%H%M%S)-$stage-isolated-$$"
echo "Report directory name: $run"
cd "$root/starfield-buildathon-2026"
exec "$python" -B -m harness run --track "$track" --repo "$root/band-work/result" \
    --stage "$stage" --mode isolated --out "$checks/$run"
