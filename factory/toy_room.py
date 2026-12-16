"""Check a fresh integrated room and dispatch the authorized Toy sequence once."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from practice_seats import EXE, INFRA, MODEL, REPO, ROLES, WORK, band, settings, check_config
from prepare import render
from practice import participants
from bootstrap import SOURCE, verify

KICKOFF = INFRA / ".local" / SOURCE.name


def room_id():
    value = (WORK / "room-id.txt").read_text().strip()
    if not re.fullmatch(r"[a-f0-9-]{36}", value):
        raise ValueError("Expected a private practice room ID")
    return value


def new_room():
    marker = WORK / "room-id.txt"
    if marker.exists():
        raise SystemExit("Existing private room. Do not recreate.")
    owner = json.loads(band("whoami", "--json"))
    prefix = owner["handle"].lstrip("@")
    cmd = ["--session", "toy-coordinator", "chat"]
    room = band(*cmd, "new", "--with", prefix+"/implementer", "--with", prefix+"/reviewer")
    with marker.open("x") as f:
        f.write(room + "\n")
    room = room_id()
    band(*cmd, "add", room, owner["id"])
    band("room", "rename", room, "Dark Factory - Integrated Toy")
    print("Room created. Verified seats:", list(participants(room)))


def check_seats(room):
    owner = json.loads(band("whoami", "--json"))["handle"].lstrip("@")
    candidate = render(settings(owner))
    check_config()
    people = participants(room)
    for role in ROLES:
        def get(*args):
            return json.loads(band("--session", "toy-"+role, *args, "--json"))
        installed = get("agent", "instructions", "show", "--reveal")["instructions"]["content"]
        expected = candidate[role + ".md"]
        if ((WORK / "mandates" / (role + ".md")).read_bytes() != expected
                or installed.replace("\r\n", "\n").encode("utf-8") != expected):
            raise ValueError(f"{role} has different owner instructions")
        runtime = get("runtime", "template", "show", "--reveal")["template"]
        if (runtime["transport"] != "opencode" or runtime["thread"]["model"] != MODEL
                or Path(runtime["spawn_command"]) != EXE or Path(runtime["spawn_cwd"]) != REPO):
            raise ValueError(f"{role} has a different runtime")
        access = get("agent", "access", "show")
        if access["manage_chat_people"] != (role == "coordinator") or access["send_as_owner"]:
            raise ValueError(f"{role} has unexpected grants")
        print(role, "verified", MODEL, flush=True)
    return people


def task():
    return f"""Integrated unscored Toy practice. Build all four stages in sequence in the shared result Git repository.
Track toy
Kickoff directory {KICKOFF}
Result repository {REPO}
Checks and scratch root {REPO.parent / 'checks'}
The current working directory is the Windows result repository. The official specifications are
{KICKOFF / 'challenges' / 'toy' / 'spec'}\\stage-1.md through stage-4.md.
Coordinator, read only the current stage's specification when it begins. Paste this whole task and the complete current specification including every table in each delegation to both seats. Use numbered direct messages if necessary. Use actual @owner/handle mentions. No work from partial requirements.
For every handoff, use direct BAND text in the current room. Pass the message as a single inline string, splitting long text into numbered messages when needed. Do not use --body-file, create handoff files in the checkout, inspect account settings, or print environment variables. No progress-board calls.
On Windows use Python subprocess.run with an argument list and shell=False from your own seat for inline sends. A PowerShell here-string piped to python -B - preserves embedded double quotes. Compare the delivered message with the original text, especially quoted values in tables. Correct a damaged delivery under the same plan without duplicating work.
Start with an empty checkout. Commit source, Dockerfile, tests and RUN.md for each self-contained stage-N/ folder. Extend a copy of the previous folder only after acceptance. Never change earlier folders. No later material until the previous folder is final.
Use Ubuntu WSL for Docker. From the result root, Reviewer alone runs the official isolated check with the following command, replacing N by the current stage number:
wsl.exe -d Ubuntu --exec bash ../../../toy.sh N isolated
This wrapper serializes checks and prints a new report directory. Verify the report and full revision. Use separate scratch space and stop test services after use. Do not edit runtime configuration, mandate files or organizer files. Do not send idle updates. Report each stage outcome and proceed autonomously until the fourth stage is complete or a blocker is final."""


def dispatch():
    room = room_id()
    receipt = WORK / "dispatch.txt"
    if receipt.exists():
        raise SystemExit("Dispatch attempted. Inspect the existing room without replay.")
    if not (REPO / ".git").is_dir() or subprocess.check_output(
            ["git", "-C", REPO, "status", "--porcelain", "-uall"]) or subprocess.run(
            ["git", "-C", REPO, "rev-parse", "--verify", "--quiet", "HEAD"],
            capture_output=True).returncode == 0:
        raise SystemExit("Require a fresh empty Toy repository.")
    verify(KICKOFF)
    seats = check_seats(room)
    if json.loads(band("room", "messages", room, "--type", "text", "--json"))["messages"]:
        raise SystemExit("Room already has messages. Do not redispatch.")
    message = task()
    with receipt.open("x", encoding="utf-8") as f:
        f.write(message)
    band("room", "send", room, message, "--mention", seats["Coordinator"])
    print("Sent one integrated Toy dispatch.")


def event_fields(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def seat_status(room, role):
    """Show the saved policy separately from the live generation. Never resolve requests."""
    seat = ("--session", "toy-" + role)
    host = ("--host-session", "default-" + room)
    settings = json.loads(band(*seat, "runtime", "settings", *host))
    config = json.loads(band(*seat, "runtime", "configuration", *host, "--json"))
    saved = settings.get("approval_policy") or settings.get("approval") or "inherited"
    desired = config.get("desired_generation")
    effective = config.get("effective_generation")
    if desired is None or effective is None:
        state = "unknown"
    elif desired != effective or config.get("pending_change"):
        state = "change pending"
    else:
        state = "in sync"
    rows = json.loads(band(*seat, "permissions", "list", "--json"))
    if isinstance(rows, dict):
        rows = rows.get("value")
    if not isinstance(rows, list):
        raise ValueError("Unknown BAND permissions response")
    count = sum(row["status"] == "pending" and row["request"]["chat_id"] == room
                for row in rows)
    return (f"{role} saved policy={saved}, active generation={effective}, "
            f"requested={desired} ({state}), pending tool requests={count}")


def status():
    room = room_id()
    for role in ROLES:
        try:
            print(seat_status(room, role))
        except (subprocess.SubprocessError, ValueError, KeyError, OSError) as error:
            print(role, "runtime status unavailable", type(error).__name__)
    print("Room history (past permission notices can remain after resolution)", flush=True)
    recent = json.loads(band("room", "messages", room, "--json"))["messages"]
    for e in sorted(recent, key=lambda x: x["inserted_at"])[-8:]:
        if e["message_type"] in ("task", "tool_result"):
            data = event_fields(e["content"])
            print(e["inserted_at"][11:19], e["sender_name"],
                  data.get("event", e["message_type"]), data.get("is_error", ""))
    for kind in ("text", "error", "tool_call"):
        entries = json.loads(band("room", "messages", room, "--type", kind, "--json"))["messages"]
        for entry in sorted(entries, key=lambda e: e["inserted_at"])[-6:]:
            value = entry["content"]
            if kind == "tool_call":
                call = event_fields(value)
                value = call.get("name", "tool")
            message = re.sub(r"@\[\[.*?\]\]", "@seat", str(value)).replace("\n", " ")
            if "Permission needed:" in message:
                message = "Recorded a permission request. See current pending counts above."
            elif kind == "error":
                message = re.sub(r"https?://\S+|\b[\w-]{24,}\b", "[redacted]", message)
            print(entry["inserted_at"][11:19], entry["sender_name"], message[:180])
    subprocess.run(["git", "-C", REPO, "log", "-4", "--oneline", "--all"], check=False)


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["new", "verify", "dispatch", "status"])
    action = parser.parse_args().action
    if action == "new":
        new_room()
    elif action == "status":
        status()
    elif action == "verify":
        check_seats(room_id())
    else:
        dispatch()
