#!/usr/bin/env python3
"""Toy stage 4: concurrent shared counter with chosen increments."""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MIN_VALUE = 0
MAX_VALUE = 1_000_000
PAGE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")


class Counter:
    """One process-wide number, guarded so concurrent requests serialize."""

    def __init__(self, start=0):
        self._lock = threading.Lock()
        self._value = start

    def read(self):
        with self._lock:
            return self._value

    def increment(self, by=1):
        with self._lock:
            self._value += by
            return self._value

    def reset(self, value):
        with self._lock:
            self._value = value


COUNTER = Counter(0)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "toy-stage-4"

    def _send_json(self, status, payload):
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_empty(self, status):
        # 204 carries neither a body nor a Content-Length header.
        self.send_response(status)
        self.end_headers()

    def _read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _method_not_allowed(self, allow):
        self.send_response(405)
        self.send_header("Allow", allow)
        body = b'{"error":"method not allowed"}'
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_page(self):
        try:
            with open(PAGE_PATH, "rb") as handle:
                body = handle.read()
        except OSError:
            self._send_json(500, {"error": "page unavailable"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send_page()
        elif path == "/health":
            self._send_json(200, {"status": "ok"})
        elif path == "/counter":
            self._send_json(200, {"value": COUNTER.read()})
        elif path in ("/counter/increment", "/_test/reset"):
            self._method_not_allowed("POST")
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path == "/counter/increment":
            self._handle_increment()
        elif path == "/_test/reset":
            self._handle_reset()
        elif path in ("/", "/health", "/counter"):
            self._method_not_allowed("GET")
        else:
            self._send_json(404, {"error": "not found"})

    def _handle_increment(self):
        raw = self._read_body()
        by = 1
        if raw.strip():
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self._send_json(400, {"error": "invalid json"})
                return
            if not isinstance(payload, dict):
                self._send_json(400, {"error": "expected object"})
                return
            by = payload.get("by", 1)
        if isinstance(by, bool) or not isinstance(by, int) or by < 1:
            self._send_json(400, {"error": "by must be a positive integer"})
            return
        self._send_json(200, {"value": COUNTER.increment(by)})

    def _handle_reset(self):
        raw = self._read_body()
        try:
            payload = json.loads(raw.decode("utf-8")) if raw.strip() else None
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"error": "invalid json"})
            return
        if not isinstance(payload, dict):
            self._send_json(400, {"error": "expected object"})
            return
        if "value" not in payload:
            self._send_json(400, {"error": "missing value"})
            return
        value = payload["value"]
        if isinstance(value, bool) or not isinstance(value, int):
            self._send_json(400, {"error": "value must be an integer"})
            return
        if not (MIN_VALUE <= value <= MAX_VALUE):
            self._send_json(400, {"error": "value out of range"})
            return
        COUNTER.reset(value)
        self._send_empty(204)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


class CounterHTTPServer(ThreadingHTTPServer):
    request_queue_size = 64


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = CounterHTTPServer(("0.0.0.0", port), Handler)
    print("listening on 0.0.0.0:%d" % port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
