"""Reconstruct stage transitions from BAND text, then check Git and isolated reports."""
from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import warnings


SHA = r"[0-9a-f]{40}"
RUN = r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}"
MENTION = re.compile(r"@\[\[([^\]]+)\]\]")
HEADERS = {
    "ASSIGN": ("Coordinator", r" part ([1-9]\d*)/([1-9]\d*)"),
    "READY": ("Implementer", rf" commit ({SHA}) part ([1-9]\d*)/([1-9]\d*)"),
    "FIXED": ("Implementer", rf" commit ({SHA}) part ([1-9]\d*)/([1-9]\d*)"),
    "REJECT": ("Reviewer", rf" commit ({SHA})"),
    "ACCEPT": ("Reviewer", rf" commit ({SHA}) report ({RUN})"),
    "FINAL": ("Coordinator", rf" commit ({SHA}) tree ({SHA}) report ({RUN})"),
}


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def history(band, room):
    """Use every page. A truncated or repeated page cannot certify a stage."""
    rows, cursors = [], set()
    args = ["room", "messages", room, "--type", "text", "--json"]
    cursor = None
    while True:
        page = json.loads(band(*args, *(["--cursor", cursor] if cursor else [])))
        for row in page["messages"]:
            require(row["chat_id"] == room and row["message_type"] == "text",
                    "Unexpected room or message type")
            rows.append(row)
        if not page["has_more"]:
            return rows
        cursor = page["next_cursor"]
        require(cursor and cursor not in cursors, "Incomplete BAND history")
        cursors.add(cursor)


@dataclass(frozen=True)
class Message:
    time: datetime
    sender: str
    targets: frozenset
    text: str


def messages(rows, seats):
    """Accept live CLI or full-export keys, never display names as proof of identity."""
    roles = {value: key for key, value in seats.items()}
    require(len(roles) == 3 and set(seats) == {"Coordinator", "Implementer", "Reviewer"},
            "Expected three distinct seats")
    events, seen = [], set()
    for row in rows:
        if row.get("message_type", row.get("messageType")) != "text":
            continue
        require(row["id"] and row["id"] not in seen, "Duplicate message ID")
        seen.add(row["id"])
        sender_id = row.get("sender_id", row.get("senderId"))
        kind = row.get("sender_type", row.get("senderType"))
        require(kind == "User" or (kind == "Agent" and sender_id in roles),
                "Unexpected sender in room")
        sender = roles[sender_id] if kind == "Agent" else "User"
        when = datetime.fromisoformat(row.get("inserted_at", row.get("insertedAt")))
        require(when.tzinfo is not None, "Missing BAND timezone")
        # A packet can end in a blank line that belongs to the original spec.
        text = row["content"].replace("\r\n", "\n").lstrip()
        prefix = re.match(r"(?:@\[\[[^\]]+\]\]\s*)*", text)[0]
        targets = frozenset(roles.get(x, "unknown") for x in MENTION.findall(prefix))
        events.append(Message(when, sender, targets, text[len(prefix):].lstrip()))
    return sorted(events, key=lambda e: e.time)


def complete_packet(parts, task, spec):
    """Keep exact payloads, including blank lines across numbered messages."""
    def contains_both(text):
        return task.strip() in text and spec.strip() in text

    # Support parts sent as lines without terminal newlines as well as raw slices.
    if contains_both("\n".join(parts)):
        return True
    if len(parts) < 2:
        return False
    # The first message may carry just the dispatch. The specification's
    # inner part numbers must cover the remaining messages in order.
    section = re.compile(
        r"(?im)^(?:current )?spec(?:ification)? \(verbatim, part (\d+)/(\d+)\):\n")
    blocks = []
    numbered = parts if section.search(parts[0]) else parts[1:]
    for i, part in enumerate(numbered, 1):
        markers = list(section.finditer(part))
        if len(markers) != 1 or markers[0].groups() != (str(i), str(len(numbered))):
            break
        blocks.append(part[markers[0].end():])
    else:
        content = "".join(blocks).rstrip("\n")
        source = spec.strip()
        if (task.strip() in parts[0] and all(block.strip() for block in blocks)
                and (content == source or content.startswith(source + "\n\nEvidence: "))):
            return True
    # A sender may repeat a routing preamble in *every* part. Only remove
    # complete, identical leading lines. Never normalize payload whitespace.
    common = os.path.commonprefix(parts)
    preamble = common[:common.rfind("\n") + 1]
    for header in dict.fromkeys(("", preamble)):
        chunks = [part.removeprefix(header) for part in parts]
        chunks = [c if c.endswith("\n") else c + "\n" for c in chunks]
        if contains_both("".join(chunks)):
            return True
        # A section label can recur at the top of each continuation. It must
        # already introduce the original payload and match byte for byte.
        labels = set()
        payload = []
        for chunk in chunks:
            line, _, rest = chunk.partition("\n")
            if line in labels:
                chunk = rest
            for match in re.finditer(
                    r"(?im)^(?:current )?(?:dispatch|task|specification|spec) \(verbatim\):\n", chunk):
                head = chunk[match.end():].partition("\n")[0]
                if head and any(head == src.strip().partition("\n")[0] for src in (task, spec)):
                    labels.add(match[0].rstrip("\n"))
            payload.append(chunk)
        if contains_both("".join(payload)):
            return True
    return False


@dataclass(frozen=True)
class Final:
    stage: int
    commit: str
    tree: str
    run: str
    ready: datetime
    accepted: datetime


def body_revision(body, first):
    """Read the full revision from a candidate's own initial evidence lines."""
    if first:
        match = re.match(rf"(?:Folder: [^\n]+\n)?Commit: ({SHA})(?:;[^\n]*)?\n", body)
    else:
        match = re.match(rf"Evidence: frozen commit ({SHA})(?:;[^\n]*)?\n", body)
    require(match, "Missing full candidate commit in part evidence")
    return match[1], body[match.end():]


def close_stage(n, events, task, spec):
    """Validate a single dispatch, including packet contents and repair ordering."""
    require(events and events[0].sender == "User" and events[0].targets == {"Coordinator"}
            and events[0].text.strip() == task.strip(), f"Stage {n} dispatch missing or changed")
    plan, assigned, candidate, accepted, final = 1, False, None, None, None
    parts, packet, rejected = {}, None, set()
    delivered, resent = {}, set()
    rejected_base = None
    last = events[0].time
    for event in events[1:]:
        require(event.sender != "User", "Unexpected human input")
        header, _, body = event.text.partition("\n")
        action = header.split(" ", 1)[0]
        require(action != "BLOCKED" and "Permission needed:" not in header,
                "Blocked stage or human permission request")
        if action not in HEADERS:
            continue
        # A one-line recap to the lead after closure is not a second verdict.
        # Never use it to establish acceptance, or ignore a different revision,
        # plan or report. A protocol message has its own evidence lines.
        if (final and not body and event.sender == "Reviewer"
                and event.targets == {"Coordinator"} and action == "ACCEPT"
                and re.match(rf"ACCEPT stage {n} plan {plan},? commit {final.commit},? "
                             rf"report {re.escape(final.run)}(?=\s|[.,]|$)",
                             header.replace("`", ""))
                and not re.search(r"\b(?:BLOCK(?:ED)?|HOLD|REJECT|REVOKE|DISPATCH|ASSIGN)\b",
                                  header, re.I)):
            continue
        require(not final and event.time > last, "Out-of-order stage evidence")
        last = event.time
        # A lead acknowledging an already verified packet to the Reviewer
        # has no authority to submit code. Require the current revision.
        if (candidate and rejected and not accepted and event.sender == "Coordinator"
                and event.targets == {"Reviewer"}
                and re.match(rf"FIXED stage {n} plan {plan} repair {len(rejected)} received: "
                             rf"commit {candidate}\b", header)):
            continue
        role, suffix = HEADERS[action]
        match = re.fullmatch(rf"{action} stage {n} plan ([12])" + suffix, header)
        embedded = False
        if not match and action in ("READY", "FIXED"):
            match = re.fullmatch(rf"{action} stage {n} plan ([12]) part ([1-9]\d*)/([1-9]\d*)", header)
            embedded = True
        require(match and body.strip() and event.sender == role and
                event.targets == {"Coordinator", "Implementer", "Reviewer"} - {role},
                f"Invalid or misdirected {action} for stage {n}")
        p, *fields = match.groups()
        if embedded:
            revision, _ = body_revision(body, fields[0] == "1")
            fields.insert(0, revision)
        if action == "ASSIGN" and p == "2" and plan == 1:
            require(assigned and not accepted, "Invalid replacement plan")
            plan, assigned, candidate, packet = 2, False, None, None
            parts.clear()
            rejected.clear()
            rejected_base = None
            delivered.clear()
            resent.clear()
        require(int(p) == plan, "Stale or missing plan")
        if action in ("ASSIGN", "READY", "FIXED"):
            i, total = map(int, fields[-2:])
            key = (action, embedded, len(rejected), *fields[:-2], total)
            require(i <= total and packet in (None, key), "Conflicting handoff parts")
            # A seat may request a missing part even after the observer has
            # seen the whole packet. Enforce the same sender, plan, recipients,
            # header and literal body, and allow just one retry per part.
            identity = (key, header)
            if identity in delivered:
                current = (not candidate if action == "ASSIGN" else
                           not candidate or candidate == fields[0])
                require(current and not accepted and identity not in resent
                        and delivered[identity] == body and
                        (action == "ASSIGN" or fields[0] not in rejected),
                        "Conflicting, stale or repeated handoff retry")
                resent.add(identity)
                continue
            delivered[identity] = body
            packet = key
            parts[i] = body
            if len(parts) < total:
                continue
            ordered = [parts[j] for j in range(1, total + 1)]
            if embedded:
                ordered = [body_revision(b, j == 0)[1] for j, b in enumerate(ordered)]
            require(complete_packet(ordered, task, spec),
                    f"{action} omitted or changed the task or specification")
            parts.clear()
            packet = None
            if action == "ASSIGN":
                if assigned:
                    # A rejection can be followed by one explicit repair brief
                    # for this same plan. It cannot reset the repair budget.
                    require(rejected_base and not candidate and not accepted
                            and re.match(rf"(?i)Repair {len(rejected)}\b", ordered[0])
                            and re.search(rf"\bbase[ :=]+{rejected_base}\b", ordered[0], re.I),
                            "Unrelated or duplicate assignment")
                    rejected_base = None
                assigned = True
            else:
                # Determine the first submission by history. A mislabeled initial
                # packet never counts as a repair or authorizes another write.
                initial = embedded and action == "FIXED" and not rejected and not candidate
                require(assigned and not candidate and fields[0] not in rejected
                        and (initial or (action == "FIXED") == bool(rejected)), "Unexpected candidate")
                if embedded:
                    note = " (first candidate labeled FIXED)" if initial else ""
                    warnings.warn(f"Stage {n}: commit in every {action} body, not header{note}")
                candidate, ready = fields[0], event.time
            continue
        require(not parts and candidate and fields[0] == candidate,
                f"{action} requires complete handoffs for this exact commit")
        if action == "REJECT":
            require(not accepted and len(rejected) < 3 - plan, "Conflicting or exhausted review")
            rejected.add(candidate)
            rejected_base = candidate
            candidate = None
        elif action == "ACCEPT":
            require(not accepted, "Conflicting acceptance")
            accepted, run = event.time, fields[1]
        else:
            require(accepted and run == fields[2], "FINAL requires matching Reviewer ACCEPT")
            require(not re.search(r"(?im)\b(?:ASSIGN|DISPATCH)\s+stage\b", body),
                    "FINAL must be standalone")
            final = Final(n, candidate, fields[1], run, ready, accepted)
    require(final, f"Stage {n} waiting for standalone Coordinator FINAL")
    return final


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], encoding="utf-8",
                                   timeout=30).strip()


def verify_git(repo, finals, *, packaged=False):
    require((repo / ".git").is_dir(), "Expected a separate result repository")
    require(not git(repo, "status", "--porcelain", "-uall"), "Dirty result repository")
    if not finals:
        require(not git(repo, "rev-list", "--all", "--max-count=1")
                and not any(p.name not in (".git", "opencode.json") for p in repo.iterdir()),
                "Stage 1 requires an empty repository")
        return
    previous = None
    for n, final in enumerate(finals, 1):
        folder = f"stage-{n}"
        require(final.stage == n and git(repo, "rev-parse", f"{final.commit}:{folder}")
                == final.tree == git(repo, "rev-parse", f"HEAD:{folder}"),
                f"Stage {n} frozen tree changed")
        if previous:
            git(repo, "merge-base", "--is-ancestor", previous, final.commit)
        span = f"{previous}..{final.commit}" if previous else final.commit
        paths = git(repo, "log", "--format=", "--name-only", "--root", span).splitlines()
        require(paths and all(p.startswith(folder + "/") for p in paths if p)
                and not git(repo, "rev-list", "--merges", span),
                f"Stage {n} includes changes outside its folder or a merge")
        for name in ("RUN.md", "Dockerfile"):
            require(git(repo, "cat-file", "-t", f"{final.commit}:{folder}/{name}") == "blob",
                    f"Missing {folder}/{name}")
        previous = final.commit
    require(not re.search(r"^(120000|160000) ", git(repo, "ls-files", "-s"), re.M),
            "Symlink or nested repository in result")
    if packaged:
        git(repo, "merge-base", "--is-ancestor", previous, "HEAD")
        require(not git(repo, "log", "--format=%H", f"{previous}..HEAD", "--", "stage-*"),
                "Stage changed after FINAL")
    else:
        require(git(repo, "rev-parse", "HEAD") == previous, "HEAD differs from FINAL")
    require({p.name for p in repo.glob("stage-*")} ==
            {f"stage-{n}" for n in range(1, len(finals) + 1)}, "Unexpected stage folders")


def check_report(body, track, final):
    n = final.stage
    require(body["track"] == track and body["state"] == "completed"
            and body["mode"] == "isolated" and body["revision"] == final.commit
            and body["implementation_stage"] == body["claimed_stage"] == str(n)
            and body["highest_contiguous"] == n and body.get("overshoot") is None
            and not body["pytest_args"]
            and body["stages"] == {str(s): "pass" for s in range(1, n + 1)},
            f"Stage {n} report does not certify the accepted revision")
    require(final.ready <= datetime.fromisoformat(body["started_at"])
            <= datetime.fromisoformat(body["finished_at"]) <= final.accepted,
            f"Stage {n} report outside review window")
    if n < 4 and (track, n) != ("toy", 2):
        probe = body.get("probe") or {}
        require(probe.get("suite") == str(n + 1) and probe.get("status") == "fail",
                f"Stage {n} missing expected next-suite probe")


def verify_reports(kickoff, checks, track, finals):
    if not finals:
        return
    reports = []
    for final in finals:
        path = checks / final.run / "report.json"
        require(path.resolve().is_relative_to(checks.resolve()) and not path.is_symlink(),
                "Report outside checks directory")
        body = json.loads(path.read_bytes())
        check_report(body, track, final)
        reports.append(body)
    # The organizer hashes sorted paths using the host platform's ordering.
    # Run its unmodified validator where the isolated check ran (WSL on Windows).
    cmd = ["wsl.exe", "-d", "Ubuntu", "--exec", "python3"] if os.name == "nt" else [sys.executable]
    code = ("import json, sys; from harness.report import validate; "
            "print(json.dumps([e for r in json.load(sys.stdin) for e in validate(r, sys.argv[1])]))")
    errors = json.loads(subprocess.check_output([*cmd, "-B", "-c", code, track],
                        cwd=kickoff, input=json.dumps(reports).encode(), timeout=60))
    require(not errors, f"Organizer report validation failed: {errors}")
