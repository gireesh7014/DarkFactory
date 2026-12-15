"""Summarize the authentic single-room Toy download without printing the transcript."""
import argparse
from datetime import datetime
import hashlib
import json
import subprocess
import sys

from bootstrap import KICKOFF, verify
from practice import REPO, ROLES


def validate_export(document, expected_id):
    if document.get("scope") != "full":
        raise ValueError("Expected a full session")
    if expected_id and document.get("room", {}).get("id") != expected_id:
        raise ValueError("Export belongs to a different room")
    events = document["messages"]
    ids = [m["id"] for m in events]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Empty or duplicate event IDs")
    exported = datetime.fromisoformat(document["exportedAt"])
    if any(datetime.fromisoformat(m["insertedAt"]) > exported for m in events):
        raise ValueError("Event timestamp after export")


def audit(expected_id=None):
    verify(KICKOFF)
    sys.path.insert(0, str(KICKOFF))
    from harness import check

    path = REPO / "room.json"
    if not path.is_file() or path.is_symlink():
        sys.exit("Save the full BAND session as room.json first.")
    problems = check.check_repo(REPO, "toy")
    if problems:
        sys.exit("Offline validation failed. Run bash toy.sh check and resolve its findings.")
    data = path.read_bytes()
    document = json.loads(data)
    validate_export(document, expected_id)
    seats, messages = check.parse_room(document)
    if len(seats) != len(ROLES) or set(seats.values()) != set(ROLES):
        sys.exit("Unexpected agent roster. Check the selected room.")
    times = [datetime.fromisoformat(m["insertedAt"]) for m in messages
             if m["senderType"] == "Agent"]
    print("Export SHA256", hashlib.sha256(data).hexdigest())
    print(len(messages), "events,", len(times), "agent events,",
          (max(times) - min(times)).total_seconds(), "seconds including pauses")
    text = check.said(messages)
    edges = {(seats[m["senderId"]], name) for m in text for key, name in seats.items()
             if key != m["senderId"] and check.mentions(m.get("content"), key)}
    for a, b in sorted(edges):
        if a < b and (b, a) in edges:
            print("Reciprocal mentions", a, b)
    missing = []
    for n in range(1, 5):
        sha = subprocess.check_output(["git", "log", "-1", "--format=%H", "--",
                                       f"stage-{n}/"], cwd=REPO, text=True).strip()
        speakers = {seats[m["senderId"]] for m in text if sha and sha in str(m["content"])}
        print(f"stage-{n}", sha or "absent", "full SHA mentioned by", sorted(speakers))
        if not {"Implementer", "Reviewer"}.issubset(speakers):
            missing.append(n)
    if missing:
        sys.exit(f"Check Implementer and Reviewer revision evidence for stages {missing}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--room", help="Expected private Toy room ID from BAND")
    try:
        audit(parser.parse_args().room)
    except ValueError as exc:
        sys.exit(str(exc))
