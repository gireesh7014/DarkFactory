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
    cache="$root/../../.practice/infrastructure/.local"
    python="$cache/venv/bin/python"
    # Use the browser and Linux libraries installed alongside the fallback venv.
    if [[ -d "$cache/browsers" && -z ${PLAYWRIGHT_BROWSERS_PATH:-} ]]; then
        export PLAYWRIGHT_BROWSERS_PATH="$cache/browsers"
    fi
    libs="$cache/libs/usr/lib/x86_64-linux-gnu"
    if [[ -d "$libs" ]]; then
        export LD_LIBRARY_PATH="$libs${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    fi
fi
run="$(date -u +%Y%m%dT%H%M%S)-$stage-isolated-$$"
echo "Report directory name: $run"
cd "$root/starfield-buildathon-2026"
exec "$python" -B -m harness run --track "$track" --repo "$root/band-work/result" \
    --stage "$stage" --mode isolated --out "$checks/$run"
