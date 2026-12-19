"""One low-cost, non-stage BAND diagnostic in an empty practice room."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
import re
import sys
import time

from band_run import (PRIMARY, RUNS, Sequence, band, history, messages, options,
                      require, verify_empty_checkout, write_once)


QUESTION="Two fictional alerts Q7 and Q9 arrived. Q7 was withdrawn. Which ID remains?"


def problem():
    return ("A one-question BAND connectivity check, outside any stage. No files or code to write. "
            "Run python -B band_packet.py in the shell once per seat; never call band send directly. "
            "Keep shell commands plain ASCII (no em/en dashes or curly quotes). No other actions or replies. "
            f"{QUESTION} "
            "Reviewer: substitute the remaining ID for ID and run: python -B band_packet.py NOTE reviewer coordinator --words DRILL VERIFIED ID. "
            "Coordinator: after receiving the Reviewer answer with this question, independently check the answer. "
            "If correct, substitute the same ID and run: python -B band_packet.py NOTE coordinator implementer reviewer --words DRILL CLOSED ID. Stop.")


def verify(events, task):
    if not events:
        return False
    first=events[0]
    require(first.sender=="User" and first.targets=={"Reviewer"} and first.text==task
            and sum(m.sender=="User" for m in events)==1,"Unexpected or changed input")
    verified=closed=False
    for m in events[1:]:
        if re.match(r"^\W*(BLOCK(?:ED)?|HOLD)\b",m.text,re.I) or "Permission needed:" in m.text:
            raise ValueError("Drill blocked")
        if m.text.startswith("NOTE DRILL VERIFIED"):
            require(not verified and m.sender=="Reviewer" and m.targets=={"Coordinator"}
                    and m.time>first.time and m.text=="NOTE DRILL VERIFIED Q9\n\n"+task,
                    "Missing correct answer or question, or wrong sender")
            verified=m.time
        if m.text.startswith("NOTE DRILL CLOSED"):
            require(verified and m.time>verified and not closed and m.sender=="Coordinator"
                    and m.targets=={"Implementer","Reviewer"}
                    and m.text=="NOTE DRILL CLOSED Q9","No matching close")
            closed=True
    return closed


def verify_helper(seq,task):
    """Correlate the two delivered texts with the helper's local send reservations."""
    for sender,targets,body in [
            ("reviewer",["coordinator"],"NOTE DRILL VERIFIED Q9\n\n"+task),
            ("coordinator",["implementer","reviewer"],"NOTE DRILL CLOSED Q9")]:
        raw=" ".join([*(seq.seats[t]["handle"] for t in targets),body])
        key=hashlib.sha256((sender+"\n"+raw).encode()).hexdigest()
        marker=seq.checks/f"note-0-{key}.json"
        require(marker.is_file() and not marker.is_symlink() and
                json.loads(marker.read_bytes())==dict(role=sender,targets=targets),
                "No matching packet helper receipt from "+sender)


def run(seq,start):
    seq.check_inputs()
    cfg=json.loads(seq.binding.read_bytes())
    require(seq.track=="toy" and not seq.issued() and not (seq.root/"launch.json").exists(),
            "Use a separate empty practice workspace")
    model=seq.seats["coordinator"]["model"]
    require(model in (PRIMARY,"github-copilot/auto") and
            all(seat["model"]==model for seat in seq.seats.values())
            and "providers" in options(seq,model),"Expected a bounded free or included connection")
    task=problem()
    room=cfg["room"]
    receipt=seq.root/"drill.txt"
    if start:
        verify_empty_checkout(seq)
        require(not receipt.exists() and not history(band,room),"Never repeat a drill")
        band("room","rename",room,"Dark Factory - Advisory check "+seq.root.name)
        write_once(receipt,task.encode())
        band("room","send",room,task,"--mention",cfg["agents"]["Reviewer"])
        print("One short diagnostic sent. No stages.",flush=True)
    require(receipt.read_text("utf-8")==task,"Unexpected drill receipt")
    deadline=time.monotonic()+190
    prev=0
    while True:
        rows=history(band,room)
        events=messages(rows,cfg["agents"])
        for m in events[prev:]:
            print(m.time.isoformat(),m.sender,sorted(m.targets),len(m.text),flush=True)
        prev=len(events)
        if verify(events,task):
            verify_helper(seq,task)
            require(next(r for r in rows if r["sender_type"]=="User")["sender_id"]==cfg["owner"],
                    "Unexpected owner")
            from band_run import git,verify_tools
            verify_tools(seq)
            require(not git(seq.repo,"status","--porcelain","-uall") and
                    not git(seq.repo,"rev-list","--all","--max-count=1"),"Unexpected work in diagnostic checkout")
            seconds=(events[-1].time-events[0].time).total_seconds()
            proof=seq.root/"drill-result.json"
            if not proof.exists():
                write_once(proof,json.dumps(dict(room=room,seconds=seconds,
                    checked=datetime.now(timezone.utc).isoformat(),ids=[r["id"] for r in rows])).encode())
            print("Verified directed delivery, answer, independent confirmation and close in",seconds,"seconds")
            return
        require(time.monotonic()<deadline,"No verified closure yet. Check the history without resending.")
        time.sleep(6)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--start",action="store_true")
    args=parser.parse_args()
    if not re.fullmatch("toy[a-z0-9-]{1,12}",args.name):
        parser.error("Practice runs only")
    try:
        run(Sequence(RUNS/args.name),args.start)
    except (ValueError,OSError) as error:
        sys.exit(str(error))
