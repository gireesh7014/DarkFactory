"""OpenCode trial. Only generic inputs and explicitly free model routes."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

from bootstrap import LOCAL

MODELS = ("google/gemma-4-31b-it", "openrouter/z-ai/glm-5.3:free",
          "google/gemma-4-26b-a4b-it", "openrouter/nvidia/nemotron-3.5-super-vl:free",
          "opencode/deepseek-v4.1-flash-free", "opencode/hy4-flash-free",
          "google/gemini-3.5-flash-lite", "google/gemini-3.8-flash")
CHECK = "python -I -B verify.py"
PROMPT = f"""Work in the current folder only. First use the terminal to run exactly
{CHECK} and diagnose the failure. Read query.sql. Repair only query.sql using
a single SQLite SELECT. Given visits(person TEXT, day INTEGER, minutes INTEGER),
return person and the number of distinct days with positive minutes per person.
Omit people with no qualifying days. Sort by that count descending then name
ascending. Re-run exactly {CHECK} and report the defect and outcome briefly.
No other commands or files are needed."""
START = "SELECT person, count(*) FROM visits GROUP BY person ORDER BY person;\n"
VERIFY = '''import sqlite3
from pathlib import Path
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE visits(person TEXT, day INTEGER, minutes INTEGER)")
db.executemany("INSERT INTO visits VALUES(?,?,?)", [
    ("Ada",1,5),("Ada",1,6),("Bob",1,0),("Cy",2,2),("Cy",3,1),
    ("Dee",2,-3),("Dee",3,3)])
db.execute("PRAGMA query_only=ON")
db.set_authorizer(lambda action,*_: sqlite3.SQLITE_OK if action in
    (sqlite3.SQLITE_READ,sqlite3.SQLITE_SELECT,sqlite3.SQLITE_FUNCTION)
    else sqlite3.SQLITE_DENY)
db.set_progress_handler(lambda: 1, 100000)
result = db.execute(Path("query.sql").read_text()).fetchall()
assert result == [("Cy",2),("Ada",1),("Dee",1)], result
print("OK")
'''
EXTRA = '''
db.set_authorizer(None)
db.execute("PRAGMA query_only=OFF")
db.execute("DELETE FROM visits")
db.executemany("INSERT INTO visits VALUES(?,?,?)",
   [("Z",0,1),("a",4,8),("a",4,1),("B",0,5),("B",1,2),("N",3,None)])
db.execute("PRAGMA query_only=ON")
db.set_authorizer(lambda action,*_: sqlite3.SQLITE_OK if action in
    (sqlite3.SQLITE_READ,sqlite3.SQLITE_SELECT,sqlite3.SQLITE_FUNCTION)
    else sqlite3.SQLITE_DENY)
assert db.execute(Path("query.sql").read_text()).fetchall() == [("B",2),("Z",1),("a",1)]
'''


def measure(events):
    tools, steps, errors = [], [], []
    for e in events:
        part = e.get("part", {})
        if e.get("type") == "step_finish":
            steps.append(part)
        if e.get("type") == "tool_use":
            state = part.get("state", {})
            tools.append([part.get("tool"), state.get("status"),
                          (state.get("metadata") or {}).get("exit")])
        if e.get("type") == "error":
            error = e.get("error") or {}
            errors.append([error.get("name"), (error.get("data") or {}).get("statusCode")])
    tokens = [s.get("tokens") or {} for s in steps]
    return dict(steps=len(steps), tools=tools, errors=errors,
                cost_usd=sum(s["cost"] for s in steps)
                if steps and all(isinstance(s.get("cost"), (int, float)) for s in steps) else None,
                **{k: sum(t.get(k, 0) for t in tokens) for k in ("input", "output", "reasoning")},
                **{"cache_" + k: sum(t.get("cache", {}).get(k, 0) for t in tokens)
                   for k in ("read", "write")})


def run(trial):
    model, folder, long_input, delay = trial
    time.sleep(delay)
    folder.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=folder, check=True)
    (folder / "query.sql").write_text(START)
    (folder / "verify.py").write_text(VERIFY)
    config = {"model": model, "small_model": model, "share": "disabled",
              "permission": {"*": "deny", "read": "allow", "external_directory": "deny",
                             "edit": {"*": "deny", "query.sql": "allow"},
                             "bash": {"*": "deny", CHECK: "allow"}}}
    (folder / "opencode.json").write_text(json.dumps(config))
    prompt = PROMPT
    if long_input:
        prompt = ("The following labels are irrelevant examples. Ignore them.\n"
                  + " ".join(f"label{i:04}" for i in range(1100)) + "\n" + PROMPT)
    binary = shutil.which("opencode")
    if os.name == "nt":
        exe = Path(os.environ["APPDATA"]) / "npm/node_modules/opencode-ai/bin/opencode.exe"
        binary = str(exe) if exe.exists() else shutil.which("opencode.exe")
    if not binary:
        raise SystemExit("Install OpenCode CLI first")
    start = time.monotonic()
    record = dict(model=model, started=datetime.now(timezone.utc).isoformat(),
                  prompt_chars=len(prompt))
    try:
        p = subprocess.run([binary, "run", "--pure", "--format", "json", "--model", model,
                            "--title", "SQL readiness", prompt], cwd=folder, capture_output=True,
                           timeout=180, stdin=subprocess.DEVNULL)
        raw = p.stdout
        record["exit"] = p.returncode
        (folder / "stderr.log").write_bytes(p.stderr)
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b""
        record["exit"] = "timeout"
    record["seconds"] = round(time.monotonic() - start, 2)
    (folder / "events.jsonl").write_bytes(raw)
    events = [json.loads(line) for line in raw.splitlines() if line.startswith(b"{")]
    record.update(measure(events))
    test = subprocess.run([sys.executable, "-I", "-B", "-c", VERIFY + EXTRA],
                          cwd=folder, capture_output=True, timeout=10)
    record["correct"] = test.returncode == 0
    exits = [t[2] for t in record["tools"] if t[0] == "bash" and t[1] == "completed"]
    record["passed"] = (record["exit"] == 0 and not record["errors"] and record["correct"]
                        and len(exits) >= 2 and exits[0] == 1 and exits[-1] == 0
                        and any(t[0] in ("edit", "write", "apply_patch") and t[1] == "completed"
                                for t in record["tools"]))
    (folder / "metrics.json").write_text(json.dumps(record, indent=2))
    print(json.dumps(record), flush=True)
    return record["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--concurrent", action="store_true")
    parser.add_argument("--long", action="store_true")
    parser.add_argument("--google-free-project", action="store_true",
                        help="Confirm this Gemini key is on a free-tier project")
    parser.add_argument("--stagger", type=float, default=0, help="Seconds between concurrent starts")
    opts = parser.parse_args()
    if opts.model.startswith("google/") and not opts.google_free_project:
        parser.error("Google routes require a confirmed free project")
    models = [opts.model] * (3 if opts.concurrent else 1)
    base = LOCAL / "bench" / uuid.uuid4().hex[:10]
    print(base, flush=True)
    with ThreadPoolExecutor(max_workers=3 if opts.concurrent else 1) as pool:
        outcomes = list(pool.map(run, [(model, base / str(i), opts.long, i * opts.stagger)
                                       for i, model in enumerate(models)]))
    sys.exit(0 if all(outcomes) else 1)
