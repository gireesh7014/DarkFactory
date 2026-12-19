"""Run one small ungraded question, then a fresh four-stage Exposure sequence."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from band_run import RUNS, Sequence, band, history, prepare, require, session


def connected(source):
    """Only read BAND state. A local daemon can be running while the service is down."""
    cfg=json.loads(source.binding.read_bytes())
    try:
        owner=json.loads(band("whoami","--json"))
        require(cfg["owner"]==owner["id"],"BAND account changed")
        for role in prepare.ROLES:
            status=band("--session",session(source,role),"status")
            if "Connected running=true" not in status:
                return role+" disconnected"
        require(history(band,cfg["room"]),"No original practice transcript")
    except subprocess.TimeoutExpired:
        return "BAND read timed out"
    except subprocess.CalledProcessError as exc:
        code=re.search(r"HTTP (?:50[0234]|429)\b",str(exc.stderr))
        if not code:
            raise
        return "BAND "+code[0]
    return None


def wait_online(source,seconds):
    deadline=time.monotonic()+seconds
    while True:
        reason=connected(source)
        if not reason:
            return
        left=deadline-time.monotonic()
        require(left>0,reason+". No room created or task sent.")
        print(reason+". Only retrying reads.",flush=True)
        time.sleep(min(45,left))


def execute(script,*args):
    print(script,*args,flush=True)
    subprocess.run([sys.executable,"-B","-u",script,*args],check=True,
                   cwd=Path(__file__).resolve().parent)


def start(source,diagnostic,exposure,seconds):
    require(re.fullmatch(r"toy[a-z0-9-]{1,12}",source) and
            re.fullmatch(r"toy[a-z0-9-]{1,12}",diagnostic) and
            re.fullmatch(r"df[a-z0-9-]{1,12}",exposure),"Invalid run name")
    require(not any((RUNS/run).exists() for run in [diagnostic,exposure]),
            "Workspace exists. Check receipts. Never restart this sequence.")
    old=Sequence(RUNS/source)
    old.check_inputs()
    require(old.track=="toy" and (old.root/"drill.txt").is_file() and not old.issued()
            and not (old.root/"launch.json").exists(),"Expected an earlier non-stage question")
    wait_online(old,seconds)
    execute("toy_rehearsal.py",source,diagnostic,"--primary")
    for action in ("transport","room","sync-effort","bind"):
        execute("band_run.py",diagnostic,action)
    execute("relay_check.py",diagnostic,"--start")
    execute("fresh_exposure.py",exposure,"--after",diagnostic)
    execute("band_run.py",exposure,"run","--track","exposure","--through","4")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("diagnostic")
    parser.add_argument("exposure")
    parser.add_argument("--wait-seconds",type=int,default=0,help="Retry only read-only service checks")
    args=parser.parse_args()
    if not 0<=args.wait_seconds<=3600:
        parser.error("Specify 0 to 3600 seconds")
    os.environ["PYTHONUTF8"]="1"
    os.environ["PATH"]=str(Path(os.environ["LOCALAPPDATA"])/"Band")+os.pathsep+os.environ["PATH"]
    try:
        start(args.source,args.diagnostic,args.exposure,args.wait_seconds)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        sys.exit("Stopped. "+(type(exc).__name__ if isinstance(exc,subprocess.SubprocessError) else str(exc)))
