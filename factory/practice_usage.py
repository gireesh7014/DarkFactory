"""Collect sanitized aggregate usage from the current OpenCode 2 practice sessions."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

from toy_room import ROLES, WORK, REPO, band, room_id
from usage import totals


def assistant_records(messages):
    records = {}
    for message in messages:
        if message.get("type") != "assistant":
            continue
        model = message["model"]
        records[message["id"]] = {"info": {
            "role": "assistant",
            "time": message["time"],
            "providerID": model["providerID"],
            "modelID": model["id"],
            "cost": message.get("cost"),
            "tokens": message.get("tokens"),
            "error": bool(message.get("error")),
        }}
    return records.values()


def collect():
    room = room_id()
    executable = Path(os.environ["APPDATA"]) / "npm/node_modules/@opencode/cli/bin/opencode.exe"
    result = {}
    for role in ROLES:
        state = band("--session", "toy-" + role, "status")
        sessions = set(re.findall(rf"room={re.escape(room)} uuid=(ses_\w+)", state))
        if len(sessions) != 1:
            result[role] = {"observation": "No unique active session"}
            continue
        session = sessions.pop()
        # The old OpenCode 1 session may still be bound until this seat wakes.
        export = subprocess.run([executable, "session", "export", "--sanitize", session],
                                cwd=REPO, capture_output=True, timeout=30, encoding="utf-8")
        if export.returncode:
            result[role] = {"observation": "Session unavailable in OpenCode 2"}
            continue
        records = list(assistant_records(json.loads(export.stdout)["messages"]))
        result[role] = totals(records) if records else {"observation": "No assistant records"}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = WORK / "usage-v2"
    directory.mkdir(exist_ok=True)
    path = directory / f"opencode-{stamp}.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(result, indent=2))
    print("Snapshot saved under factory/.practice/usage-v2/")


if __name__ == "__main__":
    collect()
