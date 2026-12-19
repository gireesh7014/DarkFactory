"""Windows adapter for the teammate's dispatcher. Keep every run under infrastructure."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import bootstrap
import checkout_history
import packet
import quota_acp

FACTORY = bootstrap.ROOT.parent / "factory"
sys.path.insert(0, str(FACTORY))
import prepare
import sequence
from practice_seats import band
from protocol_review import checker
from stage_gate import history, messages, require, verify_git, git
from workspace import write_once

RUNS = bootstrap.LOCAL / "runs"
OPENCODE = Path(os.getenv("APPDATA", ".")) / "npm/node_modules/@opencode/cli/bin/opencode.exe"
PRIMARY = "opencode/deepseek-v4.1-flash-free"
PROVIDERS = {"opencode": "OpenCode (hosted)", "openrouter": "OpenRouter (hosted)",
             "github-copilot": "GitHub Copilot (hosted)"}
PROVIDER_TIMEOUTS = {"timeout":120000, "headerTimeout":45000, "chunkTimeout":45000}

original_task=sequence.task


class Sequence(sequence.Sequence):
    def dispatch(self, binding, n):
        # A reserved file alone cannot establish that BAND delivered the user task.
        super().dispatch(binding,n)
        for delay in (0,1,3):
            time.sleep(delay)
            rows=sequence.history(band,binding["room"])
            if save_dispatch_evidence(self,binding,n,rows):
                return
        raise ValueError("Reserved dispatch not verified in BAND. Never send it again.")

    def inspect(self, rows, binding, *, packaged=False):
        if not packaged and not self.issued() and not messages(rows, binding["agents"]):
            verify_empty_checkout(self)
            return []
        original=sequence.close_stage
        try:
            sequence.close_stage=checker(self.repo)
            return super().inspect(rows,binding,packaged=packaged)
        finally:
            sequence.close_stage=original


def save_dispatch_evidence(seq,binding,n,rows):
    events=messages(rows,binding["agents"])
    users=[e for e in events if e.sender=="User"]
    if len(users)<n:
        return False
    require(len(users)==n,"Unexpected human input in room")
    raw=sorted((r for r in rows if r["sender_type"]=="User"),key=lambda r:r["inserted_at"])
    for i,(event,row) in enumerate(zip(users,raw,strict=True),1):
        body=seq.receipt(i).read_text("utf-8").strip()
        require(row["chat_id"]==binding["room"] and row["sender_id"]==binding["owner"]
                and event.targets=={"Coordinator"} and event.text==body
                and body.startswith(f"DISPATCH stage {i}\n"),"Dispatch identity, target or text differs")
    evidence=dict(stage=n,room=binding["room"],id=raw[-1]["id"],time=users[-1].time.isoformat(),
                  sha256=hashlib.sha256(users[-1].text.encode()).hexdigest())
    write_once(seq.checks/f"dispatch-{n}.json",json.dumps(evidence).encode())
    return True


def terminal_block(event):
    header=event.text.partition("\n")[0]
    if event.sender=="User":
        return False
    if re.match(r"^[\W_]*(?:NOTE\b[\W_]*)?BLOCKED(?![A-Za-z0-9])",header,re.I):
        return True
    return event.sender=="Coordinator" and bool(re.search(
        r"\bstage\s+[1-4]\s+(?:is|status:)\s+[*_\x60]*blocked\b",header,re.I))


def dispatch_messages(rows, agents):
    """Stop the operator on a formatted blocker without rewriting the evidence."""
    events = messages(rows, agents)
    for event in events:
        require(not terminal_block(event),"Agent reported BLOCKED. No further dispatch.")
    return events


@contextmanager
def operator_lock(root):
    """Hold one process lock for this room. The OS releases it on exit."""
    with (root/"operator.lock").open("a+b") as handle:
        if not handle.tell():
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("An operator already owns this run, or locking failed") from exc
        yield


def resume_toy(seq, binding):
    """Reattach only to delivered tasks. Never replay a missing or uncertain send."""
    launch=json.loads((seq.root/"launch.json").read_bytes())
    n=seq.issued()
    require(seq.track==launch["track"]=="toy" and 1<=n<=launch["through"]<=4,
            "Only an already dispatched Toy rehearsal can be observed")
    require(not (seq.root/"interrupted.json").exists(),"Archived run")
    rows=history(band,binding["room"])
    events=dispatch_messages(rows,binding["agents"])
    users=[e for e in events if e.sender=="User"]
    require(len(users)==n, "Dispatch count differs. Never resend.")
    for i,event in enumerate(users,1):
        proof=packet.dispatch_evidence(seq.root,i)
        require(proof is not None and event.targets=={"Coordinator"}
                and event.text==seq.receipt(i).read_text("utf-8").strip()
                and event.time==datetime.fromisoformat(proof["time"])
                and any(row["id"]==proof["id"] and row["sender_id"]==binding["owner"]
                        and row["chat_id"]==binding["room"] and row["sender_type"]=="User"
                        and datetime.fromisoformat(row["inserted_at"])==event.time for row in rows),
                "Dispatch receipt does not match BAND. Never resend.")
    elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(launch["started"])).total_seconds()
    require(0<=elapsed<14400,"Original observation window has expired")
    print(f"Observing delivered Toy stage {n}. No task repeated.",flush=True)
    run_dispatcher(seq,binding,launch["through"],14400-elapsed)


def run_dispatcher(seq, binding, through, timeout=14400):
    """Keep the guard local to the single operator process and preserve the original stage checks."""
    previous, read_history = sequence.messages, sequence.history

    def read_room(client, room):
        # Re-read the entire history after a transient CLI failure. Never retry a send.
        for delay in (2, 5, None):
            try:
                return read_history(client, room)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if delay is None:
                    raise
                time.sleep(delay)

    try:
        sequence.messages = dispatch_messages
        sequence.history = read_room
        seq.run(binding, through, timeout)
    finally:
        sequence.messages = previous
        sequence.history = read_history


def windows_task(track,n,kickoff,repo,command):
    basic=original_task(track,n,kickoff,repo,command.replace("../../check_stage.sh","band_check.sh"))
    basic=basic.replace("Use direct room text. On Windows send each message as a single inline string using Python subprocess with an argument list and shell=False.",
                        "Use band_packet.py for all room messages; never call band send directly. The local packet helper handles Windows quoting and directed BAND delivery.")
    boundary = ("This is the first stage. No previous ACCEPT or FINAL exists or is required. "
                "EMPTY is the starting state at assignment only. A READY or FIXED commit is expected afterwards."
                if n==1 else
                f"Verify the ACCEPT and separate FINAL for stage {n-1} before this dispatch. "
                "A subsequent review or repair in this stage needs no new dispatch.")
    return basic+f"""

{boundary}
Windows. Each seat first runs python -B band_packet.py STATE {n} for instructions, Git and receipts. Repeat before any handoff, review, HOLD or BLOCK. Compare with the latest room. Notifications can lag. Read multipart deliveries with INBOX before reporting missing parts. Both ACKs confirm assembly.
Use Write only for your own message body at the result root. Coordinator writes band-ASSIGN.txt then runs python -B band_packet.py ASSIGN {n} 1 for plan 1. Implementer writes band-IACK.txt and runs python -B band_packet.py IACK {n} 1. Reviewer writes band-RACK.txt and runs python -B band_packet.py RACK {n} 1. Use the actual plan number. See STATE for other exact filenames and flags. Never put text inline. The helper supplies mentions, headers and the complete dispatch and spec on ASSIGN, READY and FIXED. Keep scratch work under checks. End silently after sending. Begin all other text with NOTE.
For other messages only, use Write for band-coordinator.txt, band-implementer.txt or band-reviewer.txt according to your own role. Start with NOTE, STATUS, BLOCK, HOLD or BLOCKED. Then run python -B band_packet.py NOTE sender recipient using lowercase role names, for example python -B band_packet.py NOTE reviewer coordinator. Add a second role as needed. Never put handles in shell commands.
Keep every shell command strictly plain ASCII: no em/en dashes (U+2013, U+2014) or curly quotes (U+2018, U+2019, U+201C, U+201D) in git commit -m, python -c, echo, or any other shell argument. OpenCode on Windows denies shell commands containing those characters with Permission denied: external_directory, and PowerShell 5.1 alters them. Put non-ASCII or long text in UTF-8 files with Write (for example band-ASSIGN.txt or a commit message file with git commit -F).
No amends. Freeze writes on READY or FIXED. A matching REJECT authorizes a separate repair commit. Review the new FIXED revision. Respect HOLD and repair limits. Use python -B for tests. Leave operator files unchanged."""


def shell_file():
    original = (FACTORY / "check_stage.sh").read_text("utf-8")
    start, end = original.index('if [[ -x "$root/venv'), original.index('run="$(date')
    return (original[:start] + 'source "$root/../../../env.sh"\npython="$infra/.local/venv/bin/python"\n'
            + original[end:]).encode()


def options(seq, model):
    rules = [{"action": a, "resource": "*", "effect": "deny"}
             for a in ("question", "skill", "subagent", "websearch", "external_directory")]
    for path in (seq.kickoff, seq.checks):
        rules.append({"action": "external_directory", "resource": path.as_posix()+"/*",
                      "effect": "allow"})
    for pattern in ("*.env", "*.env.*", "opencode.json"):
        rules.append({"action": "read", "resource": pattern, "effect": "deny"})
    rules.append({"action": "edit", "resource": "opencode.json", "effect": "deny"})
    for helper in ("band_packet.py", "band_check.sh"):
        rules.append({"action": "edit", "resource": helper, "effect": "deny"})
    config={"model":model,"permissions":rules}
    # Do not retrofit a new policy onto an existing room or break a verified reattachment.
    marker=seq.root/"provider-timeouts.json"
    if marker.exists():
        require(not marker.is_symlink() and json.loads(marker.read_bytes())==PROVIDER_TIMEOUTS,
                "Unexpected provider time limits")
        config["providers"]={name:{"settings":dict(PROVIDER_TIMEOUTS)} for name in PROVIDERS}
    return config


def checkout_tools(seq):
    # Two ignored operator commands, available from the project's own working
    # directory. Stage folders remain self-contained and untouched.
    # Move into the run root before the upstream wrapper reads track.txt.
    wrapper=shell_file().replace(b'root="$PWD"', b'cd ../..\nroot="$PWD"', 1)
    return {"band_packet.py":(bootstrap.ROOT/"packet.py").read_bytes(), "band_check.sh":wrapper}


def verify_tools(seq):
    for name,content in checkout_tools(seq).items():
        path=seq.repo/name
        require(not path.is_symlink() and path.read_bytes()==content, "Checkout helper mismatch")
        subprocess.run(["git","-C",seq.repo,"check-ignore","-q","--",name],check=True)


def install_transport(seq):
    require(not seq.issued() and not (seq.root/"launch.json").exists()
            and not seq.binding.exists(),"Already attempted or bound")
    verify_git(seq.repo,[])
    files=checkout_tools(seq)
    with (seq.repo/".git/info/exclude").open("a", encoding="utf-8") as out:
        for name in [*files,*packet.DRAFTS,*packet.NOTE_DRAFTS]:
            out.write("/"+name+"\n")
    for name,data in files.items():
        write_once(seq.repo/name,data)
    verify_empty_checkout(seq)


def verify_empty_checkout(seq):
    """Before the first dispatch, allow only the exact operator distribution and Git metadata."""
    repo=seq.repo
    if not (repo/"band_packet.py").is_file():
        return verify_git(repo,[])
    verify_tools(seq)
    config=repo/"opencode.json"
    require(not config.is_symlink() and json.loads(config.read_bytes())==
            options(seq,seq.seats["coordinator"]["model"]), "Unexpected runtime configuration")
    require({p.name for p in repo.iterdir()}=={".git","opencode.json",*checkout_tools(seq)}
            and (repo/".git").is_dir() and not (repo/".git").is_symlink()
            and not git(repo,"rev-list","--all","--max-count=1")
            and not git(repo,"ls-files")
            and not git(repo,"status","--porcelain","-uall"),
            "Stage 1 requires an empty repository with only verified operator tooling")


def setup(seq, track, model, owner, auto=False, *, parked=None):
    require(re.fullmatch(r"opencode/[\w.-]+-free|openrouter/[\w./-]+:free|github-copilot/auto", model),
            "Only explicitly free routes or previously verified included Copilot access")
    provider = PROVIDERS[model.split("/")[0]]
    if auto:
        require(model in quota_acp.ROUTES, "Select a tested provider route")
        remaining = quota_acp.ROUTES[quota_acp.ROUTES.index(model)+1:]
        if remaining:
            provider += ". On pre-output quota errors, OpenCode uses " + " then ".join(
                remaining) + " (included allowance only)."
        else:
            provider += ". OpenCode uses included Copilot Auto allowance only. No further fallback."
    seats = {r: dict(handle=f"@{owner}/{seq.root.name}-{r}", harness="OpenCode",
                     model=model, provider=provider, effort="high" if model==PRIMARY else "") for r in prepare.ROLES}
    if parked is not None:
        require(track=="toy", "Parked seats are for fresh Toy practice only")
        for role,seat in seats.items():
            seat.update(handle=parked[role]["handle"],effort=parked[role]["effort"])
    initialize_result(seq,track,seats,auto)


def initialize_result(seq,track,seats,auto):
    """Only create new release, Git, mandate and runtime files. No transcripts or old data."""
    model=seats["coordinator"]["model"]
    require(all(seat["model"]==model for seat in seats.values()),"Expected a single tested configuration")
    if auto:
        require(model in quota_acp.ROUTES,"Use only the approved free or included models")
    seq.initialize(track, seats)
    checkout_history.install(seq.repo)
    if auto:
        write_once(seq.root/"routes.json",json.dumps(dict(routes=quota_acp.ROUTES,
            sha256=hashlib.sha256(Path(quota_acp.__file__).read_bytes()).hexdigest())).encode())
    (seq.root/"check_stage.sh").write_bytes(shell_file())
    for key, value in (("user.name","Implementer"), ("user.email","implementer@example.test")):
        subprocess.run(["git", "-C", seq.repo, "config", "--local", key, value], check=True)
    with (seq.repo/".git/info/exclude").open("a", encoding="utf-8") as out:
        out.write("\n/opencode.json\n")
    write_once(seq.root/"provider-timeouts.json",json.dumps(PROVIDER_TIMEOUTS).encode())
    write_once(seq.repo/"opencode.json", json.dumps(options(seq, model), indent=2).encode())
    verify_git(seq.repo, [])
    for name, data in prepare.render(seats).items():
        print(name, hashlib.sha256(data).hexdigest())


def session(seq, role):
    return seq.seats[role]["handle"].split("/")[-1]


def runtime(seq,role):
    path=seq.root/"routes.json"
    if not path.exists():
        require("pre-output quota" not in seq.seats[role]["provider"] and
                "No further fallback" not in seq.seats[role]["provider"],"Missing route file")
        return ["--spawn-command",str(OPENCODE)]
    config=json.loads(path.read_bytes())
    script=Path(quota_acp.__file__).resolve()
    require(config["routes"]==list(quota_acp.ROUTES) and
            config["sha256"]==hashlib.sha256(script.read_bytes()).hexdigest(),
            "Provider adapter changed after setup")
    return ["--spawn-command",sys.executable,"--spawn-arg=-B","--spawn-arg",str(script),
            "--spawn-arg",role,"--spawn-arg",seq.root.name,"--spawn-arg","acp"]


def configure(seq, dry):
    require(OPENCODE.is_file(), "OpenCode 2 executable missing")
    existing = band("list")
    verify_empty_checkout(seq)
    require(all(f"[{session(seq,r)}]" not in existing and
                seq.seats[r]["handle"][1:]+" " not in existing for r in prepare.ROLES),
            "Existing seats. Preserve them and check this run.")
    for role in prepare.ROLES:
        key = session(seq, role)
        display = role.title()+" "+seq.root.name.upper()
        args = ["band","agent","create","--session",key,"--name",display,"--handle",key,
                "--description",f"Private {seq.root.name} {role}", "--transport","opencode",
                *runtime(seq,role),"--cwd",str(seq.repo),"--spawn-cwd",str(seq.repo),
                "--runtime-model",seq.seats[role]["model"],"--git-author-name",role.title(),
                "--git-author-email",role+"@example.test","--json"]
        args.append("--dry-run" if dry else "--instructions-stdin")
        content = (seq.root/"mandates"/(role+".md")).read_bytes()
        for attempt in range(4):
            p = subprocess.run(args, input=None if dry else content, capture_output=True, timeout=120)
            # OpenCode can populate the Auto option after BAND reads the initial catalog.
            # Only retry this specific validation error, never a timeout or a registered seat.
            if (not p.returncode or attempt==3 or
                    b'is not offered by this session' not in p.stderr):
                break
            if not dry:
                current=band("list")
                if f"[{key}]" in current or seq.seats[role]["handle"][1:]+" " in current:
                    break
            print(key, "waiting for model catalog",flush=True)
            time.sleep(3)
        if p.returncode:
            raise ValueError(f"{key} setup failed: {p.stderr.decode('utf-8','replace')[:220]}")
        result = json.loads(p.stdout)
        require(result["ok"] and (dry or result["instructions_saved"]), "Seat setup incomplete")
        if not dry:
            grants = ["--session",key,"agent","access","set","--chats","own"]
            for name in ("send_as_owner","credentials","files_outside_workspace",
                         "manage_agent_runtimes","create_hosted_agents","manage_teams",
                         "routines","provider_programs","integrations","manage_chat_people",
                         "delete_chats","manage_chat_agents","create_chats"):
                on = (role=="coordinator" and name in ("manage_chat_people","manage_chat_agents","create_chats"))
                grants.extend(["--grant", name+("=on" if on else "=off")])
            band(*grants)
        print(key, "probe passed" if dry else "created", flush=True)


def new_room(seq):
    marker = seq.root/"new-room.txt"
    require(not marker.exists() and not seq.binding.exists() and not seq.issued(), "Room exists")
    owner = json.loads(band("whoami","--json"))
    command = ["--session",session(seq,"coordinator"),"chat"]
    with marker.open("x") as out:
        room = band(*command,"new","--with",seq.seats["implementer"]["handle"][1:],
                    "--with",seq.seats["reviewer"]["handle"][1:])
        require(re.fullmatch("[a-f0-9-]{36}",room), "Check BAND before any further action")
        out.write(room+"\n")
    band(*command,"add",room,owner["id"])
    band("room","rename",room,"Dark Factory - "+seq.track.title()+" "+seq.root.name)
    print("Private room prepared. No dispatch.")


def sync_effort(seq):
    """Copy BAND's actual default effort to unused mandates before first binding."""
    require(not seq.binding.exists() and not seq.issued(), "Already bound or dispatched")
    verify_empty_checkout(seq)
    room=(seq.root/"new-room.txt").read_text().strip()
    require(not history(band,room), "Room already has messages")
    for role,seat in seq.seats.items():
        args=["--session",session(seq,role),"runtime"]
        thread=json.loads(band(*args,"template","show","--reveal","--json"))["template"]["thread"]
        live=json.loads(band(*args,"settings","--host-session","default-"+room))
        require((live.get("model") or thread.get("model"))==seat["model"],"Unexpected model")
        seat["effort"]=live.get("reasoning_effort") or thread.get("reasoning_effort") or ""
    rendered=prepare.render(seq.seats)
    for role in seq.seats:
        data=rendered[role+".md"]
        subprocess.run(["band","--session",session(seq,role),"agent","instructions","set",
                        "--instructions-stdin"],input=data,check=True,capture_output=True,timeout=60)
    for name,data in rendered.items():
        (seq.root/"mandates"/name).write_bytes(data)
        print(name, hashlib.sha256(data).hexdigest())
    (seq.root/"seats.json").write_text(json.dumps(seq.seats,indent=2),encoding="utf-8")
    seq.check_inputs()


def evidence(seq, binding):
    rows = history(band, binding["room"])
    events = messages(rows, binding["agents"])
    print("Text messages", len(events), "dispatches",seq.issued())
    for event in events[-10:]:
        hdr = event.text.partition("\n")[0]
        match = re.match(r"^(DISPATCH|ASSIGN|ACK|READY|FIXED|ACCEPT|REJECT|FINAL|BLOCKED|BLOCK|HOLD|STATUS)\b",hdr)
        print(event.time.isoformat(),event.sender,match[1] if match else "text",
              "chars",len(event.text),"mentions",sorted(event.targets))
    for role in prepare.ROLES:
        data = json.loads(band("--session",session(seq,role),"permissions","list","--json"))
        if isinstance(data,dict):
            data = data["value"]
        print(role,"pending",sum(x["status"]=="pending" and x["request"]["chat_id"]==binding["room"] for x in data))


def local_progress(seq):
    """Summarize cached receipts only. Never authorize, post or poll a stage."""
    print("Local evidence only. BAND history and the stage checker decide completion.")
    issued=seq.issued()
    for n in range(1,issued+1):
        sent=packet.dispatch_evidence(seq.root,n)
        require(sent is not None, f"Stage {n} has an unconfirmed dispatch. Do not replay.")
        rows=packet.confirmed(seq.root,n)
        active=[r for r in rows if r["action"] not in ("IACK","RACK")]
        last=active[-1] if active else {}
        action=last.get("action","DISPATCH")
        when=last.get("delivered",sent["time"])
        print(f"Stage {n}  {action}  {when}")
        if action in ("ACCEPT","FINAL"):
            require(len(active)>=2 and (action!="FINAL" or len(active)>=3),
                    "Incomplete review receipts")
            accepted=active[-2] if action=="FINAL" else last
            ready=active[-3] if action=="FINAL" else active[-2]
            require(ready["action"] in ("READY","FIXED") and accepted["action"]=="ACCEPT"
                    and ready["plan"]==accepted["plan"]==last["plan"]
                    and ready["commit"]==accepted["commit"]==last["commit"]
                    and last["report"]==accepted["report"],"Mismatched review receipts")
            packet.check_report(seq.root,n,last["commit"],last["report"],ready["delivered"])
            report=json.loads((seq.checks/last["report"]/"report.json").read_bytes())
            require(datetime.fromisoformat(report["finished_at"])<=datetime.fromisoformat(accepted["delivered"]),
                    "Report completed after acceptance")
            passed=sum(v["passed"] for v in report["checks"].values())
            total=sum(v["collected"] for v in report["checks"].values())
            print(f"  {last['commit'][:10]}  isolated {passed}/{total}  {last['report']}")
        if n==issued and action!="FINAL":
            owner={"DISPATCH":"Coordinator assignment","ASSIGN":"Implementer delivery",
                   "READY":"Reviewer verdict","REJECT":"Implementer repair",
                   "FIXED":"Reviewer recheck","ACCEPT":"Coordinator FINAL"}
            print("  Awaiting",owner.get(action,"room evidence"),"in the receipt log.")
            print("  Do not resend a task or supply a verdict.")


def metering(seq,binding):
    """Keep only per-seat totals from the OpenCode 2 sessions bound to this room."""
    from practice_usage import assistant_records
    from usage import totals
    room=binding["room"]
    summary={}
    seen=set()
    for role in prepare.ROLES:
        state=band("--session",session(seq,role),"status")
        sessions=set(re.findall(rf"room={re.escape(room)} uuid=(ses_\w+)",state))
        if len(sessions)!=1:
            summary[role]={"observation":"No unique bound session"}
            continue
        sid=sessions.pop()
        require(sid not in seen,"Overlapping usage records")
        seen.add(sid)
        data=subprocess.run([OPENCODE,"session","export","--sanitize",sid],cwd=seq.repo,
                            capture_output=True,timeout=60)
        if data.returncode:
            summary[role]={"observation":"Session not available for export"}
            continue
        rows=list(assistant_records(json.loads(data.stdout)["messages"]))
        summary[role]=totals(rows) if rows else {"observation":"No assistant messages yet"}
        summary[role]["session_hash"]=hashlib.sha256(sid.encode()).hexdigest()
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S-%fZ")
    write_once(seq.root/"metering"/f"{stamp}.json",json.dumps(summary,indent=2).encode())
    for role,values in summary.items():
        print(role,dict((k,v) for k,v in values.items() if k!="session_hash"))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("name")
    sub=cli.add_subparsers(dest="action",required=True)
    init=sub.add_parser("init")
    init.add_argument("--track",required=True,choices=["toy","exposure"])
    init.add_argument("--model",default=PRIMARY)
    init.add_argument("--auto",action="store_true",help="Only with paid Copilot overage disabled")
    run=sub.add_parser("run")
    sub.add_parser("resume-toy",help="Observe a verified Toy dispatch after the operator exited")
    sub.add_parser("progress",help="Read local dispatch, handoff and report receipts offline")
    run.add_argument("--track",required=True,choices=["toy","exposure"])
    run.add_argument("--through",required=True,type=int,choices=range(1,5))
    for action in ("probe","create","room","sync-effort","bind","watch","audit","status","meter","transport"):
        sub.add_parser(action)
    args=cli.parse_args()
    require(re.fullmatch(r"[a-z][a-z0-9-]{1,14}",args.name), "Use a short, unique run name")
    seq=Sequence(RUNS/args.name)
    if args.action=="init":
        owner=json.loads(band("whoami","--json"))["handle"].lstrip("@")
        setup(seq,args.track,args.model,owner,args.auto)
        return
    check=seq.check_inputs()
    for name,data in prepare.render(seq.seats).items():
        require((seq.root/"mandates"/name).read_bytes()==data, "Mandate has changed")
    require((seq.root/"check_stage.sh").read_bytes()==shell_file(),"Check wrapper changed")
    if args.action in ("probe","create"):
        configure(seq,args.action=="probe")
    elif args.action=="room":
        new_room(seq)
    elif args.action=="sync-effort":
        sync_effort(seq)
    elif args.action=="transport":
        install_transport(seq)
    elif args.action=="bind":
        require(not seq.binding.exists() and not seq.issued(),"Already bound or dispatched")
        room=(seq.root/"new-room.txt").read_text().strip()
        binding=seq.preflight(room)
        seq.inspect(history(band,room),binding)
        with seq.binding.open("x") as out:
            json.dump(binding,out)
        print("Empty room and all three seats verified.")
    else:
        binding=json.loads(seq.binding.read_bytes())
        if args.action=="progress":
            local_progress(seq)
        elif args.action=="watch":
            evidence(seq,binding)
        elif args.action=="meter":
            metering(seq,binding)
        elif args.action=="audit":
            # BAND requires unique display names. Match the actual suffix in the export.
            from room_audit import validate_export
            problems=check.check_repo(seq.repo,seq.track)
            require(not problems,"\n".join(problems))
            doc=json.loads((seq.repo/"room.json").read_bytes())
            validate_export(doc,binding["room"])
            names,_=check.parse_room(doc)
            require(set(names)==set(binding["agents"].values()),"Export roster differs from binding")
            for role in seq.seats:
                display=names[binding["agents"][role.title()]]
                slug=re.sub(r"[^a-z0-9]+","-",display.lower()).strip("-")
                require(slug and slug.split("-")[0]==role,"Unexpected display name")
                target=seq.repo/"mandates"/f"{slug}.md"
                require(target.read_bytes()==(seq.root/"mandates"/f"{role}.md").read_bytes(),
                        f"{role} mandate differs from the run")
            seq.inspect(doc["messages"],binding,packaged=True)
            print("Offline gates, full export and stage evidence passed")
        elif args.action=="status":
            finals=seq.inspect(history(band,binding["room"]),binding)
            print("Verified",len(finals),"stages")
        elif args.action in ("run","resume-toy"):
            require(not (seq.root/"drill.txt").exists(),"Diagnostic room. No stage dispatch permitted.")
            if args.action=="run":
                require(args.track==seq.track, "Wrong track")
            for role in prepare.ROLES:
                cmd=runtime(seq,role)
                tmpl=json.loads(band("--session",session(seq,role),"runtime","template","show",
                                     "--reveal","--json"))["template"]
                require(Path(tmpl["spawn_command"]).resolve()==Path(cmd[1]).resolve(),
                        "Unexpected runtime executable")
                if len(cmd)>2:
                    require(tmpl["spawn_args"]==["-B",cmd[4],role,seq.root.name,"acp"], "Unexpected runtime arguments")
            require((seq.root/"new-room.txt").read_text().strip()==binding["room"],"Wrong room")
            require(json.loads((seq.repo/"opencode.json").read_bytes())==
                    options(seq,seq.seats["coordinator"]["model"]), "Check runtime policies")
            verify_tools(seq)
            checkout_history.verify(seq.repo)
            sequence.task=windows_task
            with operator_lock(seq.root):
                if args.action=="resume-toy":
                    return resume_toy(seq,binding)
                require(not seq.issued(), "A dispatch attempt exists. Observe without replay.")
                verify_empty_checkout(seq)
                with (seq.root/"launch.json").open("x") as log:
                    json.dump(dict(through=args.through,track=args.track,
                                   started=datetime.now(timezone.utc).isoformat()),log)
                run_dispatcher(seq,binding,args.through)


if __name__=="__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(f"Command failed with exit {exc.returncode}. {str(exc.stderr or '')[:180]}")
    except (ValueError,OSError,KeyError) as exc:
        sys.exit(f"Stopped: {exc}")
