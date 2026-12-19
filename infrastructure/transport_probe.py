"""Measure OpenCode 2 provider timeouts using a loopback-only test fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import select
import subprocess
import tempfile
import threading
import time

import bootstrap


def measure(kind):
    if kind not in ("chunkTimeout","headerTimeout","timeout"):
        raise ValueError("Unknown timeout")
    observations=[]
    done=threading.Event()

    class Endpoint(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            if self.headers.get("Authorization")!="Bearer local-test-value":
                self.send_error(403)
                print("Fixture authorization mismatch",flush=True)
                done.set()
                return
            self.rfile.read(int(self.headers.get("Content-Length","0")))
            start=time.monotonic()
            if kind!="headerTimeout":
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()
                self.wfile.write(b": connected\n\n")
                self.wfile.flush()
            # The peer must end this connection well before the fixture gives up.
            if select.select([self.connection],[],[],6)[0]:
                try:
                    closed=not self.connection.recv(1)
                except ConnectionResetError:
                    closed=True
                if closed:
                    observations.append(time.monotonic()-start)
            done.set()

    exe=Path(os.environ["APPDATA"])/"npm/node_modules/@opencode/cli/bin/opencode.exe"
    tmp=bootstrap.LOCAL/"tmp"
    tmp.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as td, ThreadingHTTPServer(("127.0.0.1",0),Endpoint) as http:
        path=Path(td)
        port=http.server_address[1]
        settings=dict(baseURL=f"http://127.0.0.1:{port}/v1",timeout=12000,headerTimeout=12000,
                      chunkTimeout=12000)
        settings[kind]=1000
        settings["apiKey"]="local-test-value"
        provider=dict(env=["DF_FIXTURE_KEY"],settings=settings,models={"fixture":{"modelID":"fixture"}},
                      package="@opencode/ai/providers/openai-compatible")
        config={"model":"dfprobe/fixture","providers":{"dfprobe":provider}}
        (path/"opencode.json").write_text(json.dumps(config),encoding="utf8")
        threading.Thread(target=http.serve_forever,daemon=True).start()
        proc=subprocess.Popen([exe,"run","--archived","--model","dfprobe/fixture","Reply OK without tools."],
            cwd=path,env=dict(os.environ,DF_FIXTURE_KEY="local-test-value"),stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE)
        try:
            for _ in range(36):
                if done.wait(0.5) or proc.poll() is not None:
                    break
            if proc.poll() is not None and not done.is_set():
                print("CLI exited",proc.returncode,proc.stderr.read().decode("utf8","replace")[:280])
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=8)
            proc.stderr.close()
            http.shutdown()
    elapsed=observations[0] if observations else None
    print(kind, "observed close after %.2f s"%elapsed if elapsed is not None else "no early close",flush=True)
    return elapsed is not None and 0.65<=elapsed<4


if __name__=="__main__":
    results=[measure(name) for name in ("chunkTimeout","headerTimeout","timeout")]
    raise SystemExit(0 if all(results) else 1)
