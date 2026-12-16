#!/usr/bin/env bash
# One serialized official Toy check. No modifications to the kickoff or stage code.
set -euo pipefail
cd "$(dirname "$0")"
source ./env.sh
python bootstrap.py
work="$infra/.local/band-work"
repo="$work/toy-result"
mkdir -p "$work/checks"
exec 9>"$work/checks/harness.lock"
flock -w 1800 9 || { echo "Timed out waiting for another check" >&2; exit 2; }
cd "$infra/.local/starfield-buildathon-2026"
action=${1:-}
mode=${2:-isolated}
case "$mode" in host|isolated) ;; *) echo "Expected host or isolated"; exit 2;; esac
target=(--stage "$action")
case "$action" in
    baseline)
        repo="$work/scaffold"
        if [[ ! -d "$repo" ]]; then
            mkdir "$repo"
            cp -r scaffold "$repo/stage-1"
            git -C "$repo" init -q -b main
            git -C "$repo" add stage-1
            git -C "$repo" -c user.name="Toy baseline" -c user.email=baseline@example.test \
                commit -qm "Organizer scaffold only for negative control"
        fi
        diff -qr scaffold "$repo/stage-1"
        target=(--stage 1)
        ;;
    1|2|3|4) ;;
    verify)
        [[ ${3:-} =~ ^[1-4]$ ]] || exit 2
        exec python "$infra/review.py" --verify "$work/checks" "$3" "$(git -C "$repo" rev-parse HEAD)"
        ;;
    all) target=(--all) ;;
    check) exec python -m harness check "$repo" --track toy ;;
    usage)
        shift
        exec python -m harness usage "$repo" --out "$repo/usage.json" "$@"
        ;;
    clone)
        [[ "$mode" = isolated ]] || exit 2
        dest="$work/clones/$(date -u +%Y%m%dT%H%M%S)-$$"
        git clone --no-local -- "${3:-$repo}" "$dest"
        repo=$dest
        git -C "$repo" rev-parse HEAD
        if git -C "$repo" ls-files -s | grep -E '^(120000|160000) '; then
            echo "Symlink or gitlink found"; exit 1
        fi
        offline=0
        python -m harness check "$repo" --track toy || offline=$?
        if (( offline )); then
            # A missing export should still allow local Docker diagnostics.
            # Preserve a nonzero exit and never run a repo with other problems.
            python - "$repo" <<'PY'
from harness.check import check_repo
from pathlib import Path
import sys
problems = check_repo(Path(sys.argv[1]), "toy")
if len(problems) != 1 or not problems[0].startswith("room.json is missing"):
    sys.exit("Resolve offline problems before building this clone.")
print("Incomplete rehearsal. Running Docker diagnostics only. Offline check remains failed.")
PY
        fi
        python -c 'import json,sys; d=json.load(open(sys.argv[1])); assert isinstance(d["models"],dict) and isinstance(d["sessions"],int)' "$repo/usage.json"
        target=(--all)
        ;;
    *) echo "Usage: bash toy.sh {baseline|1|2|3|4|all|clone|check|usage} [isolated|host]"; exit 2 ;;
esac
out="$work/checks/$(date -u +%Y%m%dT%H%M%S)-$action-$mode-$$"
echo "Evidence: $out"
status=0
python -m harness run --track toy --repo "$repo" "${target[@]}" --mode "$mode" --out "$out" || status=$?
if [[ "$action" = baseline ]]; then
    [[ $status == 1 ]] || { echo "Unexpected scaffold harness exit $status"; exit 1; }
    python - "$out/report.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
c = r["checks"]["1"]
assert r["state"] == "completed" and r["claimed_stage"] is None
assert (c["collected"], c["passed"], c["failed"]) == (8, 2, 6), c
print("Expected organizer baseline confirmed (2 pass, 6 fail). No stage claimed.")
PY
    exit 0
fi
if [[ "$action" == clone || "$action" == all ]]; then
    python "$infra/review.py" "$out" "$(git -C "$repo" rev-parse HEAD)" "$mode"
fi
if (( ${offline:-0} )); then
    echo "Offline validation failed. Full room export required." >&2
    exit "$offline"
fi
exit "$status"
