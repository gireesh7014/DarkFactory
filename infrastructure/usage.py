"""Read only this Toy room's OpenCode sessions and keep aggregate metadata."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import re
import subprocess
import sys

from bootstrap import LOCAL
from practice import ROLES, run


def totals(messages):
    records = [m["info"] for m in messages if m["info"]["role"] == "assistant"]
    if not records:
        raise ValueError("No assistant records")
    models = {}
    for info in records:
        route = info["providerID"] + "/" + info["modelID"]
        entry = models.setdefault(route, Counter())
        entry["turn_steps"] += 1
        entry["errors"] += int(bool(info.get("error")))
        entry["unfinished"] += int("completed" not in info["time"])
        counts = info.get("tokens") or {}
        for k in ("input", "output", "reasoning"):
            entry[k] += counts.get(k, 0)
        for k in ("read", "write"):
            entry["cache_" + k] += counts.get("cache", {}).get(k, 0)
        if info.get("cost") is not None:
            entry["reported_usd"] += info["cost"]
        else:
            entry["missing_cost"] += 1
    first = min(m["time"]["created"] for m in records)
    last = max(m["time"].get("completed", m["time"]["created"]) for m in records)
    return {"models": models, "span_seconds": (last - first) / 1000}


def remember_sessions(room):
    file = LOCAL / ("sessions-" + room + ".json")
    ledger = json.loads(file.read_text()) if file.exists() else {name: [] for name in ROLES}
    for name in ROLES:
        status = run("band", "--session", "toy-" + name.lower(), "status")
        sessions = set(re.findall(rf"room={re.escape(room)} uuid=(ses_\w+)", status))
        if len(sessions) > 1:
            raise ValueError(f"Ambiguous session mapping for {name}")
        ledger[name] = sorted(set(ledger[name]) | sessions)
    ids = [s for name in ROLES for s in ledger[name]]
    if len(ids) != len(set(ids)) or not all(re.fullmatch("ses_[a-zA-Z0-9]+", s) for s in ids):
        raise ValueError("Invalid session IDs or duplicate attribution")
    file.write_text(json.dumps(ledger, indent=2))
    return ledger


def collect(room):
    seats = {}
    ledger = remember_sessions(room)
    exe = "opencode.cmd" if sys.platform == "win32" else "opencode"
    for name, sessions in ledger.items():
        messages = {}
        for session in sessions:
            data = json.loads(run(exe, "export", session, "--sanitize"))
            for message in data["messages"]:
                info = message["info"]
                messages[info["id"]] = message
        seats[name] = totals(messages.values())
        seats[name]["sessions"] = len(sessions)
    return seats


def table(seats):
    rows = [
        "| Seat | Model | Input | Output | Reasoning | Cache read | Cache write | Runtime USD |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    fields = ("input", "output", "reasoning", "cache_read", "cache_write")
    for role in ROLES:
        for model, stats in sorted(seats[role]["models"].items()):
            counts = " | ".join(f"{stats[key]:,}" for key in fields)
            price = ("incomplete" if stats.get("missing_cost") else
                     f"{stats['reported_usd']:.8f}")
            rows.append(f"| {role} | `{model}` | {counts} | {price} |")
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("room")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9-]{36}", args.room):
        parser.error("Expected a BAND room ID")
    try:
        results = collect(args.room)
    except subprocess.CalledProcessError as e:
        sys.exit(f"Could not read the selected runtime session. Exit {e.returncode}")
    file = LOCAL / ("opencode-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".json")
    with file.open("x", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    file.with_suffix(".md").write_text(table(results) + "\n", encoding="utf-8")
    print(file)
    print(table(results))
    for name, stats in results.items():
        unfinished = sum(entry["unfinished"] for entry in stats["models"].values())
        print(name, stats["sessions"], "sessions,", stats["span_seconds"],
              "seconds including pauses,", unfinished, "steps without completion time")
