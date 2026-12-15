"""Dispatch one organizer Toy stage to the verified three-seat room, as its human."""
import argparse
import json
import re
import subprocess
import sys

from bootstrap import KICKOFF, LOCAL, ROOT, verify

REPO = LOCAL / "band-work/toy-result"
ROLES = ("Coordinator", "Implementer", "Reviewer")


def run(*command):
    return subprocess.run(command, capture_output=True, encoding="utf-8", check=True).stdout


def participants(room):
    lines = run("band", "room", "participants", room).strip().splitlines()
    me = json.loads(run("band", "whoami", "--json"))["id"]
    agents = {}
    for line in lines:
        match = re.search(r"^(\S+)/(\w+) \[\w+\] (\w+) .*\(Agent; id=([a-f0-9-]+)\)", line)
        if match:
            owner, handle, name, identity = match.groups()
            if handle == name.lower() and name in ROLES:
                local = run("band", "--session", f"toy-{handle}", "status")
                if f"{owner}/{handle} [toy-{handle}] Connected" in local:
                    agents[name] = identity
        elif f"(User; id={me})" not in line:
            raise ValueError("Unexpected participant. Inspect the private room first.")
    if len(agents) != 3 or len(set(agents.values())) != 3 or len(lines) != 4:
        raise ValueError("Expected the signed-in owner and three local Toy agents")
    return agents


def dispatch(room, stage):
    verify(KICKOFF)
    if not (REPO / ".git").is_dir():
        raise ValueError("Prepare the Toy checkout first")
    receipt = LOCAL / f"{room}-stage-{stage}.txt"
    if receipt.exists():
        raise ValueError("Dispatch already attempted. Check the room and receipt.")
    people = participants(room)
    if stage > 1:
        previous = f"stage-{stage-1}"
        run("git", "-C", str(REPO), "cat-file", "-e", f"HEAD:{previous}/RUN.md")
        if run("git", "-C", str(REPO), "status", "--porcelain", "--", "stage-*"):
            raise ValueError("Stage workspace is dirty")
        instructions = (REPO / previous / "RUN.md").read_text(encoding="utf-8")
        for line in instructions.splitlines():
            if "docker build" in line and any(p != previous for p in re.findall(r"stage-[1-4]", line)):
                raise ValueError("Review the launch command. It builds a different stage.")
        # The organizer suite digest depends on path sort order. Check it on
        # the same Linux platform used to generate the official reports.
        subprocess.run(["wsl.exe", "-d", "Ubuntu", "--exec", "bash", "toy.sh",
                        "verify", "isolated", str(stage - 1)], cwd=ROOT, check=True)
    spec = (KICKOFF / f"challenges/toy/spec/stage-{stage}.md").read_text(encoding="utf-8")
    task = f"""Toy practice. Build only stage {stage} in stage-{stage}/ of the shared repository
{REPO}
{("Start with the organizer scaffold." if stage == 1 else "Copy the previous complete folder forward. Freeze all earlier folders.")}
Work only in that checkout. Do not open later specs or edit mandates. All three seats
are present. Use full @owner/handle mentions in both directions in this room. Include this
whole task, paths and complete spec in each delegation. Split long messages if needed.
Have Implementer commit the complete folder with source, Dockerfile and a RUN.md
that builds this exact folder. Post the full commit hash. For author attribution use git -c user.name=Implementer
-c user.email=implementer@example.test commit. Have Reviewer independently check that revision.
Run one official check at a time from the checkout with this exact PowerShell command
wsl.exe -d Ubuntu --exec bash ../../../toy.sh {stage} isolated
This command invokes the official Docker harness. Allow several minutes. Do not run
a foreground server. Keep tool calls concise to conserve free quota. No repeated
acknowledgements. Keep any temporary files in this checkout and out of commits.
Report the revision and check results in this room when done. No other room or user.

{spec}"""
    with receipt.open("x", encoding="utf-8") as f:
        f.write(task)
    print(run("band", "room", "send", room, task, "--mention", people["Coordinator"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("room")
    parser.add_argument("stage", type=int, choices=range(1, 5))
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f-]{36}", args.room):
        parser.error("Provide the BAND practice room ID")
    try:
        dispatch(args.room, args.stage)
    except subprocess.CalledProcessError as error:
        sys.exit((error.stderr or "")[:500] or "Check BAND, Git and isolated reports")
