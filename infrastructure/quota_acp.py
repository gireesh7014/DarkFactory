"""Relay BAND to OpenCode ACP. A quota error before any work can change provider.

Never sends a room message, answers a permission request, or restarts a stage.
Record only route transitions. Do not log ACP payloads or credentials.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time
import uuid


ROUTES = ("opencode/deepseek-v4.1-flash-free",
          "openrouter/nvidia/nemotron-3.5-super-vl:free", "github-copilot/auto")
QUOTA = re.compile(r"\b429\b|rate[_ -]?limit|quota (?:exceeded|exhausted)|"
                   r"free usage limit reached|too many requests|daily limit", re.I)


class Startup:
    """Select the included model in a new session before BAND validates its model list."""
    def __init__(self, model, delay=time.sleep):
        self.model, self.delay = model, delay
        self.creating = self.selecting = self.reply = None

    def receive(self, source, msg):
        if self.model != "github-copilot/auto":
            return None
        if source == "band" and msg.get("method") == "session/new":
            self.creating = msg.get("id")
        if source != "opencode" or msg.get("method") or msg.get("id") is None:
            return None
        options = (msg.get("result") or {}).get("configOptions", [])
        current = [o.get("currentValue") for o in options if o.get("id") == "model"]
        if msg["id"] == self.creating:
            self.creating = None
            sid = (msg.get("result") or {}).get("sessionId")
            if not sid or current == [self.model]:
                return None
            self.reply = msg
            self.selecting = "select-" + uuid.uuid4().hex
            # The provider refresh starts with the first session, after initialize.
            self.delay(5)
            return [("opencode", {"jsonrpc":"2.0", "method":"session/set_config_option",
                    "id":self.selecting, "params":{"sessionId":sid, "configId":"model",
                                                  "value":self.model}})]
        if msg["id"] == self.selecting:
            reply = self.reply
            self.selecting = self.reply = None
            if current != [self.model] or msg.get("error"):
                return [("band", {"jsonrpc":"2.0", "id":reply["id"],
                                  "error":{"code":-32603,"message":"Copilot Auto selection failed at startup"}})]
            # Return only the options actually confirmed by OpenCode, never invent one.
            reply["result"]["configOptions"] = options
            return [("band",reply)]
        return None


class Relay:
    def __init__(self, log, initial=ROUTES[0]):
        self.log = log
        self.request = None
        self.pending = None
        self.index = ROUTES.index(initial)
        self.sid = None
        self.busy = False
        self.unexpected_model = False

    def receive(self, source, msg):
        """Return pairs of destination and object. Only handle one unambiguous turn."""
        params = msg.get("params") or {}
        method = msg.get("method")
        if source == "band":
            if method == "session/prompt":
                if self.request or self.pending:
                    self.busy = True
                else:
                    self.sid = params.get("sessionId")
                    self.busy = not self.sid or msg.get("id") is None
                    self.request = msg
            if method in ("session/cancel", "session/set_config_option","session/set_model"):
                self.busy = True
                if params.get("configId") == "model" and params.get("value") != ROUTES[self.index]:
                    self.unexpected_model = True
            return [("opencode", msg)]

        if self.pending and msg.get("id") == self.pending[0] and not method:
            _, original = self.pending
            self.pending = None
            opts = (msg.get("result") or {}).get("configOptions", [])
            selected = [x.get("currentValue") for x in opts if x.get("id") == "model"]
            if self.busy or self.unexpected_model or selected != [ROUTES[self.index+1]]:
                self.log("switch_failed", self.index)
                self.request = None
                return [("band", original)]
            self.index += 1
            self.log("selected", self.index)
            # Same failed ACP request, unchanged. No substitute prompt or room input.
            return [("opencode", self.request)]

        if self.request:
            if method:
                update = params.get("update") or {}
                if method != "session/update" or update.get("sessionUpdate") not in (
                        "usage_update", "config_option_update", "session_info_update",
                        "available_commands_update", "current_mode_update"):
                    self.busy = True
            elif msg.get("id") == self.request["id"]:
                err = msg.get("error") or {}
                if QUOTA.search(str(err.get("message",""))) or err.get("code") == 429:
                    if not self.busy and not self.unexpected_model and self.index+1 < len(ROUTES):
                        self.log("quota",self.index)
                        mid = "quota-"+uuid.uuid4().hex
                        self.pending = (mid, msg)
                        return [("opencode", {"jsonrpc":"2.0","method":"session/set_config_option",
                                "id":mid,"params":{"sessionId":self.sid,"configId":"model",
                                                   "value":ROUTES[self.index+1]}})]
                    self.log("preserved_partial" if self.busy or self.unexpected_model else "no_more_routes", self.index)
                self.request = None
        return [("band",msg)]


def main():
    exe = Path(os.environ["APPDATA"])/"npm/node_modules/@opencode/cli/bin/opencode.exe"
    if "--version" in sys.argv:
        return subprocess.call([exe,"--version"])
    # Desktop probes may start from a temporary folder before applying spawn_cwd.
    runs = Path(__file__).resolve().parent/".local/runs"
    base = (runs/sys.argv[2]).resolve()
    repo = (base/"band-work/result").resolve()
    if (repo != base/"band-work/result" or not (base/"seats.json").is_file()
            or base.parent != runs or not (repo/".git").is_dir()):
        sys.exit("Expected a prepared BAND workspace")
    role = sys.argv[1]
    if role not in ("coordinator","implementer","reviewer"):
        sys.exit("Expected a seat name")
    def log(event,i):
        with (base/f"providers-{role}.jsonl").open("a",encoding="utf-8") as out:
            out.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                                      event=event,model=ROUTES[i]))+"\n")
    model = json.loads((base/"seats.json").read_bytes())[role]["model"]
    startup = Startup(model)
    relay = Relay(log, model)
    # Only child processes for this seat inherit the cache policy. Keep Git's
    # untracked-file detection intact, including for any unexpected test output.
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    proc = subprocess.Popen([exe,"acp"],cwd=repo,stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env)
    items = queue.Queue()
    def stream(name, f):
        for line in f:
            items.put((name,line))
        items.put((name,None))
    for name, f in (("band",sys.stdin.buffer),("opencode",proc.stdout)):
        threading.Thread(target=stream,args=(name,f),daemon=True).start()
    try:
        while True:
            source, line = items.get()
            if line is None:
                break
            if not line.strip():
                continue
            packet = json.loads(line)
            for dest, msg in startup.receive(source,packet) or relay.receive(source,packet):
                pipe = proc.stdin if dest == "opencode" else sys.stdout.buffer
                pipe.write(json.dumps(msg, ensure_ascii=False, separators=(",",":")).encode()+b"\n")
                pipe.flush()
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.terminate()
    return proc.returncode


if __name__=="__main__":
    sys.exit(main())
