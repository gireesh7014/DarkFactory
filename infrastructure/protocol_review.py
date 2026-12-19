"""Read-only classification of delivery questions and status prose in BAND text.

Retain every original room event and validate the actual candidate and verdict with
the team's existing checker. Status prose cannot establish any transition.
"""
import re

from stage_gate import close_stage, git


def protocol_events(n, events, tree_of):
    active = None
    parts = set()
    assignments = {}
    current_plan = None
    for event in events:
        first = event.text.partition("\n")[0]
        assignment=re.fullmatch(rf"ASSIGN stage {n} plan ([12]) part ([1-9]\d*)/([1-9]\d*)",first)
        if (assignment and event.sender=="Coordinator" and event.targets=={"Implementer","Reviewer"}
                and event.text.partition("\n")[2].strip()):
            current_plan,num,total=map(int,assignment.groups())
            assignments.setdefault((current_plan,total),set()).add(num)
        # A receipt question can quote a packet name. Only single-line prose after
        # all parts were recorded can be a receipt. No command or verdict is exempt.
        if (current_plan and event.text==first and len(first)<=700 and
                not re.search(r"\b(?:BLOCK(?:ED)?|HOLD|REJECT|FINAL|ACCEPT|DISPATCH)\b|Permission needed:",first)
                and not re.search(r"(?i)\b(?:blocked|hold|(?:reject|accept|final|dispatch) stage)\b",first)):
            worker=event.sender in {"Implementer","Reviewer"} and event.targets=={"Coordinator"}
            coord=event.sender=="Coordinator" and event.targets in ({"Reviewer"},{"Implementer"})
            prefix=rf"ASSIGN stage {n} plan {current_plan} "
            number=r"part ([1-9]\d*)/([1-9]\d*)"
            if (event.sender=="Coordinator" and
                    re.fullmatch(prefix+r"(?:was )?(?:sent|delivered) to both (?:workers|seats|peers)\.?",first)
                    and any(p==current_plan and len(sent)==total and max(sent)==total
                            for (p,total),sent in assignments.items())):
                print("BAND assignment delivery confirmation:",event.time.isoformat())
                continue
            question=re.match(prefix+r"arrived as "+number+r"\b",first) if worker else None
            response=re.match(prefix+number+r" was sent\b",first) if coord else None
            receipt=re.match(r"ASSIGN "+number+r" was reviewed and assembled\b",first) if worker else None
            match=question or response or receipt
            if match:
                num,total=map(int,match.groups())
                sent=assignments.get((current_plan,total),set())
                if num in sent and len(sent)==total and max(sent)==total:
                    print("BAND assignment receipt discussion:",event.time.isoformat())
                    continue
            if worker and active and active[0]=="READY" and len(parts)==active[3] and max(parts)==active[3]:
                if re.match(rf"READY sent for stage {n}, plan {active[1]}, commit `?{active[2]}`?\.",first):
                    print("BAND delivery confirmation:",event.time.isoformat())
                    continue
        submission = re.fullmatch(
            rf"(READY|FIXED) stage {n} plan ([12]) commit ([a-f0-9]{{40}}) part ([1-9]\d*)/([1-9]\d*)",
            first)
        if submission and event.sender=="Implementer" and event.targets=={"Coordinator","Reviewer"}:
            action, plan, commit, number, total = submission.groups()
            candidate = (action, plan, commit, int(total))
            if active != candidate:
                active = candidate
                parts = set()
            parts.add(int(number))
        if first.split(" ",1)[0] in {"ASSIGN","REJECT","ACCEPT","FINAL","BLOCK","BLOCKED"}:
            active = None
        # The Coordinator can describe a completed handoff without submitting code.
        # Require the same stage, plan, SHA, actual repository tree and exact recipient pair.
        # FINAL must separately supply the stage folder's own tree, verified by verify_git.
        status = re.match(
            rf"^(READY|FIXED) stage {n} plan ([12]) commit ([a-f0-9]{{40}}) "
            r"is frozen on branch main in the result repo; tree ([a-f0-9]{40})(?:,|\.|$)", first)
        if (status and active and active[:3]==status.groups()[:3]
                and len(parts)==active[3] and max(parts)==active[3]
                and event.sender=="Coordinator" and event.targets=={"Implementer","Reviewer"}
                and not re.search(r"(?mi)^(?:ASSIGN|DISPATCH|READY|FIXED|ACCEPT|REJECT|FINAL|BLOCKED)\b",
                                  event.text.partition("\n")[2])
                and "Permission needed:" not in event.text
                and tree_of(active[2])==status[4]):
            print("Coordinator freeze status, not a second candidate:",event.time.isoformat())
            continue
        yield event


def checker(repo):
    def verify(n,events,task,spec):
        def tree_of(commit):
            return git(repo,"rev-parse",commit+"^{tree}")
        return close_stage(n,list(protocol_events(n,events,tree_of)),task,spec)
    return verify
