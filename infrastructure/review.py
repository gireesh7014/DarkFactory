"""Stricter local rehearsal target on top of the organizer's --all summary."""
import json
from pathlib import Path
import sys

from bootstrap import KICKOFF

sys.path.insert(0, str(KICKOFF))
from harness import report


def stage_errors(body, number, revision, mode):
    issues = report.validate(body, "toy")
    if (body.get("state") != "completed" or body.get("mode") != mode
            or body.get("revision") != revision or body.get("pytest_args")):
        issues.append("incomplete, filtered or different mode/revision")
    if body.get("claimed_stage") != str(number) or body.get("overshoot") is not None:
        issues.append("unclaimed")
    if number in (1, 3):
        probe = body.get("probe") or {}
        if probe.get("suite") != str(number + 1) or probe.get("status") != "fail":
            issues.append("expected a failing next-suite probe")
    if body.get("highest_contiguous") != number:
        issues.append("not all cumulative tests passed")
    return issues


def verify_previous(root, number, revision):
    for path in sorted(root.glob(f"*-{number}-isolated-*/report.json"), reverse=True):
        body = json.loads(path.read_text())
        if not stage_errors(body, number, revision, "isolated"):
            print(f"Verified {path.parent.name} at {revision}")
            return
    sys.exit("Need a fully passing isolated Toy check at the current HEAD")


def review(root, revision, mode):
    summary = json.loads((root / "summary.json").read_text())
    if summary["mode"] != mode or summary["track"] != "toy" or not revision:
        raise ValueError("Wrong mode, track or missing revision")
    chain = 0
    errors = []
    for n in range(1, 5):
        stage = str(n)
        info = summary["folders"].get(stage)
        if not info:
            errors.append(f"stage-{n} missing")
            continue
        body = json.loads((root / f"stage-{n}/report.json").read_text())
        issues = stage_errors(body, n, revision, mode)
        if not info.get("claimed"):
            issues.append("missing summary claim")
        if not issues and chain == n - 1:
            chain = n
        errors.extend(f"stage-{n} {message}" for message in issues)
    print(f"Verified claim chain through {chain}.")
    return errors


if __name__ == "__main__":
    if sys.argv[1] == "--verify":
        verify_previous(Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
        sys.exit(0)
    problems = review(Path(sys.argv[1]), *sys.argv[2:])
    if problems:
        sys.exit("\n".join(problems))
