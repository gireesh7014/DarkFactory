"""Prepare fresh Exposure sessions after a confirmed, ungraded communication check."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from band_run import (OPENCODE, PRIMARY, RUNS, Sequence, band, history, initialize_result,
                      install_transport, messages, new_room, options, prepare,
                      require, runtime, session, verify_empty_checkout, write_once)
from relay_check import problem, verify, verify_helper


def prepare_room(source,seq):
    source.check_inputs()
    require(source.track=="toy" and not source.issued(),"Expected a non-stage diagnostic")
    cfg=json.loads(source.binding.read_bytes())
    proof=json.loads((source.root/"drill-result.json").read_bytes())
    require(proof["room"]==cfg["room"] and (source.root/"drill.txt").read_text("utf8")==problem(),
            "Unexpected diagnostic room")
    rows=history(band,cfg["room"])
    verify_helper(source,problem())
    require(verify(messages(rows,cfg["agents"]),problem()) and
            set(proof["ids"]).issubset({r["id"] for r in rows}),"No verified diagnostic closure")
    owner=json.loads(band("whoami","--json"))
    require(owner["id"]==cfg["owner"],"Owner changed")
    require(not seq.root.exists(),"Choose a new run name")
    model=source.seats["coordinator"]["model"]
    require(model in (PRIMARY,"github-copilot/auto") and
            all(s["model"]==model for s in source.seats.values()),
            "Expected the tested free or included connection")
    for role in prepare.ROLES:
        key=session(source,role)
        require("Connected running=true" in band("--session",key,"status"),role+" disconnected")
        parts=["--session",key,"runtime","template","show","--reveal","--json"]
        tmpl=json.loads(band(*parts))["template"]
        require(Path(tmpl["spawn_cwd"]).resolve()==source.repo.resolve() and
                tmpl["thread"]["model"]==source.seats[role]["model"] and
                tmpl["transport"]=="opencode","Future session settings differ")
    initialize_result(seq,"exposure",source.seats,True)
    install_transport(seq)
    for role in prepare.ROLES:
        require((seq.root/"mandates"/f"{role}.md").read_bytes()==
                (source.root/"mandates"/f"{role}.md").read_bytes(),"Mandates differ")
    for role in prepare.ROLES:
        band("--session",session(seq,role),"runtime","template","set","--transport","opencode",
             *runtime(seq,role),"--spawn-cwd",str(seq.repo),"--runtime-model",seq.seats[role]["model"])
    new_room(seq)


def empty_session(state,room,role,repo):
    """BAND creates some OpenCode sessions only on the first directed message."""
    rows=[line.split() for line in state.splitlines() if "room="+room in line.split()]
    require(len(rows)==1 and rows[0][0]=="default-"+room,role+" room is missing or ambiguous")
    row=rows[0]
    tokens=[field[5:] for field in row if field.startswith("uuid=")]
    require(len(tokens)==1 and "provider=opencode" in row,role+" unexpected runtime")
    sid=tokens[0]
    if sid=="-":
        require({"binding=detached","presence=dormant","last_seen=never","pid=-"}.issubset(row),
                role+" has no verifiable idle state")
        return None
    require(re.fullmatch(r"ses_\w+",sid) and "binding=bound" in row,
            role+" unrecognized session")
    require(sum("uuid="+sid in line.split() for line in state.splitlines())==1,
            "Shared session detected")
    export=subprocess.run([OPENCODE,"session","export","--sanitize",sid],cwd=repo,
                          capture_output=True,timeout=60,check=True)
    doc=json.loads(export.stdout)
    require(doc["messages"]==[],role+" already has a conversation")
    return hashlib.sha256(sid.encode()).hexdigest()


def confirm_fresh(seq):
    seq.check_inputs()
    require(seq.track=="exposure" and not seq.issued() and not (seq.root/"launch.json").exists(),
            "Only inspect a fresh, unused Exposure workspace")
    verify_empty_checkout(seq)
    room=(seq.root/"new-room.txt").read_text().strip()
    cfg=seq.preflight(room)
    require(not history(band,room),"Room already has text")
    verified={}
    for role in prepare.ROLES:
        state=band("--session",session(seq,role),"status")
        verified[role]=empty_session(state,room,role,seq.repo)
        print(role,"empty session" if verified[role] else "unused, no session yet",flush=True)
    ids=[sid for sid in verified.values() if sid]
    require(len(set(ids))==len(ids),"Shared session detected")
    require(not history(band,room),"Room changed during verification")
    verify_empty_checkout(seq)
    write_once(seq.root/"empty-sessions.json",json.dumps(verified,sort_keys=True).encode())
    write_once(seq.binding,json.dumps(cfg).encode())
    print("Exposure bound with three verified seats and no prior conversation. No task sent.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--after")
    a=parser.parse_args()
    if not re.fullmatch("df[a-z0-9-]{1,12}",a.name) or (a.after and not re.fullmatch("toy[a-z0-9-]{1,12}",a.after)):
        parser.error("Use a new df-prefixed name and a toy-prefixed diagnostic")
    try:
        new=Sequence(RUNS/a.name)
        if a.after:
            prepare_room(Sequence(RUNS/a.after),new)
        confirm_fresh(new)
    except (ValueError,OSError,subprocess.SubprocessError) as e:
        sys.exit("Stopped before dispatch. "+(type(e).__name__ if isinstance(e,subprocess.SubprocessError) else str(e)))
