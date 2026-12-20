import copy
import hashlib
import json
import os
import re
import sqlite3
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


DB_PATH = os.environ.get("STATE_DB", "/data/exposure.sqlite3")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})$")
lock = threading.RLock()
db = None
state = {}


class APIError(Exception):
    def __init__(self, status, code, message):
        self.status = status
        self.code = code
        self.message = message


def fail(status, code, message):
    raise APIError(status, code, message)


def error(status, code, message):
    return status, {"error": {"code": code, "message": message}}


def fresh_state():
    return {
        "teams": {}, "deployments": {}, "feed_token": None,
        "scanner_token": None, "ops_token": None, "used_tokens": [],
        "releases": [], "advisories": {}, "scans": {}, "changes": {},
        "exposures": {}, "plans": {}, "highest_day": 0, "idempotency": {},
    }


def persist():
    db.execute("INSERT OR REPLACE INTO state(key, value) VALUES('main', ?)",
               (json.dumps(state, separators=(",", ":"), sort_keys=True),))
    db.commit()


def initialize():
    global db, state
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    row = db.execute("SELECT value FROM state WHERE key='main'").fetchone()
    state = json.loads(row[0]) if row else fresh_state()
    if not row:
        persist()


def require_object(value, allowed, required):
    if not isinstance(value, dict) or set(value) - set(allowed) or set(required) - set(value):
        fail(422, "validation_failed", "Invalid request body")


def string(value, pattern=None):
    if not isinstance(value, str) or not value or (pattern and not pattern.fullmatch(value)):
        fail(422, "validation_failed", "Invalid string")
    return value


def integer(value, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum or value > maximum:
        fail(422, "validation_failed", "Invalid integer")
    return value


def day_value(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        fail(422, "validation_failed", "Invalid day")
    return value


def version(value):
    string(value, VERSION_RE)
    return tuple(int(part) for part in value.split("."))


def valid_windows(value):
    if not isinstance(value, list) or not value:
        fail(422, "validation_failed", "Invalid windows")
    result = [integer(item, 0, 6) for item in value]
    if len(set(result)) != len(result):
        fail(422, "validation_failed", "Duplicate window")
    return result


def in_range(v, item):
    low = item["introduced"]
    high = item["fixed"]
    return (low is None or v >= version(low)) and (high is None or v < version(high))


def ranges_hold(v, ranges):
    return any(in_range(v, item) for item in ranges)


def current_config(deployment_id, day):
    result = dict(state["deployments"][deployment_id])
    for change in state["changes"].get(deployment_id, []):
        if change["day"] <= day:
            result.update(change["values"])
    return result


def deployment_packages(deployment_id):
    scan = state["scans"].get(deployment_id)
    packages = scan["packages"] if scan else []
    return sorted((dict(item) for item in packages), key=lambda x: x["package"])


def exposure_key(deployment_id, advisory_id):
    return deployment_id + "\0" + advisory_id


def reconcile_exposures(day):
    running = {}
    for deployment_id in state["deployments"]:
        for item in deployment_packages(deployment_id):
            running[(deployment_id, item["package"])] = item["version"]
    expected = {}
    for advisory_id, advisory in state["advisories"].items():
        if advisory["published_day"] > day:
            continue
        for deployment_id in state["deployments"]:
            v = running.get((deployment_id, advisory["package"]))
            if v is not None and ranges_hold(version(v), advisory["ranges"]):
                key = exposure_key(deployment_id, advisory_id)
                expected[key] = {
                    "deployment_id": deployment_id, "advisory_id": advisory_id,
                    "package": advisory["package"], "version": v,
                }
    active = {}
    for key, exposure in state["exposures"].items():
        if exposure["closed_day"] is None:
            active[exposure_key(exposure["deployment_id"], exposure["advisory_id"])] = (key, exposure)
    for key, (_, exposure) in list(active.items()):
        if key not in expected:
            exposure["closed_day"] = day
    for key, current in expected.items():
        previous = active.get(key)
        if previous is None:
            advisory = state["advisories"][current["advisory_id"]]
            severity = advisory["severity"]
            duration = 7 if severity >= 90 else 30 if severity >= 70 else 90 if severity >= 40 else 180
            episode_id = key + "\0" + str(len(state["exposures"]))
            state["exposures"][episode_id] = {
                **current, "opened_day": day, "fix_by": day + duration, "closed_day": None,
            }
        else:
            previous[1].update(current)


def public_exposure(exposure, day):
    advisory = state["advisories"][exposure["advisory_id"]]
    return {
        "deployment_id": exposure["deployment_id"], "advisory_id": exposure["advisory_id"],
        "package": exposure["package"], "version": exposure["version"],
        "opened_day": exposure["opened_day"], "fix_by": exposure["fix_by"],
        "exploited": advisory["exploited_day"] is not None,
        "overdue": day > exposure["fix_by"],
    }


def set_highest(day):
    state["highest_day"] = max(state["highest_day"], day)


def auth_role(handler, required):
    header = handler.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        fail(401, "unauthenticated", "A valid bearer token is required")
    token = header[7:]
    role = None
    for team_id, team in state["teams"].items():
        if team["token"] == token:
            role = ("team", team_id)
            break
    if role is None:
        for key in ("feed", "scanner", "ops"):
            if state[key + "_token"] == token:
                role = (key, None)
                break
    if role is None:
        fail(401, "unauthenticated", "A valid bearer token is required")
    if required == "any":
        pass
    elif required == "team_or_ops":
        if role[0] not in ("team", "ops"):
            fail(403, "forbidden", "Caller cannot access this resource")
    elif required == "team_or_ops_team":
        if role[0] not in ("team", "ops"):
            fail(403, "forbidden", "Caller cannot access this resource")
    elif role[0] != required:
        fail(403, "forbidden", "Caller cannot access this resource")
    return role


def read_body(handler):
    raw_len = handler.headers.get("Content-Length", "0")
    try:
        length = int(raw_len)
        if length < 0 or length > 128_000_000:
            raise ValueError()
        raw = handler.rfile.read(length)
        value = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        fail(422, "validation_failed", "Malformed JSON body")
    if not isinstance(value, dict):
        fail(422, "validation_failed", "Body must be an object")
    return value


def idempotent(handler, role, path, body, day, operation):
    key = handler.headers.get("Idempotency-Key", "")
    if not 1 <= len(key) <= 200:
        fail(422, "validation_failed", "Invalid Idempotency-Key")
    caller = role[0] + (":" + role[1] if role[1] else "")
    idem_key = caller + "\0" + key
    fingerprint = json.dumps([path, body], sort_keys=True, separators=(",", ":"))
    prior = state["idempotency"].get(idem_key)
    if prior:
        if prior["fingerprint"] != fingerprint:
            fail(409, "idempotency_key_reuse", "Idempotency key was used for another request")
        return prior["status"], prior["body"]
    if day < state["highest_day"]:
        status, payload = error(409, "stale_time", "Request day is stale")
    else:
        snapshot = copy.deepcopy(state)
        try:
            status, payload = operation()
            if status in (200, 201):
                set_highest(day)
        except APIError as exc:
            state.clear()
            state.update(snapshot)
            status, payload = error(exc.status, exc.code, exc.message)
    state["idempotency"][idem_key] = {
        "fingerprint": fingerprint, "status": status, "body": payload,
    }
    persist()
    return status, payload


def team_visible(role, deployment_id):
    if deployment_id not in state["deployments"]:
        fail(404, "not_found", "Deployment not found")
    if role[0] == "team" and state["deployments"][deployment_id]["team_id"] != role[1]:
        fail(404, "not_found", "Deployment not found")


def deployment_json(deployment_id, day=None):
    config = current_config(deployment_id, state["highest_day"] if day is None else day)
    scan = state["scans"].get(deployment_id)
    return {
        "deployment_id": deployment_id, "team_id": config["team_id"],
        "criticality": config["criticality"], "windows": config["windows"],
        "packages": deployment_packages(deployment_id),
        "last_scan_day": scan["day"] if scan else None,
    }


def plans_for(day, slots):
    if slots == 0:
        return []
    candidates = []
    active = []
    for exposure in state["exposures"].values():
        if exposure["closed_day"] is None:
            active.append(exposure)
    for exposure in active:
        deployment_id = exposure["deployment_id"]
        config = current_config(deployment_id, day)
        if day % 7 not in config["windows"]:
            continue
        running = next((p for p in deployment_packages(deployment_id)
                        if p["package"] == exposure["package"]), None)
        if not running:
            continue
        releases = [version(r["version"]) for r in state["releases"]
                    if r["package"] == exposure["package"] and version(r["version"]) > version(running["version"])]
        safe = [r for r in releases if not ranges_hold(r, state["advisories"][exposure["advisory_id"]]["ranges"])]
        if safe:
            advisory = state["advisories"][exposure["advisory_id"]]
            factor = 10 if advisory["exploited_day"] is not None and advisory["exploited_day"] <= day else 1
            overdue_factor = 5 if day > exposure["fix_by"] else 1
            weight = config["criticality"] * advisory["severity"] * factor * overdue_factor
            candidates.append((weight, deployment_id, exposure["advisory_id"],
                               exposure["package"], min(safe)))
    candidates.sort(key=lambda c: (-c[0], c[1], c[2]))
    selected = []
    seen = set()
    for _, deployment_id, advisory_id, package, target in candidates:
        pair = (deployment_id, package)
        if pair in seen:
            continue
        selected.append({"deployment_id": deployment_id, "package": package,
                         "version": ".".join(str(x) for x in target)})
        seen.add(pair)
        if len(selected) == slots:
            break
    return selected


def export_document():
    data = copy.deepcopy(state)
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return {"state": {"format": "exposure-stage-1", "data": data,
                      "sha256": hashlib.sha256(encoded).hexdigest()}}


def validate_import(document):
    if not isinstance(document, dict) or set(document) != {"format", "data", "sha256"}:
        fail(422, "validation_failed", "Invalid export document")
    if document["format"] != "exposure-stage-1" or not isinstance(document["data"], dict):
        fail(422, "validation_failed", "Invalid export document")
    data = document["data"]
    if set(data) != set(fresh_state()):
        fail(422, "validation_failed", "Invalid export document")
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if not isinstance(document["sha256"], str) or not hashlib.sha256(encoded).hexdigest() == document["sha256"]:
        fail(422, "validation_failed", "Invalid export document")
    if (not isinstance(data["highest_day"], int) or isinstance(data["highest_day"], bool)
            or data["highest_day"] < 0):
        fail(422, "validation_failed", "Invalid export document")
    if not all(isinstance(data[key], dict) for key in
               ("teams", "deployments", "scans", "changes", "advisories", "exposures", "plans", "idempotency")):
        fail(422, "validation_failed", "Invalid export document")
    if not isinstance(data["releases"], list) or not isinstance(data["used_tokens"], list):
        fail(422, "validation_failed", "Invalid export document")
    tokens = []
    for key in ("feed_token", "scanner_token", "ops_token"):
        token = data[key]
        if token is not None and (not isinstance(token, str) or not token):
            fail(422, "validation_failed", "Invalid export document")
        if token is not None:
            tokens.append(token)
    for team_id, team in data["teams"].items():
        if not ID_RE.fullmatch(team_id) or not isinstance(team, dict) or set(team) != {"token"}:
            fail(422, "validation_failed", "Invalid export document")
        if not isinstance(team["token"], str) or not team["token"]:
            fail(422, "validation_failed", "Invalid export document")
        tokens.append(team["token"])
    if (not all(isinstance(token, str) and token for token in data["used_tokens"])
            or len(data["used_tokens"]) != len(set(data["used_tokens"]))
            or any(token not in data["used_tokens"] for token in tokens)):
        fail(422, "validation_failed", "Invalid export document")
    for deployment_id, deployment in data["deployments"].items():
        if (not ID_RE.fullmatch(deployment_id) or not isinstance(deployment, dict)
                or set(deployment) != {"team_id", "criticality", "windows"}
                or deployment["team_id"] not in data["teams"]):
            fail(422, "validation_failed", "Invalid export document")
        integer(deployment["criticality"], 1, 5)
        valid_windows(deployment["windows"])
    for release in data["releases"]:
        require_object(release, {"package", "version", "day"}, {"package", "version", "day"})
        string(release["package"], NAME_RE)
        version(release["version"])
        day_value(release["day"])
    for key, value in data["idempotency"].items():
        if (not isinstance(key, str) or not isinstance(value, dict)
                or set(value) != {"fingerprint", "status", "body"}
                or not isinstance(value["fingerprint"], str)
                or not isinstance(value["status"], int) or isinstance(value["status"], bool)
                or value["status"] < 100 or value["status"] > 599):
            fail(422, "validation_failed", "Invalid export document")
    return data


def validate_reset(body):
    require_object(body, {"teams", "deployments", "feed_token", "scanner_token", "ops_token"},
                   {"teams", "deployments", "feed_token", "scanner_token", "ops_token"})
    if not isinstance(body["teams"], list) or not isinstance(body["deployments"], list):
        fail(422, "validation_failed", "Invalid teams or deployments")
    new = fresh_state()
    tokens = []
    for item in body["teams"]:
        require_object(item, {"team_id", "token"}, {"team_id", "token"})
        team_id = string(item["team_id"], ID_RE)
        token = string(item["token"])
        if team_id in new["teams"]:
            fail(422, "validation_failed", "Duplicate team")
        new["teams"][team_id] = {"token": token}
        tokens.append(token)
    for key in ("feed_token", "scanner_token", "ops_token"):
        new[key] = string(body[key])
        tokens.append(new[key])
    for item in body["deployments"]:
        require_object(item, {"deployment_id", "team_id", "criticality", "windows"},
                       {"deployment_id", "team_id", "criticality", "windows"})
        dep_id = string(item["deployment_id"], ID_RE)
        team_id = string(item["team_id"], ID_RE)
        criticality = integer(item["criticality"], 1, 5)
        windows = valid_windows(item["windows"])
        if dep_id in new["deployments"] or team_id not in new["teams"]:
            fail(422, "validation_failed", "Invalid deployment reference")
        new["deployments"][dep_id] = {
            "team_id": team_id, "criticality": criticality, "windows": windows,
        }
    if len(tokens) != len(set(tokens)):
        fail(422, "validation_failed", "Tokens must be unique")
    new["used_tokens"] = tokens
    return new


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        return

    def send_json(self, status, payload=None):
        body = b"" if payload is None else json.dumps(payload, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        with lock:
            try:
                self.handle_get()
            except APIError as exc:
                self.send_json(exc.status, {"error": {"code": exc.code, "message": exc.message}})
            except Exception:
                traceback.print_exc()
                self.send_json(500, {"error": {"code": "internal_error", "message": "Internal server error"}})

    def do_POST(self):
        with lock:
            try:
                self.handle_post()
            except APIError as exc:
                self.send_json(exc.status, {"error": {"code": exc.code, "message": exc.message}})
            except Exception:
                traceback.print_exc()
                self.send_json(500, {"error": {"code": "internal_error", "message": "Internal server error"}})

    def handle_get(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/health":
            self.send_json(200, {"status": "ok"})
            return
        if path == "/_test/export":
            self.send_json(200, export_document())
            return
        if path == "/summary":
            role = auth_role(self, "ops")
            day = state["highest_day"]
            opened = [x for x in state["exposures"].values() if x["closed_day"] is None]
            exposures = [public_exposure(x, day) for x in opened]
            risk = 0
            for exp, public in zip(opened, exposures):
                dep = current_config(exp["deployment_id"], day)
                adv = state["advisories"][exp["advisory_id"]]
                risk += dep["criticality"] * adv["severity"] * (
                    10 if adv["exploited_day"] is not None and adv["exploited_day"] <= day else 1
                ) * (5 if day > exp["fix_by"] else 1)
            self.send_json(200, {"day": day, "open_exposures": len(opened),
                                 "overdue": sum(x["overdue"] for x in exposures),
                                 "exploited_open": sum(x["exploited"] for x in exposures), "risk": risk})
            return
        match = re.fullmatch(r"/deployments/([^/]+)", path)
        if match:
            role = auth_role(self, "team_or_ops")
            dep_id = match.group(1)
            team_visible(role, dep_id)
            self.send_json(200, {"deployment": deployment_json(dep_id)})
            return
        match = re.fullmatch(r"/advisories/([^/]+)", path)
        if match:
            auth_role(self, "ops")
            advisory_id = match.group(1)
            if advisory_id not in state["advisories"]:
                fail(404, "not_found", "Advisory not found")
            self.send_json(200, {"advisory": copy.deepcopy(state["advisories"][advisory_id])})
            return
        if path == "/exposures":
            role = auth_role(self, "team_or_ops")
            query = parse_qs(parsed.query, keep_blank_values=True)
            allowed = {"deployment_id", "limit", "after"}
            if set(query) - allowed or any(len(v) != 1 for v in query.values()):
                fail(422, "validation_failed", "Invalid query")
            dep_filter = query.get("deployment_id", [None])[0]
            if dep_filter is not None:
                dep_filter = string(dep_filter, ID_RE)
                team_visible(role, dep_filter)
            if "limit" in query:
                try:
                    limit = int(query["limit"][0])
                except ValueError:
                    fail(422, "validation_failed", "Invalid limit")
                limit = integer(limit, 1, 500)
            else:
                limit = 100
            after = query.get("after", [None])[0]
            if after is not None:
                pieces = after.split("/")
                if len(pieces) != 2 or not all(ID_RE.fullmatch(p) for p in pieces):
                    fail(422, "validation_failed", "Invalid cursor")
            items = []
            for exp in state["exposures"].values():
                dep_id = exp["deployment_id"]
                if exp["closed_day"] is not None or (dep_filter and dep_id != dep_filter):
                    continue
                if role[0] == "team" and state["deployments"][dep_id]["team_id"] != role[1]:
                    continue
                if after and (dep_id, exp["advisory_id"]) <= tuple(after.split("/")):
                    continue
                items.append(exp)
            items.sort(key=lambda x: (x["deployment_id"], x["advisory_id"]))
            more = len(items) > limit
            items = items[:limit]
            self.send_json(200, {"exposures": [public_exposure(x, state["highest_day"]) for x in items],
                                 "has_more": more})
            return
        fail(404, "not_found", "Route not found")

    def handle_post(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/_test/reset":
            body = read_body(self)
            new = validate_reset(body)
            with lock:
                state.clear()
                state.update(new)
                persist()
            self.send_json(204)
            return
        if path == "/_test/import":
            body = read_body(self)
            require_object(body, {"state"}, {"state"})
            new = validate_import(body["state"])
            state.clear()
            state.update(new)
            persist()
            self.send_json(204)
            return
        route = self.route_role(path)
        role = auth_role(self, route)
        self.check_post_path(path)
        body = read_body(self)
        if path == "/tokens":
            require_object(body, {"role", "team_id", "token", "day"}, {"token", "day"})
            if "role" not in body and "team_id" not in body:
                fail(422, "validation_failed", "A token target is required")
            new_role = string(body["role"]) if "role" in body else "team"
            if new_role not in ("team", "feed", "scanner"):
                fail(422, "validation_failed", "Invalid token role")
            if new_role == "team":
                if "team_id" not in body:
                    fail(422, "validation_failed", "team_id is required")
                target_id = string(body["team_id"], ID_RE)
            elif "team_id" in body:
                fail(422, "validation_failed", "team_id is only valid for a team token")
            else:
                target_id = None
            token = string(body["token"])
            day = day_value(body["day"])
            def work():
                if target_id is not None and target_id not in state["teams"]:
                    fail(404, "not_found", "Team not found")
                if token in state["used_tokens"]:
                    fail(409, "token_taken", "Token has already been used")
                state["used_tokens"].append(token)
                if target_id is not None:
                    state["teams"][target_id]["token"] = token
                else:
                    state[new_role + "_token"] = token
                return 200, {"token": {"team_id": target_id, "day": day}}
            result = idempotent(self, role, path, body, day, work)
            self.send_json(*result)
            return
        if path == "/releases":
            require_object(body, {"package", "version", "day"}, {"package", "version", "day"})
            package = string(body["package"], NAME_RE)
            ver = version(body["version"])
            day = day_value(body["day"])
            def work():
                if any(r["package"] == package and r["version"] == body["version"] for r in state["releases"]):
                    fail(409, "already_released", "Release already exists")
                release = {"package": package, "version": body["version"], "day": day}
                state["releases"].append(release)
                return 201, {"release": release}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        if path == "/advisories":
            require_object(body, {"advisory_id", "package", "ranges", "severity", "likelihood", "day"},
                           {"advisory_id", "package", "ranges", "severity", "likelihood", "day"})
            advisory_id = string(body["advisory_id"], ID_RE)
            package = string(body["package"], NAME_RE)
            ranges = body["ranges"]
            if not isinstance(ranges, list) or not 1 <= len(ranges) <= 10:
                fail(422, "validation_failed", "Invalid ranges")
            checked = []
            for item in ranges:
                require_object(item, {"introduced", "fixed"}, {"introduced", "fixed"})
                low = item["introduced"]
                high = item["fixed"]
                if low is not None:
                    version(low)
                if high is not None:
                    version(high)
                if low is not None and high is not None and version(low) >= version(high):
                    fail(422, "validation_failed", "Invalid range")
                checked.append({"introduced": low, "fixed": high})
            severity = integer(body["severity"], 0, 100)
            likelihood = integer(body["likelihood"], 0, 1000)
            day = day_value(body["day"])
            def work():
                if advisory_id in state["advisories"]:
                    fail(409, "already_exists", "Advisory already exists")
                advisory = {"advisory_id": advisory_id, "package": package, "ranges": checked,
                            "severity": severity, "likelihood": likelihood, "published_day": day,
                            "exploited_day": None}
                state["advisories"][advisory_id] = advisory
                reconcile_exposures(day)
                return 201, {"advisory": advisory}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/advisories/([^/]+)/exploited", path)
        if match:
            advisory_id = string(match.group(1), ID_RE)
            require_object(body, {"day"}, {"day"})
            day = day_value(body["day"])
            def work():
                advisory = state["advisories"].get(advisory_id)
                if advisory is None:
                    fail(404, "not_found", "Advisory not found")
                if advisory["exploited_day"] is not None:
                    fail(409, "already_exploited", "Advisory already flagged")
                advisory["exploited_day"] = day
                return 200, {"advisory": advisory}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/deployments/([^/]+)/scans", path)
        if match:
            dep_id = string(match.group(1), ID_RE)
            require_object(body, {"day", "packages"}, {"day", "packages"})
            day = day_value(body["day"])
            packages = body["packages"]
            if not isinstance(packages, list) or len(packages) > 30:
                fail(422, "validation_failed", "Invalid packages")
            checked = []
            seen = set()
            for item in packages:
                require_object(item, {"package", "version"}, {"package", "version"})
                package = string(item["package"], NAME_RE)
                version(item["version"])
                if package in seen:
                    fail(422, "validation_failed", "Duplicate package")
                seen.add(package)
                checked.append({"package": package, "version": item["version"]})
            def work():
                if dep_id not in state["deployments"]:
                    fail(404, "not_found", "Deployment not found")
                for item in checked:
                    if not any(r["package"] == item["package"] and r["version"] == item["version"]
                               for r in state["releases"]):
                        fail(409, "unknown_release", "Package version has not been released")
                state["scans"][dep_id] = {"day": day, "packages": checked}
                reconcile_exposures(day)
                return 200, {"deployment": deployment_json(dep_id, day)}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/deployments/([^/]+)/changes", path)
        if match:
            dep_id = string(match.group(1), ID_RE)
            require_object(body, {"day", "criticality", "windows"}, {"day"})
            if len(body) == 1:
                fail(422, "validation_failed", "A deployment change is required")
            day = day_value(body["day"])
            values = {}
            if "criticality" in body:
                values["criticality"] = integer(body["criticality"], 1, 5)
            if "windows" in body:
                values["windows"] = valid_windows(body["windows"])
            def work():
                if dep_id not in state["deployments"]:
                    fail(404, "not_found", "Deployment not found")
                state["changes"].setdefault(dep_id, []).append({"day": day, "values": values})
                return 200, {"deployment": deployment_json(dep_id, day)}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        if path == "/plans":
            require_object(body, {"day", "slots"}, {"day", "slots"})
            day = day_value(body["day"])
            slots = integer(body["slots"], 0, 1000)
            def work():
                if str(day) in state["plans"]:
                    fail(409, "already_planned", "A plan already exists for this day")
                upgrades = plans_for(day, slots)
                plan = {"day": day, "slots": slots, "upgrades": upgrades}
                state["plans"][str(day)] = plan
                return 201, {"plan": plan}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        auth_role(self, "any")
        fail(404, "not_found", "Route not found")

    def route_role(self, path):
        if path == "/tokens" or path == "/plans" or re.fullmatch(r"/deployments/[^/]+/changes", path):
            return "ops"
        if path == "/releases" or path == "/advisories" or re.fullmatch(r"/advisories/[^/]+/exploited", path):
            return "feed"
        if re.fullmatch(r"/deployments/[^/]+/scans", path):
            return "scanner"
        return "any"

    def check_post_path(self, path):
        match = re.fullmatch(r"/advisories/([^/]+)/exploited", path)
        if match:
            advisory_id = match.group(1)
            if advisory_id not in state["advisories"]:
                fail(404, "not_found", "Advisory not found")
            return
        match = re.fullmatch(r"/deployments/([^/]+)/(scans|changes)", path)
        if match:
            deployment_id = match.group(1)
            if deployment_id not in state["deployments"]:
                fail(404, "not_found", "Deployment not found")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    initialize()
    server = Server(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
