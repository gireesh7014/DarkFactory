"""Prepare a new unscored Toy room from the parked identities of a stopped run."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

from band_run import (PRIMARY, RUNS, Sequence, band, history, messages, prepare, require,
                      runtime, session, setup, verify_empty_checkout, terminal_block)


def finished_drill(old, cfg, rows):
    """Allow a new diagnostic after a failed non-stage question, never a stage."""
    receipt=old.root/"drill.txt"
    if (old.track!="toy" or old.issued() or not receipt.is_file()
            or (old.root/"launch.json").exists() or (old.root/"drill-result.json").exists()):
        return False
    events=messages(rows,cfg["agents"])
    users=[row for row in rows if row["sender_type"]=="User"]
    if (len(users)!=1 or users[0]["sender_id"]!=cfg["owner"] or
            events[0].sender!="User" or events[0].targets!={"Reviewer"} or
            events[0].text!=receipt.read_text("utf8") or
            not events[0].text.startswith("A one-question BAND connectivity check, outside any stage.") or
            (datetime.now(timezone.utc)-events[-1].time).total_seconds()<190 or
            any(m.text.startswith("NOTE DRILL CLOSED") for m in events)):
        return False
    tasks=json.loads(band("room","messages",cfg["room"],"--type","task","--json"))["messages"]
    completed=set()
    for agent in cfg["agents"].values():
        last=max((t for t in tasks if t["sender_id"]==agent),
                 key=lambda t:t["inserted_at"],default=None)
        if last:
            if last["chat_id"]!=cfg["room"] or "turn_complete" not in last["content"]:
                return False
            completed.add(agent)
    return cfg["agents"]["Reviewer"] in completed


def interrupted_toy(old, cfg):
    """Accept an archived Toy dispatcher failure only with matching BAND evidence."""
    if old.track=="toy" and (old.root/"drill.txt").is_file() and not old.issued():
        events=messages(history(band,cfg["room"]),cfg["agents"])
        if (not (old.root/"drill-result.json").exists() and
              any(m.sender=="Implementer" and m.text.startswith("BLOCK ")
                  and "Coordinator" in m.targets and "drill" in m.text for m in events)):
            return True
        last=next((m for m in reversed(events) if m.sender=="Coordinator"),None)
        if (last and "did not confirm delivery" in last.text and
                not (old.root/"drill-result.json").exists() and not (old.root/"launch.json").exists() and
                any(m.sender=="Reviewer" and m.text.startswith("NOTE DRILL VERIFIED ") for m in events)):
            return True
        return bool(last and last.text.startswith("DRILL NOT CLOSED") and
                    any(m.sender=="Reviewer" and "external_directory" in m.text for m in events)
                    and not (old.root/"launch.json").exists() and not (old.root/"drill-result.json").exists())
    marker=old.root/"interrupted.json"
    if old.track!="toy" or not marker.is_file() or marker.is_symlink():
        return False
    data=json.loads(marker.read_bytes())
    if data.get("room")!=cfg["room"]:
        return False
    if data.get("reason")=="Coordinator stopped in BAND":
        texts=history(band,cfg["room"])
        if not texts:
            return False
        last=max(texts,key=lambda m:m["inserted_at"])
        events=json.loads(band("room","messages",cfg["room"],"--type","system","--json"))["messages"]
        return (last["id"]==data.get("last") and any(
            m["id"]==data.get("event") and m["chat_id"]==cfg["room"] and
            m["sender_id"]==cfg["owner"] and m["content"].startswith("Stopped Coordinator ") and
            m["inserted_at"]>=last["inserted_at"] for m in events))
    recent=json.loads(band("room","messages",cfg["room"],"--json"))["messages"]
    if not recent or max(recent,key=lambda m:m["inserted_at"])["id"]!=data.get("last"):
        return False
    if data.get("reason")=="Idle Toy HOLD":
        events=messages(history(band,cfg["room"]),cfg["agents"])
        tasks=json.loads(band("room","messages",cfg["room"],"--type","task","--json"))["messages"]
        for role,agent in cfg["agents"].items():
            last=next((m for m in reversed(events) if m.sender==role),None)
            task=max((m for m in tasks if m["sender_id"]==agent),key=lambda m:m["inserted_at"],default=None)
            if not (last and last.text.startswith("HOLD") and task and "turn_complete" in task["content"]):
                return False
        return True
    if data.get("reason")!="SSE event too large":
        return False
    errors=json.loads(band("room","messages",cfg["room"],"--type","error","--json"))["messages"]
    return any(m["id"]==data.get("error") and m["sender_id"] in cfg["agents"].values()
               and "Pending SSE event exceeded the maximum size" in m["content"] for m in errors)


def provision(source, dest, primary=False):
    old=Sequence(RUNS/source)
    old.check_inputs()
    cfg=json.loads(old.binding.read_bytes())
    rows=history(band,cfg["room"])
    events=messages(rows,cfg["agents"])
    require(any(m.sender=="Coordinator" and terminal_block(m)
                for m in events) or finished_drill(old,cfg,rows) or interrupted_toy(old,cfg),
            "Source must have a recorded terminal block or corroborated Toy interruption")
    seq=Sequence(RUNS/dest)
    require(not seq.root.exists(),"Choose a fresh Toy name")
    owner=json.loads(band("whoami","--json"))
    require(owner["id"]==cfg["owner"],"Owner changed")
    previous=old.seats["coordinator"]["model"]
    require(previous in (PRIMARY,"github-copilot/auto") and
            all(seat["model"]==previous for seat in old.seats.values()),
            "Expected a tested free or included configuration")
    model=PRIMARY if primary else previous
    templates={}
    for role in prepare.ROLES:
        key=session(old,role)
        require("Connected running=true" in band("--session",key,"status"),role+" disconnected")
        tmpl=json.loads(band("--session",key,"runtime","template","show","--reveal","--json"))["template"]
        require(Path(tmpl["spawn_cwd"]).resolve()==old.repo.resolve() and tmpl["transport"]=="opencode"
                and tmpl["thread"]["model"]==old.seats[role]["model"],"Parked seat configuration changed")
        templates[role]=key
    setup(seq,"toy",model,owner["handle"].lstrip("@"),True,parked=old.seats)
    rendered=prepare.render(seq.seats)
    archived=prepare.render(old.seats)
    for name,data in rendered.items():
        require(archived[name]==(old.root/"mandates"/name).read_bytes()
                and data.partition(b"\n\n")[2]==archived[name].partition(b"\n\n")[2],
                "Mandate body or archived setup changed. Check the roster.")
        require(data==(seq.root/"mandates"/name).read_bytes(),"New room instructions differ")
    verify_empty_checkout(seq)
    for role,key in templates.items():
        # No apply-and-restart. Existing room sessions retain their configurations.
        band("--session",key,"runtime","template","set","--transport","opencode",
             *runtime(seq,role),"--spawn-cwd",str(seq.repo),"--runtime-model",seq.seats[role]["model"])
        print("Prepared future sessions only",role,flush=True)
    if previous!=model:
        print("After creating the empty room, run sync-effort before bind to set its model headers.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stopped")
    parser.add_argument("practice")
    parser.add_argument("--primary",action="store_true",help="Use the tested OpenCode free route in the new workspace")
    a=parser.parse_args()
    if not re.fullmatch("[a-z][a-z0-9-]{1,14}",a.stopped) or not re.fullmatch("toy[a-z0-9-]{1,12}",a.practice):
        parser.error("Specify a stopped run and a new toy-prefixed room")
    try:
        provision(a.stopped,a.practice,a.primary)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        sys.exit("Stopped during setup. "+(str(exc) if isinstance(exc,ValueError) else type(exc).__name__))
