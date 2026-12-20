import copy
import functools
import heapq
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
DASHBOARD_PATH = os.path.join(os.path.dirname(__file__), "dashboard.html")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})$")
ECOSYSTEMS = ("plain", "wren", "heron", "crane")
STAGE2_STATE_KEYS = {
    "teams", "deployments", "feed_token", "scanner_token", "ops_token", "used_tokens",
    "releases", "advisories", "scans", "changes", "exposures", "plans", "yanks",
    "freezes", "highest_day", "idempotency",
}
STAGE3_STATE_KEYS = STAGE2_STATE_KEYS | {"history", "as_of_floor"}
WREN_RE = re.compile(
    r"^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
HERON_RE = re.compile(
    r"^(?:(0|[1-9][0-9]{0,8})!)?"
    r"((?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){0,4})"
    r"(a(0|[1-9][0-9]{0,8})|b(0|[1-9][0-9]{0,8})|rc(0|[1-9][0-9]{0,8})"
    r"|\.post(0|[1-9][0-9]{0,8})|\.dev(0|[1-9][0-9]{0,8}))?$"
)
CRANE_RE = re.compile(r"^(?:(0|[1-9][0-9]{0,8}):)?([0-9A-Za-z.+~]+)(?:-([0-9A-Za-z.+~]+))?$")
CRANE_PART_RE = re.compile(r"[^0-9]*|[0-9]+")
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
        "exposures": {}, "plans": {}, "yanks": [], "freezes": [],
        "highest_day": 0, "idempotency": {}, "history": {}, "as_of_floor": 0,
        "scan_history": {}, "acceptances": [], "accepted_events": [],
        "next_sequence": 1, "baseline": None,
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
        record_snapshot(0)
        set_baseline(state)
        persist()
    else:
        migrated = False
        if "history" not in state:
            migrated = True
        state.setdefault("history", {})
        state.setdefault("as_of_floor", 0)
        for key, value in (("scan_history", {}), ("acceptances", []),
                           ("accepted_events", []), ("next_sequence", 1)):
            if key not in state:
                state[key] = value
                migrated = True
        for release in state["releases"]:
            release.setdefault("requires", [])
        for exposure in state["exposures"].values():
            exposure.setdefault("via", [exposure["package"]])
        for advisory in state["advisories"].values():
            advisory.setdefault("amended_day", None)
            advisory.setdefault("withdrawn_day", None)
        if not state.get("scan_history"):
            state["scan_history"] = {
                deployment_id: [{
                    "day": scan["day"], "sequence": 0,
                    "packages": copy.deepcopy(scan["packages"]),
                }]
                for deployment_id, scan in state["scans"].items()
            }
            migrated = True
        if state.get("baseline") is None:
            state["as_of_floor"] = state["highest_day"]
            set_baseline(state)
            migrated = True
        if migrated:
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


def ecosystem(value):
    if value not in ECOSYSTEMS:
        fail(422, "validation_failed", "Invalid ecosystem")
    return value


def version(value, kind="plain"):
    string(value)
    if len(value) > 64:
        fail(422, "validation_failed", "Invalid version")
    if kind == "plain":
        if not VERSION_RE.fullmatch(value):
            fail(422, "validation_failed", "Invalid version")
        return tuple(int(part) for part in value.split("."))
    if kind == "wren":
        match = WREN_RE.fullmatch(value)
        if not match:
            fail(422, "validation_failed", "Invalid version")
        core = tuple(int(match.group(i)) for i in range(1, 4))
        prerelease = match.group(4)
        identifiers = prerelease.split(".") if prerelease else None
        if identifiers:
            for item in identifiers:
                if item.isdigit() and (len(item) > 9 or (len(item) > 1 and item[0] == "0")):
                    fail(422, "validation_failed", "Invalid numeric pre-release identifier")
        return core, identifiers
    if kind == "heron":
        match = HERON_RE.fullmatch(value)
        if not match:
            fail(422, "validation_failed", "Invalid version")
        epoch = int(match.group(1) or 0)
        release = tuple(int(part) for part in match.group(2).split("."))
        suffix = match.group(3)
        if suffix is None:
            suffix_key = (4, 0)
        elif suffix.startswith(".dev"):
            suffix_key = (0, int(suffix[4:]))
        elif suffix.startswith("a"):
            suffix_key = (1, int(suffix[1:]))
        elif suffix.startswith("b"):
            suffix_key = (2, int(suffix[1:]))
        elif suffix.startswith("rc"):
            suffix_key = (3, int(suffix[2:]))
        else:
            suffix_key = (5, int(suffix[5:]))
        return epoch, release, suffix_key
    if kind == "crane":
        match = CRANE_RE.fullmatch(value)
        if not match or not match.group(2)[0].isdigit():
            fail(422, "validation_failed", "Invalid version")
        upstream = match.group(2)
        revision = match.group(3) or "0"
        for part in (upstream, revision):
            if any(len(run) > 9 for run in re.findall(r"[0-9]+", part)):
                fail(422, "validation_failed", "Invalid numeric version run")
        return int(match.group(1) or 0), upstream, revision
    fail(422, "validation_failed", "Invalid ecosystem")


def _compare_sequences(left, right):
    for a, b in zip(left, right):
        if a != b:
            return -1 if a < b else 1
    return (len(left) > len(right)) - (len(left) < len(right))


def _wren_identifiers_compare(left, right):
    for a, b in zip(left, right):
        if a == b:
            continue
        an, bn = a.isdigit(), b.isdigit()
        if an and bn:
            return (int(a) > int(b)) - (int(a) < int(b))
        if an != bn:
            return 1 if an else -1
        return -1 if a < b else 1
    return (len(left) > len(right)) - (len(left) < len(right))


def _crane_part_compare(left, right):
    i = j = 0
    while i < len(left) or j < len(right):
        while ((i < len(left) and not left[i].isdigit())
               or (j < len(right) and not right[j].isdigit())):
            a = left[i] if i < len(left) and not left[i].isdigit() else ""
            b = right[j] if j < len(right) and not right[j].isdigit() else ""
            def order(char):
                if char == "~":
                    return -1
                if not char:
                    return 0
                if char.isalpha():
                    return ord(char)
                return 1000 if char == "." else 1001
            oa, ob = order(a), order(b)
            if oa != ob:
                return -1 if oa < ob else 1
            if a:
                i += 1
            if b:
                j += 1
        astart, bstart = i, j
        while i < len(left) and left[i].isdigit():
            i += 1
        while j < len(right) and right[j].isdigit():
            j += 1
        an = left[astart:i].lstrip("0") or "0"
        bn = right[bstart:j].lstrip("0") or "0"
        if len(an) != len(bn):
            return -1 if len(an) < len(bn) else 1
        if an != bn:
            return -1 if an < bn else 1
    return 0


def compare_versions(left, right, kind):
    a, b = version(left, kind), version(right, kind)
    if kind == "plain":
        return _compare_sequences(a, b)
    if kind == "wren":
        core = _compare_sequences(a[0], b[0])
        if core:
            return core
        if a[1] is None or b[1] is None:
            return 0 if a[1] is None and b[1] is None else (1 if a[1] is None else -1)
        return _wren_identifiers_compare(a[1], b[1])
    if kind == "heron":
        if a[0] != b[0]:
            return -1 if a[0] < b[0] else 1
        release_a = a[1] + (0,) * (5 - len(a[1]))
        release_b = b[1] + (0,) * (5 - len(b[1]))
        release = _compare_sequences(release_a, release_b)
        if release:
            return release
        return _compare_sequences(a[2], b[2])
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    upstream = _crane_part_compare(a[1], b[1])
    return upstream or _crane_part_compare(a[2], b[2])


def valid_windows(value):
    if not isinstance(value, list) or not value:
        fail(422, "validation_failed", "Invalid windows")
    result = [integer(item, 0, 6) for item in value]
    if len(set(result)) != len(result):
        fail(422, "validation_failed", "Duplicate window")
    return result


def in_range(v, item, kind="plain"):
    low = item["introduced"]
    high = item["fixed"]
    return ((low is None or compare_versions(v, low, kind) >= 0)
            and (high is None or compare_versions(v, high, kind) < 0))


def ranges_hold(v, ranges, kind="plain"):
    return any(in_range(v, item, kind) for item in ranges)


def validated_range(value, kind):
    require_object(value, {"introduced", "fixed"}, {"introduced", "fixed"})
    low, high = value["introduced"], value["fixed"]
    if low is not None:
        version(low, kind)
    if high is not None:
        version(high, kind)
    if low is not None and high is not None and compare_versions(low, high, kind) >= 0:
        fail(422, "validation_failed", "Invalid range")
    return {"introduced": low, "fixed": high}


def validated_ranges(value, kind):
    if not isinstance(value, list) or not 1 <= len(value) <= 10:
        fail(422, "validation_failed", "Invalid ranges")
    return [validated_range(item, kind) for item in value]


def validated_requirements(value, kind, package):
    if not isinstance(value, list) or len(value) > 10:
        fail(422, "validation_failed", "Invalid requirements")
    requirements = []
    seen = set()
    for item in value:
        require_object(item, {"package", "range"}, {"package", "range"})
        required_package = string(item["package"], NAME_RE)
        if required_package == package or required_package in seen:
            fail(422, "validation_failed", "Invalid requirement package")
        seen.add(required_package)
        requirements.append({
            "package": required_package,
            "range": validated_range(item["range"], kind),
        })
    return requirements


def release_for(kind, package, value, view=None):
    data = state if view is None else view
    return next((release for release in data["releases"]
                 if release["ecosystem"] == kind and release["package"] == package
                 and compare_versions(release["version"], value, kind) == 0), None)


def requirements_for(kind, package, value, view=None):
    release = release_for(kind, package, value, view)
    return [] if release is None else release.get("requires", [])


def current_config(deployment_id, day, view=None):
    data = state if view is None else view
    result = dict(data["deployments"][deployment_id])
    for change in data["changes"].get(deployment_id, []):
        if change["day"] <= day:
            result.update(change["values"])
    return result


def latest_scan(deployment_id, data, day):
    history = data.get("scan_history", {}).get(deployment_id, [])
    eligible = [scan for scan in history if scan["day"] <= day]
    if eligible:
        return max(eligible, key=lambda scan: (scan["day"], scan["sequence"]))
    scan = data["scans"].get(deployment_id)
    return scan if scan is not None and scan["day"] <= day else None


def deployment_packages(deployment_id, view=None, day=None):
    data = state if view is None else view
    requested_day = data["highest_day"] if day is None else day
    scan = latest_scan(deployment_id, data, requested_day)
    packages = scan["packages"] if scan else []
    return sorted((dict(item) for item in packages), key=lambda x: (x["ecosystem"], x["package"]))


def dependency_via(deployment_id, ecosystem_name, package, view=None, day=None):
    data = state if view is None else view
    running = {(item["ecosystem"], item["package"]): item["version"]
               for item in deployment_packages(deployment_id, data, day)}
    edges = {key: set() for key in running}
    incoming = set()
    for key, installed_version in running.items():
        kind, parent_package = key
        for requirement in requirements_for(kind, parent_package, installed_version, data):
            target = (kind, requirement["package"])
            if target in running:
                edges[key].add(target)
                incoming.add(target)
    target = (ecosystem_name, package)
    roots = sorted((key for key in running if key not in incoming),
                   key=lambda key: key[1])
    via = []
    for root in roots:
        seen = set()
        pending = [root]
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            pending.extend(sorted(edges[current] - seen, reverse=True))
        if target in seen:
            via.append(root[1])
    return via


HISTORY_KEYS = (
    "teams", "deployments", "releases", "advisories", "scans", "changes",
    "exposures", "highest_day",
)
BASELINE_KEYS = (
    "teams", "deployments", "releases", "advisories", "scans", "scan_history",
    "changes", "exposures", "yanks", "freezes", "acceptances", "highest_day",
)


def snapshot_data(data):
    return {key: copy.deepcopy(data[key]) for key in HISTORY_KEYS}


def record_snapshot(day):
    state["history"][str(day)] = snapshot_data(state)


def set_baseline(data):
    data["baseline"] = {key: copy.deepcopy(data[key]) for key in BASELINE_KEYS}


def refresh_scans(data):
    current = {}
    for deployment_id, scans in data["scan_history"].items():
        if scans:
            current[deployment_id] = max(
                scans, key=lambda scan: (scan["day"], scan["sequence"]))
    data["scans"] = {
        deployment_id: {"day": scan["day"], "packages": copy.deepcopy(scan["packages"])}
        for deployment_id, scan in current.items()
    }


def apply_timeline_event(data, event):
    if event.get("replay"):
        return
    path = event["path"]
    body = event["body"]
    response = event["response"]
    if path == "/tokens":
        role = body.get("role", "team")
        team_id = body.get("team_id")
        if role == "team":
            data["teams"][team_id]["token"] = body["token"]
        else:
            data[role + "_token"] = body["token"]
    elif path == "/releases":
        data["releases"].append(copy.deepcopy(response["release"]))
    elif path == "/yanks":
        data["yanks"].append(copy.deepcopy(response["yank"]))
    elif path == "/advisories":
        advisory = copy.deepcopy(response["advisory"])
        advisory.setdefault("amended_day", None)
        advisory.setdefault("withdrawn_day", None)
        data["advisories"][advisory["advisory_id"]] = advisory
    elif path == "/acceptances":
        acceptance = copy.deepcopy(response["acceptance"])
        acceptance["sequence"] = event["sequence"]
        data["acceptances"].append(acceptance)
    elif path == "/freezes":
        data["freezes"].append(copy.deepcopy(response["freeze"]))
    elif re.fullmatch(r"/advisories/[^/]+/amendments", path):
        advisory_id = path.split("/")[2]
        advisory = data["advisories"][advisory_id]
        if "ranges" in body:
            advisory["ranges"] = copy.deepcopy(response["advisory"]["ranges"])
        if "severity" in body:
            advisory["severity"] = response["advisory"]["severity"]
        advisory["amended_day"] = event["day"]
    elif re.fullmatch(r"/advisories/[^/]+/withdrawal", path):
        advisory = data["advisories"][path.split("/")[2]]
        advisory["withdrawn_day"] = event["day"]
    elif re.fullmatch(r"/deployments/[^/]+/scans", path):
        deployment_id = path.split("/")[2]
        scan = {
            "day": event["day"], "sequence": event["sequence"],
            "packages": copy.deepcopy(response["deployment"]["packages"]),
        }
        data["scan_history"].setdefault(deployment_id, []).append(scan)
        refresh_scans(data)
    elif re.fullmatch(r"/deployments/[^/]+/changes", path):
        deployment_id = path.split("/")[2]
        values = {key: value for key, value in body.items()
                  if key in ("criticality", "windows")}
        data["changes"].setdefault(deployment_id, []).append({
            "day": event["day"], "values": values,
            "sequence": event["sequence"],
        })


def historical_state(day, known=None):
    baseline = state.get("baseline")
    if baseline is None:
        fail(422, "validation_failed", "No history is available for that day")
    result = fresh_state()
    for key in BASELINE_KEYS:
        result[key] = copy.deepcopy(baseline[key])
    result["as_of_floor"] = state.get("as_of_floor", 0)
    result["history"] = copy.deepcopy(state.get("history", {}))
    result["highest_day"] = baseline["highest_day"]
    events = state.get("accepted_events", [])
    cutoff = state.get("next_sequence", 1)
    if known is not None:
        cutoff = min((event["sequence"] for event in events
                      if event["day"] > known), default=cutoff)
    selected = [event for event in events if event["sequence"] < cutoff]
    selected.sort(key=lambda event: (event["day"], event["sequence"]))
    for event in selected:
        if event["day"] > day or event.get("replay"):
            continue
        apply_timeline_event(result, event)
        result["highest_day"] = max(result["highest_day"], event["day"])
        if re.fullmatch(r"/advisories/[^/]+/(amendments|withdrawal)", event["path"]):
            reconcile_exposures(
                event["day"], result,
                advisory_ids={event["path"].split("/")[2]},
            )
        elif re.fullmatch(r"/deployments/[^/]+/scans", event["path"]):
            reconcile_exposures(
                event["day"], result,
                deployment_ids={event["path"].split("/")[2]},
            )
        elif event["path"] == "/advisories":
            reconcile_exposures(
                event["day"], result,
                advisory_ids={event["response"]["advisory"]["advisory_id"]},
            )
    for event in selected:
        if not re.fullmatch(r"/advisories/[^/]+/exploited", event["path"]):
            continue
        advisory_id = event["path"].split("/")[2]
        advisory = result["advisories"].get(advisory_id)
        since = event["body"].get("since", event["day"])
        if advisory is not None and since <= day:
            advisory["exploited_day"] = since
    result["highest_day"] = day
    reconcile_exposures(day, result)
    return result


def rebuild_deployment_exposures(deployment_id):
    baseline = state.get("baseline")
    if baseline is None:
        fail(422, "validation_failed", "No history is available for that deployment")
    result = fresh_state()
    for key in BASELINE_KEYS:
        result[key] = copy.deepcopy(baseline[key])
    events = sorted(
        (event for event in state.get("accepted_events", []) if not event.get("replay")),
        key=lambda event: (event["day"], event["sequence"]),
    )
    for event in events:
        apply_timeline_event(result, event)
        path = event["path"]
        if path == "/advisories":
            reconcile_exposures(
                event["day"], result, deployment_ids={deployment_id},
                advisory_ids={event["response"]["advisory"]["advisory_id"]},
            )
        elif re.fullmatch(r"/advisories/[^/]+/(amendments|withdrawal)", path):
            reconcile_exposures(
                event["day"], result, deployment_ids={deployment_id},
                advisory_ids={path.split("/")[2]},
            )
        elif (re.fullmatch(r"/deployments/[^/]+/scans", path)
              and path.split("/")[2] == deployment_id):
            reconcile_exposures(
                event["day"], result, deployment_ids={deployment_id},
            )
    reconcile_exposures(
        state["highest_day"], result, deployment_ids={deployment_id},
    )
    for key in [
        key for key, exposure in state["exposures"].items()
        if exposure["deployment_id"] == deployment_id
    ]:
        del state["exposures"][key]
    state["exposures"].update({
        key: exposure for key, exposure in result["exposures"].items()
        if exposure["deployment_id"] == deployment_id
    })


def parse_as_of(value):
    try:
        day = int(value)
    except (TypeError, ValueError):
        fail(422, "validation_failed", "Invalid as_of day")
    return integer(day, state.get("as_of_floor", 0), state["highest_day"])


def parse_known(value, as_of):
    try:
        day = int(value)
    except (TypeError, ValueError):
        fail(422, "validation_failed", "Invalid known day")
    return integer(day, as_of, state["highest_day"])


def exposure_key(deployment_id, advisory_id):
    return deployment_id + "\0" + advisory_id


def fix_duration(severity):
    return 7 if severity >= 90 else 30 if severity >= 70 else 90 if severity >= 40 else 180


def accepted_until(data, deployment_id, advisory_id, day):
    values = [item["until"] for item in data.get("acceptances", [])
              if item["deployment_id"] == deployment_id
              and item["advisory_id"] == advisory_id
              and item["from"] <= day <= item["until"]]
    return max(values) if values else None


def reconcile_exposures(day, view=None, deployment_ids=None, advisory_ids=None):
    data = state if view is None else view
    deployment_scope = set(data["deployments"]) if deployment_ids is None else set(deployment_ids)
    advisory_scope = set(data["advisories"]) if advisory_ids is None else set(advisory_ids)
    running = {}
    for deployment_id in deployment_scope:
        if deployment_id not in data["deployments"]:
            continue
        for item in deployment_packages(deployment_id, data, day):
            running[(deployment_id, item["ecosystem"], item["package"])] = item["version"]
    expected = {}
    for advisory_id in sorted(advisory_scope):
        if advisory_id not in data["advisories"]:
            continue
        advisory = data["advisories"][advisory_id]
        if (advisory["published_day"] > day
                or (advisory.get("withdrawn_day") is not None
                    and advisory["withdrawn_day"] <= day)):
            continue
        for deployment_id in sorted(deployment_scope):
            if deployment_id not in data["deployments"]:
                continue
            v = running.get((deployment_id, advisory["ecosystem"], advisory["package"]))
            if v is not None and ranges_hold(v, advisory["ranges"], advisory["ecosystem"]):
                key = exposure_key(deployment_id, advisory_id)
                expected[key] = {
                    "deployment_id": deployment_id, "advisory_id": advisory_id,
                    "ecosystem": advisory["ecosystem"],
                    "package": advisory["package"], "version": v,
                    "via": dependency_via(
                        deployment_id, advisory["ecosystem"], advisory["package"], data, day),
                }
    active = {}
    for key, exposure in data["exposures"].items():
        if exposure["closed_day"] is None:
            exposure_key_value = exposure_key(exposure["deployment_id"], exposure["advisory_id"])
            if (exposure["deployment_id"] in deployment_scope
                    and exposure["advisory_id"] in advisory_scope):
                active[exposure_key_value] = (key, exposure)
    for key, (_, exposure) in list(active.items()):
        if key not in expected:
            exposure["closed_day"] = day
    for key, current in expected.items():
        previous = active.get(key)
        if previous is None:
            advisory = data["advisories"][current["advisory_id"]]
            episode_id = key + "\0" + str(len(data["exposures"]))
            data["exposures"][episode_id] = {
                **current, "opened_day": day,
                "fix_by": day + fix_duration(advisory["severity"]), "closed_day": None,
            }
        else:
            previous[1].update(current)


def public_exposure(exposure, day):
    return public_exposure_from(exposure, day, state)


def public_exposure_from(exposure, day, view):
    advisory = view["advisories"][exposure["advisory_id"]]
    accepted = accepted_until(view, exposure["deployment_id"], exposure["advisory_id"], day)
    fix_by = exposure["opened_day"] + fix_duration(advisory["severity"])
    return {
        "deployment_id": exposure["deployment_id"], "advisory_id": exposure["advisory_id"],
        "ecosystem": exposure["ecosystem"], "package": exposure["package"], "version": exposure["version"],
        "via": exposure.get("via", [exposure["package"]]),
        "opened_day": exposure["opened_day"], "fix_by": fix_by,
        "accepted_until": accepted,
        "exploited": (advisory["exploited_day"] is not None
                      and advisory["exploited_day"] <= day),
        "overdue": accepted is None and day > fix_by,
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
        if prior["status"] in (200, 201):
            state["accepted_events"].append({
                "sequence": state["next_sequence"], "day": day,
                "path": path, "body": copy.deepcopy(body),
                "response": copy.deepcopy(prior["body"]), "replay": True,
            })
            state["next_sequence"] += 1
            persist()
        return prior["status"], prior["body"]
    is_scan = re.fullmatch(r"/deployments/[^/]+/scans", path) is not None
    minimum_day = max(state["as_of_floor"], state["highest_day"] - 14) if is_scan else state["highest_day"]
    if day < minimum_day:
        status, payload = error(409, "stale_time", "Request day is stale")
    else:
        snapshot = copy.deepcopy(state)
        try:
            status, payload = operation()
            if status in (200, 201):
                previous_highest_day = state["highest_day"]
                set_highest(day)
                state["accepted_events"].append({
                    "sequence": state["next_sequence"], "day": day,
                    "path": path, "body": copy.deepcopy(body),
                    "response": copy.deepcopy(payload), "replay": False,
                })
                state["next_sequence"] += 1
                if re.fullmatch(r"/deployments/[^/]+/scans", path):
                    deployment_id = path.split("/")[2]
                    if day < previous_highest_day:
                        rebuild_deployment_exposures(deployment_id)
                    else:
                        reconcile_exposures(
                            state["highest_day"], state,
                            deployment_ids={deployment_id},
                        )
                elif re.fullmatch(r"/advisories/[^/]+/(amendments|withdrawal)", path):
                    reconcile_exposures(
                        state["highest_day"], state,
                        advisory_ids={path.split("/")[2]},
                    )
                elif path == "/advisories":
                    reconcile_exposures(
                        state["highest_day"], state,
                        advisory_ids={payload["advisory"]["advisory_id"]},
                    )
        except APIError as exc:
            state.clear()
            state.update(snapshot)
            status, payload = error(exc.status, exc.code, exc.message)
        except Exception:
            state.clear()
            state.update(snapshot)
            raise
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


def deployment_json(deployment_id, day=None, view=None):
    data = state if view is None else view
    requested_day = data["highest_day"] if day is None else day
    config = current_config(deployment_id, requested_day, data)
    scan = latest_scan(deployment_id, data, requested_day)
    return {
        "deployment_id": deployment_id, "team_id": config["team_id"],
        "criticality": config["criticality"], "windows": config["windows"],
        "packages": deployment_packages(deployment_id, data, requested_day),
        "last_scan_day": scan["day"] if scan else None,
    }


def plans_for(day, slots):
    if slots == 0:
        return []
    candidates = []
    for exposure in state["exposures"].values():
        if exposure["closed_day"] is not None:
            continue
        deployment_id = exposure["deployment_id"]
        if accepted_until(state, deployment_id, exposure["advisory_id"], day) is not None:
            continue
        config = current_config(deployment_id, day)
        if day % 7 not in config["windows"]:
            continue
        if any(freeze["deployment_id"] == deployment_id
               and freeze["from"] <= day <= freeze["until"] for freeze in state["freezes"]):
            continue
        kind = exposure["ecosystem"]
        running = next((p for p in deployment_packages(deployment_id)
                        if p["ecosystem"] == kind and p["package"] == exposure["package"]), None)
        if not running:
            continue
        releases = [release for release in state["releases"]
                    if release["ecosystem"] == kind and release["package"] == exposure["package"]
                    and compare_versions(release["version"], running["version"], kind) > 0
                    and not is_yanked(release)]
        safe = [r for r in releases if not ranges_hold(
            r["version"], state["advisories"][exposure["advisory_id"]]["ranges"], kind)]
        if safe:
            advisory = state["advisories"][exposure["advisory_id"]]
            factor = 10 if advisory["exploited_day"] is not None and advisory["exploited_day"] <= day else 1
            fix_by = exposure["opened_day"] + fix_duration(
                state["advisories"][exposure["advisory_id"]]["severity"])
            overdue_factor = 5 if day > fix_by else 1
            weight = config["criticality"] * advisory["severity"] * factor * overdue_factor
            safe.sort(key=functools.cmp_to_key(
                lambda a, b: compare_versions(a["version"], b["version"], kind)))
            candidates.append({
                "weight": weight, "deployment_id": deployment_id,
                "advisory_id": exposure["advisory_id"], "ecosystem": kind,
                "package": exposure["package"], "exposure": exposure,
                "safe": safe,
            })
    candidates.sort(key=lambda item: (-item["weight"], item["deployment_id"], item["advisory_id"]))
    selected = []
    while True:
        added = False
        for candidate in candidates:
            pair = (candidate["deployment_id"], candidate["ecosystem"], candidate["package"])
            if any((u["deployment_id"], u["ecosystem"], u["package"]) == pair for u in selected):
                continue
            for release in candidate["safe"]:
                upgrade = {"deployment_id": candidate["deployment_id"],
                           "ecosystem": candidate["ecosystem"],
                           "package": candidate["package"], "version": release["version"]}
                proposed = selected + [upgrade]
                if plan_allowed(proposed, slots):
                    selected.append(upgrade)
                    added = True
                    break
            if added:
                break
        if added:
            continue
        for candidate in candidates:
            pair = (candidate["deployment_id"], candidate["ecosystem"], candidate["package"])
            if any((u["deployment_id"], u["ecosystem"], u["package"]) == pair for u in selected):
                continue
            for release in candidate["safe"]:
                root = {"deployment_id": candidate["deployment_id"],
                        "ecosystem": candidate["ecosystem"],
                        "package": candidate["package"], "version": release["version"]}
                group = dependency_upgrade_set(selected, root, candidate["exposure"], slots)
                if group:
                    selected.extend(group)
                    added = True
                    break
            if added:
                break
        if not added:
            return selected


def plan_slot_count(upgrades):
    groups = []
    count = 0
    for upgrade in upgrades:
        kind, package, target = upgrade["ecosystem"], upgrade["package"], upgrade["version"]
        if kind == "plain":
            count += 1
            continue
        if not any(group_kind == kind and group_package == package
                   and compare_versions(group_version, target, kind) == 0
                   for group_kind, group_package, group_version in groups):
            groups.append((kind, package, target))
            count += 1
    return count


def requirement_failure(deployment_id, upgrades):
    running = {(item["ecosystem"], item["package"]): item["version"]
               for item in deployment_packages(deployment_id)}
    changed = {}
    for upgrade in upgrades:
        if upgrade["deployment_id"] == deployment_id:
            changed[(upgrade["ecosystem"], upgrade["package"])] = upgrade["version"]
    if not changed:
        return None
    final = dict(running)
    final.update(changed)
    for source in sorted(final):
        source_version = final[source]
        for requirement in requirements_for(source[0], source[1], source_version):
            target = (source[0], requirement["package"])
            if source not in changed and target not in changed:
                continue
            target_version = final.get(target)
            if target_version is None or not in_range(
                    target_version, requirement["range"], source[0]):
                return source, target, requirement
    return None


def plan_allowed(upgrades, slots):
    if plan_slot_count(upgrades) > slots:
        return False
    seen = set()
    deployments = set()
    for upgrade in upgrades:
        pair = (upgrade["deployment_id"], upgrade["ecosystem"], upgrade["package"])
        if pair in seen:
            return False
        seen.add(pair)
        deployments.add(upgrade["deployment_id"])
    return all(requirement_failure(deployment_id, upgrades) is None
               for deployment_id in deployments)


def future_releases(ecosystem_name, package, installed_version):
    releases = [release for release in state["releases"]
                if release["ecosystem"] == ecosystem_name and release["package"] == package
                and compare_versions(release["version"], installed_version, ecosystem_name) > 0
                and not is_yanked(release)]
    return sorted(releases, key=functools.cmp_to_key(
        lambda left, right: compare_versions(left["version"], right["version"], ecosystem_name)))


def dependency_upgrade_set(selected, root, exposure, slots):
    deployment_id = root["deployment_id"]
    root_key = (deployment_id, root["ecosystem"], root["package"])
    fixed = {(item["deployment_id"], item["ecosystem"], item["package"])
             for item in selected}
    if root_key in fixed:
        return None
    current = {(item["ecosystem"], item["package"]): item["version"]
               for item in deployment_packages(deployment_id)}
    root_pair = (root["ecosystem"], root["package"])
    if root_pair not in current:
        return None
    local = {root_key: root}
    queue = [(1, 0, local)]
    sequence = 1
    visited = {((root_key, root["version"]),)}
    advisory = state["advisories"][exposure["advisory_id"]]
    while queue:
        _, _, assignments = heapq.heappop(queue)
        all_upgrades = selected + list(assignments.values())
        if plan_slot_count(all_upgrades) > slots:
            continue
        failure = requirement_failure(deployment_id, all_upgrades)
        if failure is None:
            target = assignments[root_key]["version"]
            if not ranges_hold(target, advisory["ranges"], root["ecosystem"]):
                return sorted(assignments.values(), key=lambda item: (
                    item["deployment_id"], item["ecosystem"], item["package"]))
            continue
        source, target, requirement = failure
        for package_key, range_constraint in (
                (target, requirement["range"]), (source, None)):
            full_key = (deployment_id, package_key[0], package_key[1])
            if (package_key not in current or full_key == root_key or full_key in fixed):
                continue
            for release in future_releases(
                    package_key[0], package_key[1], current[package_key]):
                if (range_constraint is not None
                        and not in_range(release["version"], range_constraint, package_key[0])):
                    continue
                previous = assignments.get(full_key)
                if previous is not None and previous["version"] == release["version"]:
                    continue
                updated = dict(assignments)
                updated[full_key] = {
                    "deployment_id": deployment_id, "ecosystem": package_key[0],
                    "package": package_key[1], "version": release["version"],
                }
                key = tuple(sorted((item_key, item["version"])
                                   for item_key, item in updated.items()))
                if key in visited:
                    continue
                visited.add(key)
                sequence += 1
                heapq.heappush(queue, (len(updated), sequence, updated))
    return None


def is_yanked(release):
    kind, package = release["ecosystem"], release["package"]
    return any(yank["ecosystem"] == kind and yank["package"] == package
               and compare_versions(yank["version"], release["version"], kind) == 0
               for yank in state["yanks"])


def export_document():
    data = copy.deepcopy(state)
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return {"state": {"format": "exposure-stage-4", "data": data,
                      "sha256": hashlib.sha256(encoded).hexdigest()}}


def validate_import(document):
    if not isinstance(document, dict) or set(document) != {"format", "data", "sha256"}:
        fail(422, "validation_failed", "Invalid export document")
    format_name = document["format"]
    is_stage2 = format_name == "exposure-stage-2"
    is_stage3 = format_name == "exposure-stage-3"
    is_stage4 = format_name == "exposure-stage-4"
    if not (is_stage2 or is_stage3 or is_stage4) or not isinstance(document["data"], dict):
        fail(422, "validation_failed", "Invalid export document")
    data = document["data"]
    expected_keys = (STAGE2_STATE_KEYS if is_stage2 else
                     STAGE3_STATE_KEYS if is_stage3 else set(fresh_state()))
    if set(data) != expected_keys:
        fail(422, "validation_failed", "Invalid export document")
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if not isinstance(document["sha256"], str) or not hashlib.sha256(encoded).hexdigest() == document["sha256"]:
        fail(422, "validation_failed", "Invalid export document")
    if (not isinstance(data["highest_day"], int) or isinstance(data["highest_day"], bool)
            or data["highest_day"] < 0):
        fail(422, "validation_failed", "Invalid export document")
    if not all(isinstance(data[key], dict) for key in
               ("teams", "deployments", "scans", "changes", "advisories", "exposures", "plans",
                "idempotency")):
        fail(422, "validation_failed", "Invalid export document")
    if (not isinstance(data["releases"], list) or not isinstance(data["used_tokens"], list)
            or not isinstance(data["yanks"], list) or not isinstance(data["freezes"], list)):
        fail(422, "validation_failed", "Invalid export document")
    if is_stage3 or is_stage4:
        if not isinstance(data["history"], dict) or not data["history"]:
            fail(422, "validation_failed", "Invalid export document")
        integer(data["as_of_floor"], 0, data["highest_day"])
        for day_key, snapshot in data["history"].items():
            if (not isinstance(day_key, str) or not day_key.isdigit()
                    or not isinstance(snapshot, dict) or set(snapshot) != set(HISTORY_KEYS)):
                fail(422, "validation_failed", "Invalid export document")
            day = int(day_key)
            if (str(day) != day_key or day > data["highest_day"]
                    or snapshot["highest_day"] != day
                    or not all(isinstance(snapshot[key], dict) for key in
                               ("teams", "deployments", "advisories", "scans", "changes", "exposures"))
                    or not isinstance(snapshot["releases"], list)):
                fail(422, "validation_failed", "Invalid export document")
        if str(data["as_of_floor"]) not in data["history"]:
            fail(422, "validation_failed", "Invalid export document")
    if is_stage4:
        if (not isinstance(data["scan_history"], dict)
                or not isinstance(data["acceptances"], list)
                or not isinstance(data["accepted_events"], list)
                or not isinstance(data["next_sequence"], int)
                or isinstance(data["next_sequence"], bool)
                or data["next_sequence"] < 1
                or not isinstance(data["baseline"], dict)
                or set(data["baseline"]) != set(BASELINE_KEYS)):
            fail(422, "validation_failed", "Invalid export document")
        if any(not isinstance(scans, list) for scans in data["scan_history"].values()):
            fail(422, "validation_failed", "Invalid export document")
        for event in data["accepted_events"]:
            if (not isinstance(event, dict)
                    or set(event) != {"sequence", "day", "path", "body", "response", "replay"}
                    or not isinstance(event["sequence"], int)
                    or isinstance(event["sequence"], bool)
                    or event["sequence"] < 1
                    or not isinstance(event["day"], int)
                    or isinstance(event["day"], bool)
                    or not isinstance(event["path"], str)
                    or not isinstance(event["body"], dict)
                    or not isinstance(event["response"], dict)
                    or not isinstance(event["replay"], bool)):
                fail(422, "validation_failed", "Invalid export document")
        if (len({event["sequence"] for event in data["accepted_events"]})
                != len(data["accepted_events"])
                or any(event["sequence"] >= data["next_sequence"]
                       for event in data["accepted_events"])):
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
        allowed_release_keys = {"ecosystem", "package", "version", "day"}
        required_release_keys = set(allowed_release_keys)
        if is_stage3 or is_stage4:
            allowed_release_keys.add("requires")
            required_release_keys.add("requires")
        require_object(release, allowed_release_keys, required_release_keys)
        kind = ecosystem(release["ecosystem"])
        package = string(release["package"], NAME_RE)
        version(release["version"], kind)
        day_value(release["day"])
        release["requires"] = (
            validated_requirements(release["requires"], kind, package)
            if is_stage3 or is_stage4 else []
        )
    for freeze in data["freezes"]:
        require_object(freeze, {"deployment_id", "from", "until", "day"},
                       {"deployment_id", "from", "until", "day"})
        if freeze["deployment_id"] not in data["deployments"]:
            fail(422, "validation_failed", "Invalid export document")
        for field in ("from", "until", "day"):
            day_value(freeze[field])
        if freeze["from"] < freeze["day"] or freeze["until"] < freeze["from"]:
            fail(422, "validation_failed", "Invalid export document")
    for key, value in data["idempotency"].items():
        if (not isinstance(key, str) or not isinstance(value, dict)
                or set(value) != {"fingerprint", "status", "body"}
                or not isinstance(value["fingerprint"], str)
                or not isinstance(value["status"], int) or isinstance(value["status"], bool)
                or value["status"] < 100 or value["status"] > 599):
            fail(422, "validation_failed", "Invalid export document")
    new = copy.deepcopy(data)
    if is_stage2:
        new["history"] = {}
        new["as_of_floor"] = new["highest_day"]
        for exposure in new["exposures"].values():
            exposure["via"] = dependency_via(
                exposure["deployment_id"], exposure["ecosystem"], exposure["package"], new)
        new["history"][str(new["highest_day"])] = snapshot_data(new)
    if is_stage2 or is_stage3:
        new["as_of_floor"] = new["highest_day"]
        new["scan_history"] = {
            deployment_id: [{
                "day": scan["day"], "sequence": 0,
                "packages": copy.deepcopy(scan["packages"]),
            }]
            for deployment_id, scan in new["scans"].items()
        }
        new["acceptances"] = []
        new["accepted_events"] = []
        new["next_sequence"] = 1
        for advisory in new["advisories"].values():
            advisory.setdefault("amended_day", None)
            advisory.setdefault("withdrawn_day", None)
        set_baseline(new)
    return new


def import_stage1(document):
    if not isinstance(document, dict) or set(document) not in (
            {"format", "data"}, {"format", "data", "sha256"}):
        fail(422, "validation_failed", "Invalid stage-1 export document")
    old = document["data"]
    legacy = {"teams", "deployments", "feed_token", "scanner_token", "ops_token", "used_tokens",
              "releases", "advisories", "scans", "changes", "exposures", "plans",
              "highest_day", "idempotency"}
    if document["format"] != "exposure-stage-1" or not isinstance(old, dict) or set(old) != legacy:
        fail(422, "validation_failed", "Invalid stage-1 export document")
    if "sha256" in document:
        encoded = json.dumps(old, sort_keys=True, separators=(",", ":")).encode()
        if (not isinstance(document["sha256"], str)
                or hashlib.sha256(encoded).hexdigest() != document["sha256"]):
            fail(422, "validation_failed", "Invalid stage-1 export checksum")
    if not isinstance(old["releases"], list) or not isinstance(old["advisories"], dict):
        fail(422, "validation_failed", "Invalid stage-1 export document")
    new = fresh_state()
    for key in legacy:
        new[key] = copy.deepcopy(old[key])
    for release in new["releases"]:
        if not isinstance(release, dict) or not {"package", "version", "day"} <= set(release):
            fail(422, "validation_failed", "Invalid stage-1 release")
        release["ecosystem"] = "plain"
        release["requires"] = []
        string(release["package"], NAME_RE)
        version(release["version"], "plain")
        day_value(release["day"])
    for advisory in new["advisories"].values():
        if not isinstance(advisory, dict) or not {"package", "ranges"} <= set(advisory):
            fail(422, "validation_failed", "Invalid stage-1 advisory")
        advisory["ecosystem"] = "plain"
        string(advisory["package"], NAME_RE)
        for item in advisory["ranges"]:
            if item["introduced"] is not None:
                version(item["introduced"], "plain")
            if item["fixed"] is not None:
                version(item["fixed"], "plain")
    for scan in new["scans"].values():
        for package in scan["packages"]:
            package["ecosystem"] = "plain"
            version(package["version"], "plain")
    for exposure in new["exposures"].values():
        exposure["ecosystem"] = new["advisories"][exposure["advisory_id"]]["ecosystem"]
        exposure["via"] = dependency_via(
            exposure["deployment_id"], exposure["ecosystem"], exposure["package"], new)
    for plan in new["plans"].values():
        for upgrade in plan["upgrades"]:
            upgrade["ecosystem"] = "plain"
    new["as_of_floor"] = new["highest_day"]
    new["history"][str(new["highest_day"])] = snapshot_data(new)
    new["scan_history"] = {
        deployment_id: [{
            "day": scan["day"], "sequence": 0,
            "packages": copy.deepcopy(scan["packages"]),
        }]
        for deployment_id, scan in new["scans"].items()
    }
    new["acceptances"] = []
    new["accepted_events"] = []
    new["next_sequence"] = 1
    for advisory in new["advisories"].values():
        advisory.setdefault("amended_day", None)
        advisory.setdefault("withdrawn_day", None)
    set_baseline(new)
    return new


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

    def send_html(self, status, content):
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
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
        if path == "/dashboard":
            with open(DASHBOARD_PATH, encoding="utf-8") as page:
                self.send_html(200, page.read())
            return
        if path == "/_test/export":
            self.send_json(200, export_document())
            return
        if path == "/summary":
            auth_role(self, "ops")
            query = parse_qs(parsed.query, keep_blank_values=True)
            if set(query) - {"as_of", "known"}:
                fail(422, "validation_failed", "Invalid query")
            if "as_of" in query and len(query["as_of"]) != 1:
                fail(422, "validation_failed", "Invalid as_of day")
            day = parse_as_of(query["as_of"][0]) if "as_of" in query else state["highest_day"]
            known = None
            if "known" in query:
                if "as_of" not in query or len(query["known"]) != 1:
                    fail(422, "validation_failed", "Invalid known day")
                known = parse_known(query["known"][0], day)
            view = historical_state(day, known) if "as_of" in query else state
            opened = [x for x in view["exposures"].values() if x["closed_day"] is None]
            exposures = [public_exposure_from(x, day, view) for x in opened]
            risk = 0
            for exp, public in zip(opened, exposures):
                dep = current_config(exp["deployment_id"], day, view)
                adv = view["advisories"][exp["advisory_id"]]
                if public["accepted_until"] is None:
                    risk += dep["criticality"] * adv["severity"] * (
                        10 if public["exploited"] else 1
                    ) * (5 if public["overdue"] else 1)
            self.send_json(200, {"day": day, "open_exposures": len(opened),
                                 "overdue": sum(x["overdue"] for x in exposures),
                                 "exploited_open": sum(x["exploited"] for x in exposures), "risk": risk})
            return
        match = re.fullmatch(r"/deployments/([^/]+)", path)
        if match:
            role = auth_role(self, "team_or_ops")
            dep_id = match.group(1)
            team_visible(role, dep_id)
            query = parse_qs(parsed.query, keep_blank_values=True)
            if set(query) - {"as_of"} or any(len(values) != 1 for values in query.values()):
                fail(422, "validation_failed", "Invalid query")
            day = parse_as_of(query["as_of"][0]) if "as_of" in query else None
            view = historical_state(day) if day is not None else state
            self.send_json(200, {"deployment": deployment_json(dep_id, day, view)})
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
            allowed = {"deployment_id", "limit", "after", "ecosystem", "as_of", "known"}
            if (set(query) - allowed
                    or any(key not in ("as_of", "known") and len(values) != 1
                           for key, values in query.items())):
                fail(422, "validation_failed", "Invalid query")
            dep_filter = query.get("deployment_id", [None])[0]
            if dep_filter is not None:
                dep_filter = string(dep_filter, ID_RE)
                team_visible(role, dep_filter)
            ecosystem_filter = (ecosystem(query["ecosystem"][0])
                                if "ecosystem" in query else None)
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
            if "as_of" in query and len(query["as_of"]) != 1:
                fail(422, "validation_failed", "Invalid as_of day")
            day = parse_as_of(query["as_of"][0]) if "as_of" in query else state["highest_day"]
            known = None
            if "known" in query:
                if "as_of" not in query or len(query["known"]) != 1:
                    fail(422, "validation_failed", "Invalid known day")
                known = parse_known(query["known"][0], day)
            view = historical_state(day, known) if "as_of" in query else state
            items = []
            for exp in view["exposures"].values():
                dep_id = exp["deployment_id"]
                if (exp["closed_day"] is not None or (dep_filter and dep_id != dep_filter)
                        or (ecosystem_filter and exp["ecosystem"] != ecosystem_filter)):
                    continue
                if role[0] == "team" and view["deployments"][dep_id]["team_id"] != role[1]:
                    continue
                if after and (dep_id, exp["advisory_id"]) <= tuple(after.split("/")):
                    continue
                items.append(exp)
            items.sort(key=lambda x: (x["deployment_id"], x["advisory_id"]))
            more = len(items) > limit
            items = items[:limit]
            self.send_json(200, {"exposures": [public_exposure_from(x, day, view) for x in items],
                                 "has_more": more})
            return
        auth_role(self, "any")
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
                record_snapshot(0)
                set_baseline(state)
                persist()
            self.send_json(204)
            return
        if path == "/_test/import":
            body = read_body(self)
            require_object(body, {"state"}, {"state"})
            document = body["state"]
            if isinstance(document, dict) and document.get("format") == "exposure-stage-1":
                new = import_stage1(document)
            else:
                new = validate_import(document)
            state.clear()
            state.update(new)
            if state.get("baseline") is None:
                set_baseline(state)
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
            require_object(body, {"ecosystem", "package", "version", "day", "requires"},
                           {"package", "version", "day"})
            kind = ecosystem(body.get("ecosystem", "plain"))
            package = string(body["package"], NAME_RE)
            version(body["version"], kind)
            requirements = validated_requirements(body.get("requires", []), kind, package)
            day = day_value(body["day"])
            def work():
                if any(r["ecosystem"] == kind and r["package"] == package
                       and compare_versions(r["version"], body["version"], kind) == 0
                       for r in state["releases"]):
                    fail(409, "already_released", "Release already exists")
                release = {"ecosystem": kind, "package": package, "version": body["version"],
                           "day": day, "requires": requirements}
                state["releases"].append(release)
                return 201, {"release": release}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        if path == "/yanks":
            require_object(body, {"ecosystem", "package", "version", "day"},
                           {"package", "version", "day"})
            kind = ecosystem(body.get("ecosystem", "plain"))
            package = string(body["package"], NAME_RE)
            version(body["version"], kind)
            day = day_value(body["day"])
            def work():
                release = next((r for r in state["releases"]
                                if r["ecosystem"] == kind and r["package"] == package
                                and compare_versions(r["version"], body["version"], kind) == 0), None)
                if release is None:
                    fail(409, "unknown_release", "Package version has not been released")
                if is_yanked(release):
                    fail(409, "already_yanked", "Release already yanked")
                yank = {"ecosystem": kind, "package": package,
                        "version": release["version"], "day": day}
                state["yanks"].append(yank)
                return 200, {"yank": yank}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        if path == "/advisories":
            require_object(body, {"advisory_id", "ecosystem", "package", "ranges", "severity", "likelihood", "day"},
                           {"advisory_id", "package", "ranges", "severity", "likelihood", "day"})
            advisory_id = string(body["advisory_id"], ID_RE)
            kind = ecosystem(body.get("ecosystem", "plain"))
            package = string(body["package"], NAME_RE)
            checked = validated_ranges(body["ranges"], kind)
            severity = integer(body["severity"], 0, 100)
            likelihood = integer(body["likelihood"], 0, 1000)
            day = day_value(body["day"])
            def work():
                if advisory_id in state["advisories"]:
                    fail(409, "already_exists", "Advisory already exists")
                advisory = {"advisory_id": advisory_id, "ecosystem": kind,
                            "package": package, "ranges": checked,
                            "severity": severity, "likelihood": likelihood, "published_day": day,
                            "exploited_day": None, "amended_day": None,
                            "withdrawn_day": None}
                state["advisories"][advisory_id] = advisory
                return 201, {"advisory": advisory}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/advisories/([^/]+)/amendments", path)
        if match:
            advisory_id = string(match.group(1), ID_RE)
            require_object(body, {"day", "ranges", "severity"}, {"day"})
            if "ranges" not in body and "severity" not in body:
                fail(422, "validation_failed", "An amendment is required")
            day = day_value(body["day"])
            ranges = None
            if "ranges" in body:
                ranges = validated_ranges(body["ranges"], ecosystem(
                    state["advisories"].get(advisory_id, {}).get("ecosystem", "plain")))
            severity = integer(body["severity"], 0, 100) if "severity" in body else None
            def work():
                advisory = state["advisories"].get(advisory_id)
                if advisory is None:
                    fail(404, "not_found", "Advisory not found")
                if advisory.get("withdrawn_day") is not None:
                    fail(409, "withdrawn", "Advisory has been withdrawn")
                if ranges is not None:
                    advisory["ranges"] = ranges
                if severity is not None:
                    advisory["severity"] = severity
                advisory["amended_day"] = day
                return 200, {"advisory": copy.deepcopy(advisory)}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/advisories/([^/]+)/withdrawal", path)
        if match:
            advisory_id = string(match.group(1), ID_RE)
            require_object(body, {"day"}, {"day"})
            day = day_value(body["day"])
            def work():
                advisory = state["advisories"].get(advisory_id)
                if advisory is None:
                    fail(404, "not_found", "Advisory not found")
                if advisory.get("withdrawn_day") is not None:
                    fail(409, "withdrawn", "Advisory has been withdrawn")
                advisory["withdrawn_day"] = day
                return 200, {"advisory": copy.deepcopy(advisory)}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        match = re.fullmatch(r"/advisories/([^/]+)/exploited", path)
        if match:
            advisory_id = string(match.group(1), ID_RE)
            require_object(body, {"day", "since"}, {"day"})
            day = day_value(body["day"])
            since = day_value(body["since"]) if "since" in body else day
            if since > day:
                fail(422, "validation_failed", "Invalid exploitation day")
            def work():
                advisory = state["advisories"].get(advisory_id)
                if advisory is None:
                    fail(404, "not_found", "Advisory not found")
                if advisory.get("withdrawn_day") is not None:
                    fail(409, "withdrawn", "Advisory has been withdrawn")
                if advisory["exploited_day"] is not None:
                    fail(409, "already_exploited", "Advisory already flagged")
                if since < advisory["published_day"]:
                    fail(409, "before_publication", "Exploitation predates publication")
                advisory["exploited_day"] = since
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
                require_object(item, {"ecosystem", "package", "version"}, {"package", "version"})
                kind = ecosystem(item.get("ecosystem", "plain"))
                package = string(item["package"], NAME_RE)
                version(item["version"], kind)
                package_key = (kind, package)
                if package_key in seen:
                    fail(422, "validation_failed", "Duplicate package")
                seen.add(package_key)
                checked.append({"ecosystem": kind, "package": package, "version": item["version"]})
            def work():
                if dep_id not in state["deployments"]:
                    fail(404, "not_found", "Deployment not found")
                for item in checked:
                    if not any(r["ecosystem"] == item["ecosystem"] and r["package"] == item["package"]
                               and compare_versions(r["version"], item["version"], item["ecosystem"]) == 0
                               for r in state["releases"]):
                        fail(409, "unknown_release", "Package version has not been released")
                state["scan_history"].setdefault(dep_id, []).append({
                    "day": day, "sequence": state["next_sequence"],
                    "packages": copy.deepcopy(checked),
                })
                refresh_scans(state)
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
        if path == "/freezes":
            require_object(body, {"deployment_id", "from", "until", "day"},
                           {"deployment_id", "from", "until", "day"})
            dep_id = string(body["deployment_id"], ID_RE)
            start_day = day_value(body["from"])
            until_day = day_value(body["until"])
            day = day_value(body["day"])
            if start_day < day or until_day < start_day:
                fail(422, "validation_failed", "Invalid freeze interval")
            def work():
                team_visible(role, dep_id)
                freeze = {"deployment_id": dep_id, "from": start_day,
                          "until": until_day, "day": day}
                state["freezes"].append(freeze)
                return 201, {"freeze": freeze}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        if path == "/acceptances":
            require_object(body, {"deployment_id", "advisory_id", "until", "day"},
                           {"deployment_id", "advisory_id", "until", "day"})
            dep_id = string(body["deployment_id"], ID_RE)
            advisory_id = string(body["advisory_id"], ID_RE)
            until = day_value(body["until"])
            day = day_value(body["day"])
            if until < day:
                fail(422, "validation_failed", "Invalid acceptance interval")
            def work():
                team_visible(role, dep_id)
                view = historical_state(day)
                if not any(exposure["deployment_id"] == dep_id
                           and exposure["advisory_id"] == advisory_id
                           and exposure["closed_day"] is None
                           for exposure in view["exposures"].values()):
                    fail(409, "not_exposed", "Deployment is not exposed to that advisory")
                acceptance = {
                    "deployment_id": dep_id, "advisory_id": advisory_id,
                    "from": day, "until": until,
                }
                state["acceptances"].append(acceptance)
                return 201, {"acceptance": acceptance}
            self.send_json(*idempotent(self, role, path, body, day, work))
            return
        auth_role(self, "any")
        fail(404, "not_found", "Route not found")

    def route_role(self, path):
        if path == "/tokens" or path == "/plans" or re.fullmatch(r"/deployments/[^/]+/changes", path):
            return "ops"
        if path == "/acceptances":
            return "team_or_ops"
        if path == "/freezes":
            return "team_or_ops"
        if (path == "/releases" or path == "/yanks" or path == "/advisories"
                or re.fullmatch(r"/advisories/[^/]+/(exploited|amendments|withdrawal)", path)):
            return "feed"
        if re.fullmatch(r"/deployments/[^/]+/scans", path):
            return "scanner"
        return "any"

    def check_post_path(self, path):
        match = re.fullmatch(r"/advisories/([^/]+)/(exploited|amendments|withdrawal)", path)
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
