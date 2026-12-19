"""Agent-invoked BAND transport. No background jobs, decisions or human dispatches."""
import argparse
import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


SENDERS = {"ASSIGN":"coordinator", "READY":"implementer", "FIXED":"implementer",
           "REJECT":"reviewer", "ACCEPT":"reviewer", "FINAL":"coordinator",
           "IACK":"implementer", "RACK":"reviewer"}
# Reserve the literal placeholder used by older seat prompts as well. It is
# never read or sent. Do not ignore arbitrary text files or stage content.
DRAFTS = tuple(f"band-{action}.txt" for action in SENDERS) + ("band-ACTION.txt",)
ROLES = ("coordinator","implementer","reviewer")
NOTE_DRAFTS = tuple(f"band-{role}.txt" for role in ROLES)


def check_note(action, note):
    """Require the seat's own evidence in one message before returning write ownership."""
    labels = {"REJECT":("Clause", "Repro", "Expected", "Actual", "Regression"),
              "FIXED":("Defect", "Before", "After", "Regression")}.get(action, ())
    missing = [name for name in labels
               if not re.search(rf"(?im)^[ \t]*{name}:[ \t]*\S", note)]
    if missing:
        raise ValueError("Nothing sent. Supply a line with evidence for each label: " +
                         ", ".join(label+":" for label in labels))


def split_lines(text, limit=9500):
    lines=text.split("\n")
    parts=[]
    while len("\n".join(lines))>limit:
        size=cut=0
        for i,line in enumerate(lines):
            size+=len(line)+1
            if size>limit:
                break
            if line and line.rstrip()==line:
                cut=i+1
        if not cut:
            raise ValueError("Cannot split long line losslessly")
        parts.append("\n".join(lines[:cut]))
        lines=lines[cut:]
    parts.append("\n".join(lines))
    return parts


def format_parts(seats, action, stage, plan, note, commit=None, tree=None, report=None, payload=None):
    sender=SENDERS[action]
    ack=action in ("IACK","RACK")
    names=[r for r in ("coordinator","implementer","reviewer") if r!=sender]
    if action in ("READY","FIXED"):
        names.reverse()
    if ack:
        names=["coordinator"]
    mentions=" ".join(seats[r]["handle"] for r in names)
    header=f"{mentions} {'ACK' if ack else action} stage {stage} plan {plan}"
    if not note.strip():
        raise ValueError("The seat must supply its own message")
    check_note(action, note)
    if action in ("READY","FIXED","REJECT","ACCEPT","FINAL"):
        if not re.fullmatch("[0-9a-f]{40}",commit or ""):
            raise ValueError("Supply the actual full commit with --commit")
        header+=f" commit {commit}"
    if action=="FINAL":
        if not re.fullmatch("[0-9a-f]{40}",tree or ""):
            raise ValueError("Supply the actual full folder tree with --tree")
        header+=f" tree {tree}"
    if action in ("ACCEPT","FINAL"):
        if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}",report or ""):
            raise ValueError("Supply the report directory name with --report")
        header+=f" report {report}"
    if action in ("ASSIGN","READY","FIXED"):
        if not payload:
            raise ValueError("Full handoff required")
        body=note.strip()+"\n\n"+payload
        parts=split_lines(body)
        if len(parts)>1:
            key=hashlib.sha256((header+"\n"+body).encode()).hexdigest()[:16]
            notice=(f"BAND may notify you before all parts appear. First run python -B band_packet.py "
                    f"INBOX {stage} --packet {key} to wait for and read this entire directed BAND delivery. "
                    "Use --part N if truncated. Check STATE and both ACKs before reporting a missing part. "
                    "Begin clarification messages with NOTE.\n")
            parts=split_lines(notice+body)
        return [f"{header} part {i}/{len(parts)}\n{part}" for i,part in enumerate(parts,1)]
    return [header+"\n"+note.strip()]


def receipt_row(base, stage, header, **verified):
    """Cache the exact sent header, without body text, credentials or strategy."""
    path=base/"band-work/checks"/f"headers-{stage}.jsonl"
    row={"time":datetime.now(timezone.utc).isoformat(),"header":header,**verified}
    with path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(row)+"\n")


def draft(repo, action):
    path=repo/f"band-{action}.txt"
    if (path.is_symlink() or not path.is_file() or path.resolve().parent!=repo.resolve()
            or path.stat().st_nlink!=1 or not 0<path.stat().st_size<=32000):
        raise ValueError(f"Use the Write tool to create a plain UTF-8 {path.name} at the result root (1 to 32000 bytes)")
    data=path.read_text("utf-8-sig").strip()
    if (not data or "\0" in data or data.startswith("@") or
            re.search(r"(?im)^(?:DISPATCH|ASSIGN|READY|FIXED|REJECT|ACCEPT|FINAL) stage \d",data)):
        raise ValueError(f"{path.name} needs only your own message body. Omit handles, headers, dispatch and spec.")
    return data


def confirmed(base, stage):
    path=base/"band-work/checks"/f"headers-{stage}.jsonl"
    rows=[json.loads(line) for line in path.read_text("utf-8").splitlines()] if path.exists() else []
    return [row for row in rows if row.get("complete") and row.get("ids")]


def dispatch_evidence(base,stage):
    path=base/"band-work/checks"/f"dispatch-{stage}.json"
    if not path.is_file():
        return None
    row=json.loads(path.read_bytes())
    binding=json.loads((base/"room.json").read_bytes())
    content=(base/f"dispatch-{stage}.txt").read_text("utf-8").strip()
    if (row["stage"]!=stage or row["room"]!=binding["room"] or not row["id"]
            or not datetime.fromisoformat(row["time"]).tzinfo or
            row["sha256"]!=hashlib.sha256(content.encode()).hexdigest()):
        raise ValueError("Dispatch receipt differs from this room, stage or task")
    return row


def archive_parts(checks, parts, matched):
    """Save only text already delivered and verified in BAND, never an unsent draft."""
    if len(parts)==1:
        return {}
    key=re.search(r" INBOX [1-4] --packet ([a-f0-9]{16}) ",parts[0])[1]
    data=json.dumps([{"id":m["id"],"text":m["content"]} for m in matched],
                    ensure_ascii=False).encode()
    path=checks/f"inbox-{key}.json"
    with path.open("xb") as f:
        f.write(data)
    return dict(packet=key,digest=hashlib.sha256(data).hexdigest())


def inbox(base,stage,key,number=None):
    if not re.fullmatch("[a-f0-9]{16}",key or ""):
        raise ValueError("Use the exact INBOX command printed in part one")
    for attempt in range(41):
        rows=confirmed(base,stage)
        found=next((r for r in rows if r.get("packet")==key),None)
        if found:
            if any(r["plan"]>found["plan"] for r in rows):
                raise ValueError("This plan was superseded. Check STATE.")
            data=(base/"band-work/checks"/f"inbox-{key}.json").read_bytes()
            if hashlib.sha256(data).hexdigest()!=found["digest"]:
                raise ValueError("BAND delivery cache changed")
            items=json.loads(data)
            if [m["id"] for m in items]!=found["ids"]:
                raise ValueError("BAND message IDs changed")
            if number is not None:
                if not 1<=number<=len(items):
                    raise ValueError("Part out of range")
                return [items[number-1]["text"]]
            return [m["text"] for m in items]
        if attempt<40:
            time.sleep(1)
    raise ValueError("No verified delivery yet. Check the live room before reporting a missing part.")


def validate_action(action, stage, plan, rows, commit, report):
    """Guard transport order. Only the seats can decide and send a verdict."""
    if any(r["plan"]>plan for r in rows):
        raise ValueError("This plan was replaced. Check STATE.")
    active=[r for r in rows if r["plan"]==plan]
    if action in ("IACK","RACK"):
        if not active or any(r["action"]==action for r in active):
            raise ValueError("Wait for the complete assignment or check the existing ACK in STATE")
        return
    last=next((r for r in reversed(active) if r["action"] not in ("IACK","RACK")),None)
    prior=last["action"] if last else None
    transitions={None:{"ASSIGN"}, "ASSIGN":{"READY"}, "READY":{"ACCEPT","REJECT"},
                 "REJECT":{"FIXED"}, "FIXED":{"ACCEPT","REJECT"}, "ACCEPT":{"FINAL"}}
    if action not in transitions.get(prior,set()):
        raise ValueError(f"Last complete action for stage {stage} plan {plan} is {prior}. Check STATE and BAND before proceeding.")
    if action=="ASSIGN" and plan==2 and (not rows or any(r["action"] in ("FINAL","ACCEPT") for r in rows)):
        raise ValueError("No unresolved first plan")
    if action in ("REJECT","ACCEPT","FINAL") and last["commit"]!=commit:
        raise ValueError("Stale verdict or changed HEAD. Check STATE.")
    if action=="FIXED" and commit==last["commit"]:
        raise ValueError("A repair must be a new commit")
    if action=="FINAL" and report!=last["report"]:
        raise ValueError("FINAL must use the accepted report")
    if action=="REJECT" and sum(r["action"]=="REJECT" for r in active)>=3-plan:
        raise ValueError("Repair allowance exhausted. Follow the mandate's block procedure.")


def check_report(base, stage, commit, report, after):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}",report or ""):
        raise ValueError("Use the report directory name, not its path")
    checks=base/"band-work/checks"
    file=checks/report/"report.json"
    if not file.is_file() or file.is_symlink() or file.resolve().parent.parent!=checks.resolve():
        raise ValueError("Missing independent report")
    data=json.loads(file.read_bytes())
    if not (data.get("state")=="completed" and data.get("revision")==commit and
            data.get("track")== (base/"track.txt").read_text().strip() and
            data.get("mode")=="isolated" and data.get("highest_contiguous")==stage and
            data.get("implementation_stage")==data.get("claimed_stage")==str(stage) and
            data.get("stages")=={str(n):"pass" for n in range(1,stage+1)} and
            data.get("pytest_args")==[] and data.get("overshoot") is None and
            datetime.fromisoformat(after)<=datetime.fromisoformat(data["started_at"])<=
            datetime.fromisoformat(data["finished_at"])<=datetime.now(timezone.utc)):
        raise ValueError("Report must be a complete isolated pass on the current submitted revision after handoff")


def delivered(rows, binding, seats, role, parts):
    """Match actual BAND identifiers and the full directed bodies, in order."""
    id_by_handle={seats[k]["handle"]:binding["agents"][k.title()] for k in seats}
    expected=[]
    for part in parts:
        words=part.split(" ",2)
        targets=[]
        for word in words[:2]:
            if word not in id_by_handle:
                break
            targets.append("@[["+id_by_handle[word]+"]]")
        expected.append(" ".join(targets+[part.split(" ",len(targets))[-1]]).replace("\r\n","\n").strip())
    matched=[]
    for row in sorted(rows,key=lambda r:r["inserted_at"]):
        if (row["chat_id"]!=binding["room"] or row["message_type"]!="text"
                or row["sender_type"]!="Agent" or row["sender_id"]!=binding["agents"][role.title()]):
            continue
        content=row["content"].replace("\r\n","\n").strip()
        if content in expected:
            if len(matched)>=len(expected) or expected[len(matched)]!=content:
                raise ValueError("Conflicting or duplicated delivery. Verify room history.")
            matched.append(row)
    return matched if len(matched)==len(parts) else []


def room_rows(local,room):
    raw=subprocess.check_output(["band","--session",local,"room","messages",room,"--type","text","--json"],
                                stderr=subprocess.PIPE,timeout=45)
    doc=json.loads(raw)
    return doc["messages"]


def post(base, repo, binding, seats, local, args, parts, payload):
    stage,plan,action=args.stage,args.plan,args.action
    checks=base/"band-work/checks"
    rows=confirmed(base,stage)
    if action in ("IACK","RACK"):
        for _ in range(12):
            if any(r["action"]=="ASSIGN" and r["plan"]==plan for r in rows):
                break
            time.sleep(1)
            rows=confirmed(base,stage)
    validate_action(action,stage,plan,rows,args.commit,args.report)
    if action in ("ACCEPT","FINAL"):
        latest=next(r for r in reversed(rows) if r["action"] in ("READY","FIXED"))
        check_report(base,stage,args.commit,args.report,latest["delivered"])
    if action in ("ASSIGN","READY","FIXED","REJECT","ACCEPT","FINAL"):
        if subprocess.check_output(["git","status","--porcelain","-uall"],cwd=repo).strip():
            raise ValueError("Unexpected checkout changes. Check STATE and notify both peers.")
    if action=="FINAL":
        actual=subprocess.check_output(["git","rev-parse",f"HEAD:stage-{stage}"],cwd=repo,text=True).strip()
        if actual!=args.tree:
            raise ValueError("Wrong folder tree")
    if action=="ASSIGN" and stage>1:
        earlier=confirmed(base,stage-1)
        final=next((r for r in reversed(earlier) if r["action"]=="FINAL"),None)
        if not final or (plan==1 and subprocess.check_output(
                ["git","rev-parse","HEAD"],cwd=repo,text=True).strip()!=final["commit"]):
            raise ValueError("Previous FINAL or Git base mismatch")
    freeze=repo/".git/df-review"
    if action in ("REJECT","ACCEPT","FINAL") and freeze.read_text("ascii")!=args.commit:
        raise ValueError("The review does not match the frozen revision")
    if action=="FIXED":
        last=next(r for r in reversed(rows) if r["action"]=="REJECT")
        subprocess.run(["git","merge-base","--is-ancestor",last["commit"],args.commit],cwd=repo,check=True)
    token=action if action not in ("ACCEPT","REJECT") else "VERDICT"
    marker=checks/f"send-{stage}-{plan}-{token}-{args.commit or 'base'}.json"
    fingerprint=hashlib.sha256(json.dumps(parts,ensure_ascii=False).encode()).hexdigest()
    # Reserve before calling BAND. A timeout can mean that delivery already happened.
    try:
        with marker.open("x",encoding="utf-8") as out:
            json.dump({"sha256":fingerprint},out)
        fresh=True
    except FileExistsError:
        if json.loads(marker.read_bytes())["sha256"]!=fingerprint:
            raise ValueError("An earlier send is reserved. Never replace or replay it.")
        fresh=False
    if fresh:
        if action in ("READY","FIXED"):
            with freeze.open("x",encoding="ascii") as stream:
                stream.write(args.commit)
            if subprocess.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip()!=args.commit:
                raise ValueError("HEAD changed while starting review. Stop and check room history.")
        for i,text in enumerate(parts,1):
            try:
                row=subprocess.run(["band","--session",local,"send",binding["room"],text],
                                   shell=False,capture_output=True,timeout=90)
            except subprocess.TimeoutExpired:
                break
            if row.returncode:
                break
            print("Sent",action,i,"of",len(parts),flush=True)
    for delay in (0,1,3):
        time.sleep(delay)
        matched=delivered(room_rows(local,binding["room"]),binding,seats,SENDERS[action],parts)
        if matched:
            break
    else:
        raise ValueError("Delivery incomplete or unconfirmed. Check BAND. Repeating the same command only rechecks receipt.")
    if action=="ASSIGN":
        receipt=checks/f"assignment-{stage}-{plan}.txt"
        with receipt.open("x",encoding="utf-8",newline="\n") as out:
            out.write(payload)
    archived=archive_parts(checks,parts,matched)
    receipt_row(base,stage,parts[-1].partition("\n")[0],action=action,plan=plan,
                commit=args.commit,report=args.report,complete=True,
                ids=[m["id"] for m in matched],delivered=matched[-1]["inserted_at"],**archived)
    if action=="REJECT" or (action=="ASSIGN" and freeze.exists()):
        freeze.unlink()
    print("Verified delivery in BAND",action,len(parts),"part(s)")


def show_state(base, repo, stage):
    """Read local receipts and Git only. Room history is authoritative for delivery."""
    print(f"""Use Write with body only. No mentions, headers, dispatch or spec.
Coordinator: band-ASSIGN.txt or band-FINAL.txt
Implementer: band-IACK.txt for ACK, band-READY.txt or band-FIXED.txt
Reviewer: band-RACK.txt for ACK, band-REJECT.txt or band-ACCEPT.txt
Use only these exact ignored draft filenames. Keep scratch work in the checks root.
Run python -B band_packet.py ACTION {stage} PLAN with actual numbers. No inline notes.
ASSIGN, IACK (Implementer ACK), RACK (Reviewer ACK) take no flags.
READY, FIXED, REJECT, ACCEPT and FINAL require --commit HEAD after checking Git.
ACCEPT and FINAL also require --report RUN (directory name). FINAL also requires --tree HEAD.
REJECT needs separate lines beginning Clause:, Repro:, Expected:, Actual:, Regression:.
FIXED needs Defect:, Before:, After:, Regression: on separate lines.
Verify earlier room events and current assignment. Never follow stale notifications.
Do not repeat sent handoffs in chat. End silently. Begin discussion with NOTE.
Keep every shell command strictly plain ASCII (no em/en dashes or curly quotes; OpenCode on Windows denies them with external_directory). Use Write for UTF-8 draft files or git commit -F, and never call band send directly.""")
    def query(*args):
        p=subprocess.run(["git","-C",repo,*args],capture_output=True,text=True,timeout=15)
        if p.returncode and args[0]!="rev-parse":
            p.check_returncode()
        return p.stdout.strip() if not p.returncode else "(absent)"
    print("Current commit:",query("rev-parse","--verify","HEAD"))
    print("Stage folder tree:",query("rev-parse","--verify",f"HEAD:stage-{stage}"))
    print("Checkout:",query("status","--porcelain","-uall") or "clean")
    lock=repo/".git/df-review"
    if lock.is_file():
        print("Commit lock active at",lock.read_text("ascii"))
    rows=confirmed(base,stage)
    active=next((r for r in reversed(rows) if r["action"] not in ("IACK","RACK")),None)
    if active:
        print("Last confirmed action",active["action"],"plan",active["plan"],
              "commit",active["commit"],"report",active["report"])
        if active["action"]=="FIXED":
            print("This repair supersedes the rejected candidate. Recheck only this commit.")
        acks=[r["action"] for r in rows if r["action"] in ("IACK","RACK") and r["plan"]==active["plan"]]
        print("Verified ACKs for this plan:",", ".join(acks) or "none yet")
        if active.get("packet"):
            print("Read all verified BAND parts: python -B band_packet.py INBOX",stage,"--packet",active["packet"])
    else:
        print("No complete assignment recorded yet")
    print("Recent commits:")
    print(query("log","--all","-6","--format=%H %s"))
    print("BAND timeline. Check for any later HOLD or BLOCK in the room.")
    for n in range(max(1,stage-1),stage+1):
        original=dispatch_evidence(base,n)
        if original:
            print(original["time"],f"DISPATCH stage {n} from owner to Coordinator, verified separate BAND message",
                  original["id"])
        elif n==stage:
            print("No verified owner dispatch yet. A reservation alone is insufficient.")
        path=base/"band-work/checks"/f"headers-{n}.jsonl"
        if path.is_file():
            for raw in path.read_text("utf-8").splitlines():
                row=json.loads(raw)
                print(row.get("delivered",row["time"]),row["header"])


def send_note(repo,role,targets,words=None):
    """Send a seat-authored, non-verdict message to this room without shell handles."""
    base=repo.parent.parent
    if role not in ROLES or not targets or len(set(targets))!=len(targets):
        raise ValueError("Specify sender and distinct recipient role names")
    if any(t not in ROLES or t==role for t in targets):
        raise ValueError("Use peer roles only. Every room message needs a directed recipient.")
    seats=json.loads((base/"seats.json").read_bytes())
    binding=json.loads((base/"room.json").read_bytes())
    local=seats[role]["handle"].split("/")[-1]
    if os.environ.get("JAM_SESSION",local)!=local:
        raise ValueError("Wrong sending seat")
    if words is None:
        note=draft(repo,role)
    else:
        if not 1<=len(words)<=16 or any(not re.fullmatch("[a-zA-Z0-9-]{1,32}",w) for w in words):
            raise ValueError("Only short plain words are allowed. Use a draft for other text.")
        note="NOTE "+" ".join(words)
    if len(note)>3500 or "@" in note or not re.match(r"^(NOTE|STATUS|HOLD|BLOCK|BLOCKED)\b",note):
        raise ValueError("Use a short NOTE, STATUS, HOLD, BLOCK or BLOCKED without handles")
    stage=max([n for n in range(1,5) if (base/f"dispatch-{n}.txt").exists()] or [0])
    if not stage and not (base/"drill.txt").exists():
        raise ValueError("No active assignment or diagnostic")
    if words and not stage and role=="reviewer" and targets==["coordinator"]:
        # In a communication-only drill, carry the original question with the
        # seat's answer so that the recipient can check it independently.
        task=(base/"drill.txt").read_text("utf8")
        if "@" in task or len(task)>1600:
            raise ValueError("Unexpected diagnostic text")
        note+="\n\n"+task
    body=" ".join([*(seats[t]["handle"] for t in targets),note])
    token=hashlib.sha256((role+"\n"+body).encode()).hexdigest()
    marker=base/"band-work/checks"/f"note-{stage}-{token}.json"
    try:
        with marker.open("x",encoding="utf8") as out:
            json.dump(dict(role=role,targets=targets),out)
        fresh=True
    except FileExistsError:
        fresh=False
    if fresh:
        try:
            subprocess.run(["band","--session",local,"send",binding["room"],body],
                           shell=False,capture_output=True,timeout=60)
        except subprocess.TimeoutExpired:
            pass
    for delay in (0,1,3):
        time.sleep(delay)
        if delivered(room_rows(local,binding["room"]),binding,seats,role,[body]):
            print("Verified room delivery. End this turn without a duplicate reply.")
            return
    raise ValueError("Unconfirmed note. Check the room. Repeating the same command only verifies delivery.")


def main():
    if len(sys.argv)>1 and sys.argv[1]=="NOTE":
        folder=Path(__file__).resolve().parent
        if (Path.cwd().resolve()!=folder or folder.name!="result" or
                not (folder/".git").is_dir() or len(sys.argv)<4):
            raise ValueError("Run python -B band_packet.py NOTE sender recipient from the result root")
        args=sys.argv[3:]
        if "--words" in args:
            idx=args.index("--words")
            return send_note(folder,sys.argv[2],args[:idx],args[idx+1:])
        return send_note(folder,sys.argv[2],args)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=[*SENDERS,"STATE","INBOX"])
    cli.add_argument("--packet")
    cli.add_argument("--part",type=int)
    cli.add_argument("stage",type=int,choices=range(1,5))
    cli.add_argument("plan",type=int,choices=[1,2],nargs="?")
    cli.add_argument("note",nargs="?",help="Your assignment, evidence or verdict text")
    for field in ("commit","tree","report"):
        cli.add_argument("--"+field)
    args=cli.parse_args()
    folder=Path(__file__).resolve().parent
    base=folder.parent.parent if Path(__file__).name=="band_packet.py" else folder
    repo=base/"band-work/result"
    if Path.cwd().resolve()!=repo.resolve() or not (repo/".git").is_dir():
        cli.error("Run only in the current result repo")
    seq=[n for n in range(1,5) if (base/f"dispatch-{n}.txt").exists()]
    if seq!=list(range(1,args.stage+1)):
        cli.error("Not the active dispatch")
    if args.action=="INBOX":
        sys.stdout.reconfigure(encoding="utf-8")
        print("\n".join(inbox(base,args.stage,args.packet,args.part)))
        return
    if args.packet or args.part is not None:
        cli.error("--packet and --part are for INBOX only")
    if args.action=="STATE":
        show_state(base,repo,args.stage)
        return
    if args.plan is None:
        cli.error("Supply a plan number")
    if args.note is not None:
        cli.error(f"Write your own note to band-{args.action}.txt with the Write tool. Omit the inline note.")
    args.note=draft(repo,args.action)
    seats=json.loads((base/"seats.json").read_bytes())
    binding=json.loads((base/"room.json").read_bytes())
    role=SENDERS[args.action]
    local=seats[role]["handle"].split("/")[-1]
    if os.environ.get("JAM_SESSION",local)!=local:
        cli.error("Wrong sending seat")
    if args.action in ("ASSIGN","IACK","RACK") and (args.commit or args.tree or args.report):
        cli.error("This action takes only stage and plan")
    payload=None
    receipt=base/"band-work/checks"/f"assignment-{args.stage}-{args.plan}.txt"
    if args.action=="ASSIGN":
        original=dispatch_evidence(base,args.stage)
        if not original:
            cli.error("Waiting for the separate original BAND dispatch receipt. Check STATE before assigning.")
        args.note=(f"Verified BAND order: owner to Coordinator, separate DISPATCH stage {args.stage} "
                   f"delivered at {original['time']} before this assignment. Check the STATE timeline. "
                   "The full task below is a verbatim copy.\n"+args.note)
        track=(base/"track.txt").read_text().strip()
        spec=base/"starfield-buildathon-2026/challenges"/track/"spec"/f"stage-{args.stage}.md"
        dispatch=(base/f"dispatch-{args.stage}.txt").read_text("utf-8")
        payload=dispatch.strip()+"\n\n"+spec.read_text("utf-8").strip()
    elif args.action in ("READY","FIXED"):
        # Reuse only the bytes the Coordinator sent. Never open the spec as a worker.
        payload=receipt.read_text("utf-8")
    if args.commit == "HEAD":
        args.commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    if args.tree == "HEAD":
        args.tree=subprocess.check_output(["git","rev-parse",f"HEAD:stage-{args.stage}"],text=True).strip()
    try:
        parts=format_parts(seats,args.action,args.stage,args.plan,args.note,args.commit,args.tree,
                           args.report,payload)
    except ValueError as error:
        cli.error(str(error))
    if args.commit:
        head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
        if head!=args.commit:
            cli.error("Revision differs from HEAD")
    if any(len(s.encode("utf-16-le"))>50000 for s in parts):
        cli.error("Reduce the length of the seat's note")
    if args.action in ("READY","FIXED","REJECT","ACCEPT","FINAL") and not args.commit:
        cli.error("Confirm HEAD and append --commit HEAD")
    post(base,repo,binding,seats,local,args,parts,payload)


if __name__=="__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit("Handoff stopped. "+(str(exc) if not isinstance(exc,subprocess.SubprocessError)
                                     else "Local tool error. Verify BAND history before taking further action."))
