"""Prepare, run or audit a single fresh BAND room with one dispatch per stage."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

import prepare
from practice_seats import band
from stage_gate import close_stage, git, history, messages, require, verify_git, verify_reports
from workspace import ROOT, bootstrap, write_once
from room_audit import validate_export


def task(track, n, kickoff, repo, command):
    label = "Integrated unscored Toy practice" if track == "toy" else "Exposure"
    start = ("Start with the empty checkout." if n == 1 else
             f"Verify the preceding standalone FINAL and extend a copy of stage-{n-1}/.")
    return f"""DISPATCH stage {n}
{label}. Track {track}. Build only stage-{n}/ from its specification.
Kickoff directory {kickoff}
Result repository {repo}
Checks and scratch root {repo.parent / 'checks'}
Current specification {kickoff / 'challenges' / track / 'spec' / f'stage-{n}.md'}
{start} Preserve all earlier folders. No later material or work is authorized.
Coordinator opens the current specification. Include this entire dispatch from DISPATCH onward and the full current specification verbatim in every ASSIGN and READY or FIXED packet. Put role-specific instructions and inherited requirements outside these verbatim blocks. Use both real BAND mentions at the beginning of each part and the exact mandate headers. Put the evidence on subsequent lines. Split only between lines. Verify delivery including quotes and tables.
For lossless copying, Coordinator and, only after receiving the complete ASSIGN, Implementer may read the exact UTF-8 dispatch at {repo.parent.parent / f'dispatch-{n}.txt'} and current specification programmatically. Missing room text still requires a resend. Keep each numbered part under 5000 characters where possible. Preserve blank lines.
Use direct room text as your own seat. On Windows send each message as a single inline string using Python subprocess with an argument list and shell=False. Stay within this run's directories. Use no prior memory, external skills, extra agents, account tools or progress boards. Never print environment variables, access secrets, publish anything or seek human input.
Implementer alone commits the self-contained source, tests, Dockerfile and RUN.md under stage-{n}/. Reviewer independently verifies the frozen commit, checks clean startup and runs exactly one isolated check at a time from the result root:
{command}
Use the printed report directory name for RUN. After matching ACCEPT, Coordinator posts a separate FINAL with the full commit, folder tree ID and report name and stops. On an unresolved blocker post BLOCKED and stop. No seat may initiate another stage."""


class Sequence:
    def __init__(self, root):
        self.root = root
        self.kickoff = root / bootstrap.SOURCE.name
        self.repo = root / "band-work/result"
        self.checks = root / "band-work/checks"
        self.binding = root / "room.json"

    def initialize(self, track, seats):
        files = prepare.render(seats)
        release = bootstrap.verify(bootstrap.SOURCE, normalize=True)
        self.root.mkdir(parents=True, exist_ok=False)
        for name, data in release.items():
            write_once(self.kickoff / name, data)
        for name, data in files.items():
            write_once(self.root / "mandates" / name, data)
        write_once(self.root / "track.txt", (track + "\n").encode())
        write_once(self.root / "seats.json", json.dumps(seats, indent=2).encode())
        write_once(self.root / "check_stage.sh", (ROOT / "check_stage.sh").read_bytes()
                   .replace(b"\r\n", b"\n"))
        self.checks.mkdir(parents=True)
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], check=True)
        git(self.repo, "config", "core.autocrlf", "false")
        git(self.repo, "config", "core.filemode", "false")
        verify_git(self.repo, [])
        self.check_inputs()
        print("Prepared", self.root, "\nEmpty Git checkout", self.repo)

    def check_inputs(self):
        self.track = (self.root / "track.txt").read_text().strip()
        require(self.track in ("toy", "exposure"), "Unknown track")
        self.seats = json.loads((self.root / "seats.json").read_bytes())
        prepare.render(self.seats)
        bootstrap.verify(self.kickoff)
        sys.path.insert(0, str(self.kickoff))
        from harness import check
        errors = check._mandates(self.root, self.track) + check._credentials(self.root / "mandates")
        require(not errors, "\n".join(errors))
        return check

    def preflight(self, room):
        """Read only. Never alter permissions, instructions or agents during a run."""
        require(re.fullmatch(r"[a-f0-9-]{36}", room), "Invalid BAND room ID")
        owner = json.loads(band("whoami", "--json"))
        roster = band("room", "participants", room).splitlines()
        require(len(roster) == 4 and any(f"(User; id={owner['id']})" in s for s in roster),
                "Expected the room owner and exactly three agents")
        agents = {}
        for role, seat in self.seats.items():
            handle = seat["handle"].lstrip("@")
            require(handle.startswith(owner["handle"].lstrip("@") + "/"),
                    "Use this owner's qualified handles")
            pattern = rf"^{re.escape(handle)} \[\w+\] {role.title()} .*\(Agent; id=([a-f0-9-]+)\)"
            matches = [m[1] for line in roster if (m := re.match(pattern, line))]
            require(len(matches) == 1, f"Missing or ambiguous {role}")
            agents[role.title()] = matches[0]
            def get(*args):
                return json.loads(band("--as", handle, *args))
            require("Connected running=true" in band("--as", handle, "status"),
                    f"{role} disconnected")
            instructions = get("agent", "instructions", "show", "--reveal", "--json")
            content = instructions["instructions"]["content"].replace("\r\n", "\n").encode()
            require(content == (self.root / "mandates" / f"{role}.md").read_bytes(),
                    f"{role} instructions differ from the frozen candidate")
            access = get("agent", "access", "show", "--json")
            require(not access["send_as_owner"] and
                    access["manage_chat_people"] == (role == "coordinator"),
                    f"Unexpected {role} grants")
            runtime = get("runtime", "template", "show", "--reveal", "--json")["template"]
            transport = {"GitHub Copilot": "copilot-sdk", "OpenCode": "opencode",
                         "Codex": "codex-app-server", "Claude Code": "claude-code-cli"}
            require(runtime["transport"] == transport.get(seat["harness"]) and
                    Path(runtime["spawn_cwd"]).resolve() == self.repo.resolve(),
                    f"{role} harness or checkout mismatch")
            host = ("--host-session", "default-" + room)
            settings = get("runtime", "settings", *host)
            config = get("runtime", "configuration", *host, "--json")
            require(config["effective_generation"] is not None and
                    config["effective_generation"] == config["desired_generation"]
                    and not config.get("pending_change"), f"{role} runtime change pending")
            thread = runtime["thread"]
            model = settings.get("model") or thread.get("model")
            effort = settings.get("reasoning_effort") or thread.get("reasoning_effort") or ""
            require((model, effort) == (seat["model"], seat["effort"]),
                    f"{role} model or effort mismatch")
            policy = settings.get("approval_policy") or thread.get("approval_policy")
            if runtime["transport"] == "copilot-sdk":
                require(policy == "approve-all", "Copilot requires an isolated unattended setup")
            if runtime["transport"] == "codex-app-server":
                require(policy == "never", "Interactive Codex approval policy")
            pending = get("permissions", "list", "--json")
            if isinstance(pending, dict):
                pending = pending["value"]
            require(not any(x["status"] == "pending" and x["request"]["chat_id"] == room
                            for x in pending), f"{role} has pending permissions")
        require(len(set(agents.values())) == 3, "Seat identities must be distinct")
        return dict(room=room, agents=agents, owner=owner["id"])

    def receipt(self, n):
        return self.root / f"dispatch-{n}.txt"

    def issued(self):
        numbers = [n for n in range(1, 5) if self.receipt(n).exists()]
        require(numbers == list(range(1, len(numbers) + 1)), "Missing earlier receipt")
        return len(numbers)

    def inspect(self, rows, binding, *, packaged=False):
        """Replay each stage in order. No next spec is read to decide whether to send."""
        events = messages(rows, binding["agents"])
        starts = [i for i, e in enumerate(events) if e.sender == "User"]
        require(len(starts) == self.issued() and (not events or starts[:1] == [0]),
                "Unexpected human input or dispatch missing from room. Do not replay.")
        finals = []
        for n, (start, end) in enumerate(zip(starts, starts[1:] + [len(events)]), 1):
            original = self.receipt(n).read_text(encoding="utf-8")
            spec = self.kickoff / "challenges" / self.track / "spec" / f"stage-{n}.md"
            finals.append(close_stage(n, events[start:end], original, spec.read_text("utf-8")))
            if end < len(events):
                require(events[end - 1].time < events[end].time, "Ambiguous stage boundary")
        verify_git(self.repo, finals, packaged=packaged)
        verify_reports(self.kickoff, self.checks, self.track, finals)
        for final in finals:
            print(f"Stage {final.stage} completed at {final.commit} ({final.run})")
        return finals

    def dispatch(self, binding, n):
        require(1 <= n <= 4 and n == self.issued() + 1,
                "Stage already attempted or out of order. Do not replay.")
        room = binding["room"]
        self.inspect(history(band, room), binding)
        content = task(self.track, n, self.kickoff, self.repo,
                       f"wsl.exe -d Ubuntu --exec bash ../../check_stage.sh {n}")
        # Reserve before sending. Even an ambiguous network timeout must not cause a replay.
        with self.receipt(n).open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        band("room", "send", room, content, "--mention", binding["agents"]["Coordinator"])
        print(f"Sent stage {n} only.", flush=True)

    def run(self, binding, through, timeout):
        """Resume by observing an outstanding dispatch. Send no reminders or approvals."""
        room = binding["room"]
        deadline = time.monotonic() + timeout
        while True:
            issued = self.issued()
            if issued:
                rows = history(band, room)
                events = messages(rows, binding["agents"])
                require(not any(e.text.startswith("BLOCKED") or "Permission needed:" in e.text
                                for e in events), "Stage blocked or interactive. No further dispatch.")
                if not any(e.sender == "Coordinator" and e.text.startswith(f"FINAL stage {issued} ")
                           for e in events):
                    require(time.monotonic() < deadline, "Waiting timed out. No replay sent.")
                    time.sleep(15)
                    continue
                if issued >= through:
                    self.inspect(rows, binding)
                    return
            require(binding == self.preflight(room), "Roster changed")
            self.dispatch(binding, issued + 1)

    def audit(self, binding, check):
        require(self.issued(), "No dispatched stages")
        problems = check.check_repo(self.repo, self.track)
        require(not problems, "\n".join(problems))
        doc = json.loads((self.repo / "room.json").read_bytes())
        validate_export(doc, binding["room"])
        # The organizer matches filenames to display names, which can differ
        # from role keys when an account already has seats from practice.
        names, _ = check.parse_room(doc)
        require(set(names) == set(binding["agents"].values()), "Unexpected exported seat identities")
        files = list((self.repo / "mandates").glob("*.md"))
        require(len(files) == len(self.seats), "Unexpected mandate count")
        for title, seat_id in binding["agents"].items():
            paths = [p for p in files if check._slug(p.stem) == check._slug(names[seat_id])]
            source = self.root / "mandates" / f"{title.lower()}.md"
            require(len(paths) == 1 and paths[0].read_bytes() == source.read_bytes(),
                    f"{title} mandate differs from the run")
        self.inspect(doc["messages"], binding, packaged=True)
        print("Offline gates and stage evidence passed. Clean-clone builds and video still required.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="New or existing private run name")
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init")
    init.add_argument("--track", required=True, choices=["toy", "exposure"])
    init.add_argument("--seats", type=Path, default=ROOT / "seats.local.json")
    sub.add_parser("bind").add_argument("room")
    sub.add_parser("status")
    sub.add_parser("audit")
    send = sub.add_parser("dispatch")
    send.add_argument("stage", type=int, choices=range(1, 5))
    run = sub.add_parser("run")
    run.add_argument("--through", type=int, choices=range(1, 5), required=True)
    run.add_argument("--timeout", type=int, default=14400, help="Total observation seconds")
    args = parser.parse_args()
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.name), "Invalid run name")
    seq = Sequence(ROOT / ".runs" / args.name)
    if args.action == "init":
        seq.initialize(args.track, json.loads(args.seats.read_text("utf-8-sig")))
        return
    check = seq.check_inputs()
    if args.action == "bind":
        require(not seq.binding.exists() and not seq.issued(), "Already bound or dispatched")
        binding = seq.preflight(args.room)
        seq.inspect(history(band, args.room), binding)
        with seq.binding.open("x") as stream:
            json.dump(binding, stream)
        print("Fresh room bound. No task sent.")
        return
    binding = json.loads(seq.binding.read_bytes())
    if args.action == "audit":
        seq.audit(binding, check)
    elif args.action == "status":
        finals = seq.inspect(history(band, binding["room"]), binding)
        print(f"Verified {len(finals)} consecutive stages.")
    elif args.action == "dispatch":
        require(binding == seq.preflight(binding["room"]), "Roster changed")
        seq.dispatch(binding, args.stage)
    else:
        seq.run(binding, args.through, args.timeout)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        # A BAND subprocess error can include the entire dispatch. Keep transcripts private.
        sys.exit(f"Stopped: {type(exc).__name__ if isinstance(exc, subprocess.SubprocessError) else exc}")
