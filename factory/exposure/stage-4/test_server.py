import json
import os
import re
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

import server


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        server.DB_PATH = os.path.join(cls.temp.name, "state.sqlite3")
        server.initialize()
        cls.http = server.Server(("127.0.0.1", 0), server.Handler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.http.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()
        server.db.close()
        cls.temp.cleanup()

    def request(self, method, path, body=None, token=None, key=None):
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = "Bearer " + token
        if key:
            headers["Idempotency-Key"] = key
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            return exc.code, json.loads(raw) if raw else None

    def request_text(self, path):
        req = urllib.request.Request(self.base + path)
        with urllib.request.urlopen(req) as response:
            return response.status, response.read().decode()

    def setUp(self):
        status, _ = self.request("POST", "/_test/reset", {
            "teams": [{"team_id": "t1", "token": "team-token"}],
            "deployments": [{"deployment_id": "d1", "team_id": "t1",
                             "criticality": 3, "windows": [0, 3]}],
            "feed_token": "feed-token", "scanner_token": "scanner-token",
            "ops_token": "ops-token",
        })
        self.assertEqual(status, 204)

    def create_stage_four_exposure(self):
        self.request("POST", "/releases",
                     {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "stage4-r1")
        self.request("POST", "/releases",
                     {"package": "libz", "version": "2.0.0", "day": 0},
                     "feed-token", "stage4-r2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 1, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "stage4-s1")
        return self.request("POST", "/advisories", {
            "advisory_id": "A1", "package": "libz",
            "ranges": [{"introduced": "1.0.0", "fixed": "2.0.0"}],
            "severity": 75, "likelihood": 0, "day": 2,
        }, "feed-token", "stage4-a1")

    def test_scan_advisory_exposure_and_idempotent_retry(self):
        self.assertEqual(self.request("POST", "/releases",
            {"package": "libz", "version": "1.0.0", "day": 0},
            "feed-token", "release-1")[0], 201)
        scan = {"day": 2, "packages": [{"package": "libz", "version": "1.0.0"}]}
        self.assertEqual(self.request("POST", "/deployments/d1/scans", scan,
            "scanner-token", "scan-1")[0], 200)
        advisory = {"advisory_id": "A1", "package": "libz",
                    "ranges": [{"introduced": "1.0.0", "fixed": "1.2.0"}],
                    "severity": 75, "likelihood": 120, "day": 3}
        first = self.request("POST", "/advisories", advisory, "feed-token", "adv-1")
        self.assertEqual(first[0], 201)
        self.assertEqual(first[1]["advisory"]["published_day"], 3)
        self.assertEqual(self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]["fix_by"], 33)
        retry = self.request("POST", "/advisories", advisory, "feed-token", "adv-1")
        self.assertEqual(retry, first)

    def test_stale_day_and_replay_ordering(self):
        request = {"package": "libz", "version": "1.0.0", "day": 4}
        first = self.request("POST", "/releases", request, "feed-token", "r")
        self.assertEqual(first[0], 201)
        self.assertEqual(self.request("POST", "/releases",
            {"package": "other", "version": "1.0.0", "day": 3},
            "feed-token", "r2")[1]["error"]["code"], "stale_time")
        self.assertEqual(self.request("POST", "/releases", request, "feed-token", "r"), first)

    def test_plan_requires_window_and_updates_summary_at_current_day(self):
        self.request("POST", "/releases", {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "r1")
        self.request("POST", "/releases", {"package": "libz", "version": "1.2.0", "day": 1},
                     "feed-token", "r2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 2, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "s1")
        self.request("POST", "/advisories", {"advisory_id": "A1", "package": "libz",
                     "ranges": [{"introduced": "1.0.0", "fixed": "1.2.0"}],
                     "severity": 75, "likelihood": 0, "day": 3}, "feed-token", "a1")
        status, result = self.request("POST", "/plans", {"day": 8, "slots": 2}, "ops-token", "p1")
        self.assertEqual(status, 201)
        self.assertEqual(result["plan"]["upgrades"], [])
        status, result = self.request("POST", "/plans", {"day": 14, "slots": 2}, "ops-token", "p2")
        self.assertEqual(status, 201)
        self.assertEqual(result["plan"]["upgrades"][0]["version"], "1.2.0")

    def test_team_cannot_read_other_team_or_ops_route(self):
        self.assertEqual(self.request("GET", "/summary", token="team-token")[0], 403)
        self.assertEqual(self.request("GET", "/deployments/missing", token="team-token")[0], 404)

    def test_export_import_round_trip_and_invalid_import_is_atomic(self):
        body = {"package": "libz", "version": "1.0.0", "day": 0}
        self.assertEqual(self.request("POST", "/releases", body, "feed-token", "persist-r")[0], 201)
        exported = self.request("GET", "/_test/export")[1]
        self.assertEqual(self.request("POST", "/_test/import", {"state": {"format": "bad"}})[0], 422)
        self.assertEqual(self.request("GET", "/_test/export")[1], exported)
        self.assertEqual(self.request("POST", "/_test/reset", {
            "teams": [], "deployments": [], "feed_token": "f", "scanner_token": "s", "ops_token": "o",
        })[0], 204)
        self.assertEqual(self.request("POST", "/_test/import", exported)[0], 204)
        self.assertEqual(self.request("GET", "/_test/export")[1], exported)
        self.assertEqual(self.request("POST", "/releases", body, "feed-token", "persist-r")[0], 201)

    def test_zero_slots_and_exposure_fix_by_survives_version_update(self):
        self.request("POST", "/releases", {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "r1")
        self.request("POST", "/releases", {"package": "libz", "version": "1.1.0", "day": 1},
                     "feed-token", "r2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 2, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "s1")
        self.request("POST", "/advisories", {"advisory_id": "A1", "package": "libz",
                     "ranges": [{"introduced": "1.0.0", "fixed": None}],
                     "severity": 75, "likelihood": 0, "day": 3}, "feed-token", "a1")
        before = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]["fix_by"]
        status, plan = self.request("POST", "/plans", {"day": 7, "slots": 0}, "ops-token", "p0")
        self.assertEqual(status, 201)
        self.assertEqual(plan["plan"]["upgrades"], [])
        self.request("POST", "/deployments/d1/scans",
                     {"day": 7, "packages": [{"package": "libz", "version": "1.1.0"}]},
                     "scanner-token", "s2")
        current = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]
        self.assertEqual(current["version"], "1.1.0")
        self.assertEqual(current["fix_by"], before)

    def test_closed_then_reopened_exposure_is_a_new_episode(self):
        self.request("POST", "/releases", {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "r1")
        self.request("POST", "/releases", {"package": "libz", "version": "1.2.0", "day": 1},
                     "feed-token", "r2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 2, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "s1")
        self.request("POST", "/advisories", {"advisory_id": "A1", "package": "libz",
                     "ranges": [{"introduced": "1.0.0", "fixed": "1.2.0"}],
                     "severity": 75, "likelihood": 0, "day": 3}, "feed-token", "a1")
        first = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]
        self.request("POST", "/deployments/d1/scans",
                     {"day": 4, "packages": [{"package": "libz", "version": "1.2.0"}]},
                     "scanner-token", "s2")
        self.assertEqual(self.request("GET", "/exposures", token="team-token")[1]["exposures"], [])
        self.request("POST", "/deployments/d1/scans",
                     {"day": 5, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "s3")
        current = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]
        history = self.request("GET", "/_test/export")[1]["state"]["data"]["exposures"]
        self.assertEqual(len(history), 2)
        self.assertEqual(first["opened_day"], 3)
        self.assertEqual(current["opened_day"], 5)
        self.assertEqual(current["fix_by"], 35)

    def test_team_token_rotation_accepts_the_documented_body(self):
        status, response = self.request("POST", "/tokens",
            {"team_id": "t1", "token": "team-token-2", "day": 0},
            "ops-token", "rotate-1")
        self.assertEqual(status, 200)
        self.assertEqual(response, {"token": {"team_id": "t1", "day": 0}})
        self.assertEqual(self.request("GET", "/deployments/d1", token="team-token")[0], 401)
        self.assertEqual(self.request("GET", "/deployments/d1", token="team-token-2")[0], 200)

    def test_committed_idempotent_response_survives_database_reopen(self):
        body = {"package": "libz", "version": "1.0.0", "day": 0}
        first = self.request("POST", "/releases", body, "feed-token", "restart-r")
        self.assertEqual(first[0], 201)
        server.db.close()
        server.initialize()
        self.assertEqual(self.request("POST", "/releases", body, "feed-token", "restart-r"), first)
        self.assertEqual(len(self.request("GET", "/_test/export")[1]["state"]["data"]["releases"]), 1)

    def test_ecosystem_version_comparators_and_validation(self):
        self.assertEqual(server.compare_versions("1.4.0+build.1", "1.4.0+other", "wren"), 0)
        self.assertLess(server.compare_versions("1.4.0-rc.2", "1.4.0", "wren"), 0)
        self.assertLess(server.compare_versions("1.4.0-rc.2", "1.4.0-rc.10", "wren"), 0)
        self.assertGreater(server.compare_versions("1.4.0-2", "1.4.0-rc", "wren"), 0)
        self.assertEqual(server.compare_versions("1!1.2", "1!1.2.0", "heron"), 0)
        self.assertLess(server.compare_versions("2.0.dev1", "2.0a1", "heron"), 0)
        self.assertLess(server.compare_versions("2.0rc1", "2.0", "heron"), 0)
        self.assertLess(server.compare_versions("1.2~rc1", "1.2", "crane"), 0)
        self.assertGreater(server.compare_versions("1.10", "1.2", "crane"), 0)
        self.assertLess(server.compare_versions("1.2-2", "1.2-10", "crane"), 0)
        self.assertEqual(server.compare_versions("1.2-03", "1.2-3", "crane"), 0)
        for kind, text in (("plain", "1.0"), ("wren", "1.0.0-01"),
                           ("heron", "01.0"), ("crane", "1.0-" + "1" * 10)):
            with self.assertRaises(server.APIError):
                server.version(text, kind)

    def test_ecosystems_are_distinct_and_equivalent_versions_are_duplicates(self):
        release = {"ecosystem": "heron", "package": "libz", "version": "2.0", "day": 0}
        first = self.request("POST", "/releases", release, "feed-token", "heron-r1")
        self.assertEqual(first, (201, {"release": {**release, "requires": []}}))
        duplicate = {"ecosystem": "heron", "package": "libz", "version": "2.0.0", "day": 0}
        self.assertEqual(self.request("POST", "/releases", duplicate, "feed-token", "heron-r2")[1]
                         ["error"]["code"], "already_released")
        plain = {"package": "libz", "version": "1.0.0", "day": 0}
        self.assertEqual(self.request("POST", "/releases", plain, "feed-token", "plain-r")[0], 201)
        self.assertEqual(self.request("POST", "/releases",
                         {"ecosystem": "other", **plain}, "feed-token", "bad-eco")[1]
                         ["error"]["code"], "validation_failed")
        scan = {"day": 1, "packages": [
            {"ecosystem": "heron", "package": "libz", "version": "2.0.0"},
            {"package": "libz", "version": "1.0.0"}]}
        status, response = self.request("POST", "/deployments/d1/scans", scan, "scanner-token", "multi-scan")
        self.assertEqual(status, 200)
        self.assertEqual([x["ecosystem"] for x in response["deployment"]["packages"]], ["heron", "plain"])

    def test_release_requirements_and_exposure_via(self):
        def release(package, version, requires=None):
            body = {"ecosystem": "wren", "package": package, "version": version, "day": 0}
            if requires is not None:
                body["requires"] = requires
            return self.request("POST", "/releases", body, "feed-token", package + version)

        self.assertEqual(release("libz", "1.0.0"),
                         (201, {"release": {"ecosystem": "wren", "package": "libz",
                                            "version": "1.0.0", "day": 0, "requires": []}}))
        requirement = {"package": "libz",
                       "range": {"introduced": "1.0.0", "fixed": None}}
        self.assertEqual(release("api", "1.0.0", [requirement])[0], 201)
        self.assertEqual(release("worker", "1.0.0", [requirement])[0], 201)
        self.assertEqual(release("future-app", "1.0.0", [
            {"package": "not-released-yet",
             "range": {"introduced": None, "fixed": "2.0.0"}}])[0], 201)
        self.assertEqual(release("selfpkg", "1.0.0", [
            {"package": "selfpkg", "range": {"introduced": None, "fixed": None}}])[0], 422)
        self.assertEqual(release("duplicate", "1.0.0", [requirement, requirement])[0], 422)
        self.assertEqual(release("bad-range", "1.0.0", [
            {"package": "libz",
             "range": {"introduced": "2.0.0", "fixed": "1.0.0"}}])[0], 422)
        too_many = [{"package": f"dep{i}",
                     "range": {"introduced": None, "fixed": None}} for i in range(11)]
        self.assertEqual(release("too-many", "1.0.0", too_many)[0], 422)
        self.request("POST", "/deployments/d1/scans", {"day": 1, "packages": [
            {"ecosystem": "wren", "package": "api", "version": "1.0.0"},
            {"ecosystem": "wren", "package": "libz", "version": "1.0.0"},
            {"ecosystem": "wren", "package": "worker", "version": "1.0.0"}]},
            "scanner-token", "via-scan")
        self.request("POST", "/advisories", {"advisory_id": "W1", "ecosystem": "wren",
            "package": "libz", "ranges": [{"introduced": "1.0.0", "fixed": None}],
            "severity": 75, "likelihood": 0, "day": 2}, "feed-token", "via-advisory")
        exposure = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]
        self.assertEqual(exposure["via"], ["api", "worker"])
        self.request("POST", "/deployments/d1/scans", {"day": 3, "packages": [
            {"ecosystem": "wren", "package": "libz", "version": "1.0.0"},
            {"ecosystem": "wren", "package": "worker", "version": "1.0.0"}]},
            "scanner-token", "via-scan-without-api")
        self.assertEqual(self.request("GET", "/exposures", token="team-token")[1]
                         ["exposures"][0]["via"], ["worker"])
        self.assertEqual(self.request("GET", "/exposures?as_of=2", token="team-token")[1]
                         ["exposures"][0]["via"], ["api", "worker"])

    def test_as_of_exposures_summary_and_deployment(self):
        self.request("POST", "/releases", {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "past-r1")
        self.request("POST", "/releases", {"package": "libz", "version": "1.1.0", "day": 1},
                     "feed-token", "past-r2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 2, "packages": [{"package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "past-s1")
        self.request("POST", "/advisories", {"advisory_id": "PAST", "package": "libz",
                     "ranges": [{"introduced": "1.0.0", "fixed": "1.1.0"}],
                     "severity": 75, "likelihood": 0, "day": 3}, "feed-token", "past-a1")
        self.request("POST", "/advisories/PAST/exploited", {"day": 4},
                     "feed-token", "past-exploit")
        self.request("POST", "/deployments/d1/changes",
                     {"day": 5, "criticality": 5, "windows": [5]},
                     "ops-token", "past-change")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 36, "packages": [{"package": "libz", "version": "1.1.0"}]},
                     "scanner-token", "past-s2")

        exposure = self.request("GET", "/exposures?as_of=3", token="team-token")[1]["exposures"][0]
        self.assertEqual(exposure["version"], "1.0.0")
        self.assertEqual(exposure["via"], ["libz"])
        self.assertFalse(exposure["exploited"])
        self.assertEqual(self.request("GET", "/exposures?as_of=4",
                                      token="team-token")[1]["exposures"][0]["exploited"], True)
        overdue = self.request("GET", "/exposures?as_of=34",
                               token="team-token")[1]["exposures"][0]
        self.assertTrue(overdue["overdue"])
        self.assertEqual(self.request("GET", "/exposures?as_of=36",
                                      token="team-token")[1]["exposures"], [])
        self.assertEqual(self.request("GET", "/summary?as_of=2", token="ops-token")[1]
                         ["open_exposures"], 0)
        summary = self.request("GET", "/summary?as_of=4", token="ops-token")[1]
        self.assertEqual((summary["day"], summary["open_exposures"], summary["exploited_open"]),
                         (4, 1, 1))
        self.assertEqual(summary["risk"], 2250)
        overdue_summary = self.request("GET", "/summary?as_of=34", token="ops-token")[1]
        self.assertEqual((overdue_summary["day"], overdue_summary["overdue"],
                          overdue_summary["risk"]), (34, 1, 18750))
        past_deployment = self.request("GET", "/deployments/d1?as_of=3",
                                       token="team-token")[1]["deployment"]
        self.assertEqual((past_deployment["criticality"], past_deployment["windows"],
                          past_deployment["last_scan_day"], past_deployment["packages"][0]["version"]),
                         (3, [0, 3], 2, "1.0.0"))
        changed_deployment = self.request("GET", "/deployments/d1?as_of=6",
                                          token="team-token")[1]["deployment"]
        self.assertEqual((changed_deployment["criticality"], changed_deployment["windows"],
                          changed_deployment["last_scan_day"], changed_deployment["packages"][0]["version"]),
                         (5, [5], 2, "1.0.0"))
        current_deployment = self.request("GET", "/deployments/d1?as_of=36",
                                          token="team-token")[1]["deployment"]
        self.assertEqual((current_deployment["criticality"], current_deployment["windows"],
                          current_deployment["last_scan_day"], current_deployment["packages"][0]["version"]),
                         (5, [5], 36, "1.1.0"))
        self.assertEqual(self.request("GET", "/summary?as_of=37", token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/summary?as_of=bad", token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/exposures?limit=bad&as_of=bad",
                                      token="team-token")[1]["error"]["message"], "Invalid limit")
        self.assertEqual(self.request("GET", "/exposures?after=bad&as_of=bad",
                                      token="team-token")[1]["error"]["message"], "Invalid cursor")

    def test_stage_two_import_preserves_replay_and_sets_as_of_floor(self):
        request = {"package": "libz", "version": "1.0.0", "day": 4}
        first = self.request("POST", "/releases", request, "feed-token", "stage2-replay")
        exported = self.request("GET", "/_test/export")[1]["state"]
        legacy = json.loads(json.dumps(exported["data"]))
        for key in ("history", "as_of_floor", "scan_history", "acceptances",
                    "accepted_events", "next_sequence", "baseline"):
            legacy.pop(key)
        for release in legacy["releases"]:
            release.pop("requires")
        for advisory in legacy["advisories"].values():
            advisory.pop("amended_day", None)
            advisory.pop("withdrawn_day", None)
        for exposure in legacy["exposures"].values():
            exposure.pop("via")
        for item in legacy["idempotency"].values():
            release = item["body"].get("release")
            if release:
                release.pop("requires", None)
        replayed_response = {"release": dict(first[1]["release"])}
        replayed_response["release"].pop("requires")
        import hashlib
        checksum = hashlib.sha256(json.dumps(
            legacy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        document = {"format": "exposure-stage-2", "data": legacy, "sha256": checksum}
        self.assertEqual(self.request("POST", "/_test/import", {"state": document})[0], 204)
        self.assertEqual(self.request("POST", "/releases", request,
                                      "feed-token", "stage2-replay"),
                         (first[0], replayed_response))
        imported = self.request("GET", "/_test/export")[1]["state"]["data"]
        self.assertEqual(imported["releases"][0]["requires"], [])
        self.assertEqual(self.request("GET", "/summary?as_of=3", token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/summary?as_of=4", token="ops-token")[0], 200)

    def test_plans_add_minimal_dependency_upgrades_together(self):
        def setup_case():
            def release(package, version, requires=None):
                body = {"package": package, "version": version, "day": 0}
                if requires is not None:
                    body["requires"] = requires
                self.assertEqual(self.request(
                    "POST", "/releases", body, "feed-token",
                    "dep-" + package + "-" + version)[0], 201)

            def requirement(fixed, introduced=None):
                return {"package": "libz",
                        "range": {"introduced": introduced, "fixed": fixed}}

            release("libz", "1.0.0")
            release("libz", "1.1.0")
            release("libz", "2.0.0")
            release("api", "1.0.0", [requirement("1.1.0")])
            release("api", "2.0.0", [requirement(None, "1.1.0")])
            release("worker", "1.0.0", [requirement("1.1.0")])
            release("worker", "2.0.0", [requirement("2.0.0", "1.1.0")])
            self.request("POST", "/deployments/d1/scans", {"day": 1, "packages": [
                {"package": "api", "version": "1.0.0"},
                {"package": "libz", "version": "1.0.0"},
                {"package": "worker", "version": "1.0.0"}]},
                "scanner-token", "dep-scan")
            self.request("POST", "/advisories", {"advisory_id": "DEP",
                "package": "libz", "ranges": [
                    {"introduced": "1.0.0", "fixed": "1.1.0"}],
                "severity": 75, "likelihood": 0, "day": 2}, "feed-token", "dep-advisory")

        setup_case()
        plan = self.request("POST", "/plans", {"day": 7, "slots": 3},
                            "ops-token", "dep-plan-3")[1]["plan"]
        self.assertEqual(plan["upgrades"], [
            {"deployment_id": "d1", "ecosystem": "plain", "package": "api", "version": "2.0.0"},
            {"deployment_id": "d1", "ecosystem": "plain", "package": "libz", "version": "1.1.0"},
            {"deployment_id": "d1", "ecosystem": "plain", "package": "worker", "version": "2.0.0"},
        ])

        self.request("POST", "/_test/reset", {
            "teams": [{"team_id": "t1", "token": "team-token"}],
            "deployments": [{"deployment_id": "d1", "team_id": "t1",
                             "criticality": 3, "windows": [0, 3]}],
            "feed_token": "feed-token", "scanner_token": "scanner-token",
            "ops_token": "ops-token",
        })
        setup_case()
        limited = self.request("POST", "/plans", {"day": 7, "slots": 2},
                               "ops-token", "dep-plan-2")[1]["plan"]
        self.assertEqual(limited["upgrades"], [])

    def test_exposure_ecosystem_filter_and_dashboard_contract(self):
        self.request("POST", "/releases", {"package": "libz", "version": "1.0.0", "day": 0},
                     "feed-token", "plain-release")
        self.request("POST", "/releases", {"ecosystem": "wren", "package": "libz",
                     "version": "1.0.0", "day": 0}, "feed-token", "wren-release")
        self.request("POST", "/deployments/d1/scans", {"day": 1, "packages": [
            {"package": "libz", "version": "1.0.0"},
            {"ecosystem": "wren", "package": "libz", "version": "1.0.0"}]},
            "scanner-token", "ecosystem-scan")
        for advisory_id, kind, key in (("A1", "plain", "a-plain"), ("A2", "wren", "a-wren")):
            advisory = {"advisory_id": advisory_id, "ecosystem": kind, "package": "libz",
                        "ranges": [{"introduced": "1.0.0", "fixed": None}],
                        "severity": 75, "likelihood": 0, "day": 2}
            self.assertEqual(self.request("POST", "/advisories", advisory, "feed-token", key)[0], 201)
        all_items = self.request("GET", "/exposures", token="ops-token")[1]["exposures"]
        self.assertEqual([item["ecosystem"] for item in all_items], ["plain", "wren"])
        self.assertEqual(len(self.request("GET", "/exposures?ecosystem=wren",
                                          token="ops-token")[1]["exposures"]), 1)
        self.assertEqual(self.request("GET", "/exposures?ecosystem=bad",
                                      token="ops-token")[0], 422)
        status, page = self.request_text("/dashboard")
        self.assertEqual(status, 200)
        self.assertIn('data-testid="dashboard-token"', page)
        self.assertIn('data-testid="dashboard-open"', page)
        self.assertIn('data-testid="dashboard-refresh"', page)
        self.assertIn('data-testid="dashboard-error"', page)
        self.assertIn('data-testid="exposures-ecosystem"', page)
        self.assertTrue(re.search(r'<option value="">', page))
        for kind in ("plain", "wren", "heron", "crane"):
            self.assertIn(f'<option value="{kind}">', page)
        self.assertIn("dashboard-data\" hidden", page)
        self.assertIn(
            "exposure.exploited ? 'exploited' : exposure.overdue ? 'overdue' : 'open'",
            page)
        self.assertNotRegex(page, r"text-transform\s*:\s*capitalize")

    def test_explicit_invalid_ecosystems_are_rejected(self):
        release = {"ecosystem": None, "package": "nullpkg", "version": "1.0.0", "day": 0}
        self.assertEqual(self.request("POST", "/releases", release,
                                      "feed-token", "null-ecosystem-release")[0], 422)
        advisory = {"advisory_id": "A1", "ecosystem": None, "package": "nullpkg",
                    "ranges": [{"introduced": "1.0.0", "fixed": None}],
                    "severity": 75, "likelihood": 0, "day": 0}
        self.assertEqual(self.request("POST", "/advisories", advisory,
                                      "feed-token", "null-ecosystem-advisory")[0], 422)
        scan = {"day": 0, "packages": [
            {"ecosystem": None, "package": "nullpkg", "version": "1.0.0"}]}
        self.assertEqual(self.request("POST", "/deployments/d1/scans", scan,
                                      "scanner-token", "null-ecosystem-scan")[0], 422)
        self.assertEqual(self.request("GET", "/exposures?ecosystem=",
                                      token="ops-token")[0], 422)

    def test_yanks_and_shared_ecosystem_slots(self):
        reset = {"teams": [{"team_id": "t1", "token": "team-token"}],
                 "deployments": [
                     {"deployment_id": "d1", "team_id": "t1", "criticality": 3, "windows": [0]},
                     {"deployment_id": "d2", "team_id": "t1", "criticality": 3, "windows": [0]}],
                 "feed_token": "feed-token", "scanner_token": "scanner-token", "ops_token": "ops-token"}
        self.assertEqual(self.request("POST", "/_test/reset", reset)[0], 204)
        for ver, key in (("1.0", "r1"), ("2.0", "r2"), ("3.0", "r3")):
            self.assertEqual(self.request("POST", "/releases",
                {"ecosystem": "heron", "package": "libz", "version": ver, "day": 0},
                "feed-token", key)[0], 201)
        for dep, key in (("d1", "s1"), ("d2", "s2")):
            self.assertEqual(self.request("POST", f"/deployments/{dep}/scans",
                {"day": 1, "packages": [{"ecosystem": "heron", "package": "libz", "version": "1.0"}]},
                "scanner-token", key)[0], 200)
        advisory = {"advisory_id": "A1", "ecosystem": "heron", "package": "libz",
                    "ranges": [{"introduced": "1.0", "fixed": "3.0"}],
                    "severity": 90, "likelihood": 0, "day": 2}
        self.assertEqual(self.request("POST", "/advisories", advisory, "feed-token", "a1")[0], 201)
        yank = self.request("POST", "/yanks",
            {"ecosystem": "heron", "package": "libz", "version": "2.0.0", "day": 3},
            "feed-token", "y1")
        self.assertEqual(yank, (200, {"yank": {"ecosystem": "heron", "package": "libz",
                                               "version": "2.0", "day": 3}}))
        self.assertEqual(self.request("POST", "/yanks",
            {"ecosystem": "heron", "package": "libz", "version": "2.0", "day": 3},
            "feed-token", "y2")[1]["error"]["code"], "already_yanked")
        plan = self.request("POST", "/plans", {"day": 7, "slots": 1}, "ops-token", "shared-plan")
        self.assertEqual(plan[0], 201)
        self.assertEqual(plan[1]["plan"]["upgrades"], [
            {"deployment_id": "d1", "ecosystem": "heron", "package": "libz", "version": "3.0"},
            {"deployment_id": "d2", "ecosystem": "heron", "package": "libz", "version": "3.0"}])

    def test_freezes_exclude_deployments_from_plans_and_obey_ownership(self):
        self.request("POST", "/releases", {"ecosystem": "wren", "package": "libz",
                     "version": "1.0.0", "day": 0}, "feed-token", "fr1")
        self.request("POST", "/releases", {"ecosystem": "wren", "package": "libz",
                     "version": "2.0.0", "day": 0}, "feed-token", "fr2")
        self.request("POST", "/deployments/d1/scans",
                     {"day": 1, "packages": [{"ecosystem": "wren", "package": "libz", "version": "1.0.0"}]},
                     "scanner-token", "fs1")
        self.request("POST", "/advisories", {"advisory_id": "A1", "ecosystem": "wren",
                     "package": "libz", "ranges": [{"introduced": "1.0.0", "fixed": "2.0.0"}],
                     "severity": 75, "likelihood": 0, "day": 2}, "feed-token", "fa1")
        self.assertEqual(self.request("POST", "/freezes",
            {"deployment_id": "missing", "from": 7, "until": 7, "day": 3},
            "ops-token", "freeze-missing")[1]["error"]["code"], "not_found")
        freeze = {"deployment_id": "d1", "from": 7, "until": 7, "day": 3}
        self.assertEqual(self.request("POST", "/freezes", freeze, "team-token", "freeze-1"),
                         (201, {"freeze": freeze}))
        self.assertEqual(self.request("POST", "/freezes", freeze, "feed-token", "freeze-2")[0], 403)
        self.assertEqual(self.request("POST", "/plans", {"day": 7, "slots": 1},
                                      "ops-token", "freeze-plan")[1]["plan"]["upgrades"], [])
        self.assertEqual(self.request("POST", "/freezes",
            {"deployment_id": "d1", "from": 2, "until": 1, "day": 1},
            "ops-token", "invalid-freeze")[0], 422)

    def test_amendments_withdrawal_and_severity_based_fix_by(self):
        created = self.create_stage_four_exposure()
        self.assertEqual(created[0], 201)
        advisory = created[1]["advisory"]
        self.assertIsNone(advisory["amended_day"])
        self.assertIsNone(advisory["withdrawn_day"])

        amended = self.request("POST", "/advisories/A1/amendments",
            {"day": 4, "severity": 95}, "feed-token", "amend-severity")
        self.assertEqual(amended[0], 200)
        past = self.request("GET", "/exposures?as_of=3", token="team-token")[1]["exposures"][0]
        current = self.request("GET", "/exposures", token="team-token")[1]["exposures"][0]
        self.assertEqual((past["fix_by"], current["fix_by"]), (32, 9))
        self.assertIsNone(current["accepted_until"])

        self.assertEqual(self.request("POST", "/advisories/A1/amendments",
            {"day": 5, "ranges": [{"introduced": "2.0.0", "fixed": None}]},
            "feed-token", "amend-range")[0], 200)
        self.assertEqual(self.request("GET", "/exposures", token="team-token")[1]["exposures"], [])
        self.assertEqual(len(self.request("GET", "/exposures?as_of=4",
                                          token="team-token")[1]["exposures"]), 1)

        self.assertEqual(self.request("POST", "/advisories/A1/withdrawal",
            {"day": 6}, "feed-token", "withdraw")[0], 200)
        current_advisory = self.request("GET", "/advisories/A1", token="ops-token")[1]["advisory"]
        self.assertEqual((current_advisory["amended_day"], current_advisory["withdrawn_day"]),
                         (5, 6))
        self.assertEqual(self.request("POST", "/advisories/A1/amendments",
            {"day": 7, "severity": 50}, "feed-token", "after-withdraw-amend")[1]
            ["error"]["code"], "withdrawn")
        self.assertEqual(self.request("POST", "/advisories/A1/withdrawal",
            {"day": 7}, "feed-token", "after-withdraw")[1]["error"]["code"], "withdrawn")
        self.assertEqual(self.request("POST", "/advisories/A1/exploited",
            {"day": 7, "since": 4}, "feed-token", "after-withdraw-exploit")[1]
            ["error"]["code"], "withdrawn")

    def test_late_exploit_and_known_cutoff(self):
        self.create_stage_four_exposure()
        self.assertEqual(self.request("POST", "/advisories/A1/exploited",
            {"day": 4, "since": 1}, "feed-token", "before-published")[1]
            ["error"]["code"], "before_publication")
        self.assertEqual(self.request("POST", "/advisories/A1/exploited",
            {"day": 4, "since": 5}, "feed-token", "after-flag-day")[0], 422)
        self.assertEqual(self.request("POST", "/advisories/A1/exploited",
            {"day": 4, "since": 3}, "feed-token", "late-exploit")[0], 200)

        current_knowledge = self.request("GET", "/exposures?as_of=3",
                                         token="team-token")[1]["exposures"][0]
        past_knowledge = self.request("GET", "/exposures?as_of=3&known=3",
                                      token="team-token")[1]["exposures"][0]
        self.assertTrue(current_knowledge["exploited"])
        self.assertFalse(past_knowledge["exploited"])
        self.assertEqual(self.request("GET", "/summary?known=3", token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/summary?as_of=bad&known=bad",
                                      token="ops-token")[1]["error"]["message"],
                         "Invalid as_of day")

    def test_late_scans_rebuild_history_and_known_state(self):
        self.create_stage_four_exposure()
        self.assertEqual(self.request("POST", "/deployments/d1/scans",
            {"day": 10, "packages": [{"package": "libz", "version": "1.0.0"}]},
            "scanner-token", "late-scan-later")[0], 200)
        before_late_scan = self.request("GET", "/exposures?as_of=6",
                                        token="team-token")[1]["exposures"]
        self.assertEqual(len(before_late_scan), 1)

        self.assertEqual(self.request("POST", "/deployments/d1/scans",
            {"day": 5, "packages": [{"package": "libz", "version": "2.0.0"}]},
            "scanner-token", "late-scan-earlier")[0], 200)
        self.assertEqual(self.request("GET", "/exposures?as_of=6",
                                      token="team-token")[1]["exposures"], [])
        as_known = self.request("GET", "/exposures?as_of=6&known=9",
                                token="team-token")[1]["exposures"]
        self.assertEqual(len(as_known), 1)
        deployment_at_six = self.request("GET", "/deployments/d1?as_of=6",
                                          token="team-token")[1]["deployment"]
        deployment_at_ten = self.request("GET", "/deployments/d1?as_of=10",
                                         token="team-token")[1]["deployment"]
        self.assertEqual((deployment_at_six["last_scan_day"],
                          deployment_at_six["packages"][0]["version"]), (5, "2.0.0"))
        self.assertEqual((deployment_at_ten["last_scan_day"],
                          deployment_at_ten["packages"][0]["version"]), (10, "1.0.0"))
        reopened = self.request("GET", "/exposures?as_of=10",
                                token="team-token")[1]["exposures"][0]
        self.assertEqual(reopened["opened_day"], 10)

        self.assertEqual(self.request("POST", "/tokens",
            {"role": "feed", "token": "feed-token-new", "day": 20},
            "ops-token", "advance-to-20")[0], 200)
        self.assertEqual(self.request("POST", "/deployments/d1/scans",
            {"day": 6, "packages": [{"package": "libz", "version": "1.0.0"}]},
            "scanner-token", "late-boundary-14")[0], 200)
        too_late = self.request("POST", "/deployments/d1/scans",
            {"day": 5, "packages": [{"package": "libz", "version": "1.0.0"}]},
            "scanner-token", "late-boundary-15")
        self.assertEqual(too_late[1]["error"]["code"], "stale_time")

    def test_first_late_scan_opens_exposure_on_scan_day(self):
        self.request("POST", "/releases",
            {"package": "libz", "version": "1.0.0", "day": 0},
            "feed-token", "first-late-release")
        self.request("POST", "/advisories", {
            "advisory_id": "A1", "package": "libz",
            "ranges": [{"introduced": "1.0.0", "fixed": "2.0.0"}],
            "severity": 50, "likelihood": 0, "day": 0,
        }, "feed-token", "first-late-advisory")
        self.assertEqual(self.request("POST", "/tokens", {
            "role": "feed", "token": "feed-token-new", "day": 20,
        }, "ops-token", "first-late-advance")[0], 200)

        self.assertEqual(self.request("POST", "/deployments/d1/scans", {
            "day": 6, "packages": [{"package": "libz", "version": "1.0.0"}],
        }, "scanner-token", "first-late-scan")[0], 200)
        exposures = self.request("GET", "/exposures", token="team-token")[1]["exposures"]
        historical = self.request("GET", "/exposures?as_of=6",
                                  token="team-token")[1]["exposures"]
        self.assertEqual([(item["opened_day"], item["fix_by"]) for item in exposures],
                         [(6, 96)])
        self.assertEqual([(item["opened_day"], item["fix_by"]) for item in historical],
                         [(6, 96)])

    def test_same_day_scans_follow_acceptance_order(self):
        self.create_stage_four_exposure()
        self.assertEqual(self.request("POST", "/deployments/d1/scans",
            {"day": 4, "packages": [{"package": "libz", "version": "2.0.0"}]},
            "scanner-token", "same-day-first")[0], 200)
        self.assertEqual(self.request("POST", "/deployments/d1/scans",
            {"day": 4, "packages": [{"package": "libz", "version": "1.0.0"}]},
            "scanner-token", "same-day-second")[0], 200)
        exposures = self.request("GET", "/exposures", token="team-token")[1]["exposures"]
        self.assertEqual(len(exposures), 1)
        self.assertEqual((exposures[0]["version"], exposures[0]["opened_day"]),
                         ("1.0.0", 4))

    def test_large_quarter_scan_write_stays_responsive(self):
        teams = [{"team_id": "t1", "token": "team-token"}]
        deployments = [
            {"deployment_id": "d%03d" % index, "team_id": "t1",
             "criticality": 3, "windows": [0, 3]}
            for index in range(24)
        ]
        self.request("POST", "/_test/reset", {
            "teams": teams, "deployments": deployments,
            "feed_token": "feed-token", "scanner_token": "scanner-token",
            "ops_token": "ops-token",
        })
        for index in range(14):
            package = "lib%03d" % index
            self.request("POST", "/releases",
                {"package": package, "version": "1.0.0", "day": 0},
                "feed-token", "perf-release-%02d" % index)
        for index in range(50):
            package = "lib%03d" % (index % 14)
            self.request("POST", "/advisories", {
                "advisory_id": "A%03d" % index, "package": package,
                "ranges": [{"introduced": "1.0.0", "fixed": "2.0.0"}],
                "severity": 75, "likelihood": 0, "day": 1,
            }, "feed-token", "perf-advisory-%02d" % index)
        for index in range(23):
            dep_id = "d%03d" % index
            packages = [
                {"package": "lib%03d" % package_index, "version": "1.0.0"}
                for package_index in range(14)
            ]
            self.request("POST", "/deployments/%s/scans" % dep_id,
                {"day": 7, "packages": packages},
                "scanner-token", "perf-scan-%02d" % index)
        dep_id = "d023"
        packages = [
            {"package": "lib%03d" % package_index, "version": "1.0.0"}
            for package_index in range(14)
        ]
        started = time.monotonic()
        status, _ = self.request("POST", "/deployments/%s/scans" % dep_id,
            {"day": 7, "packages": packages},
            "scanner-token", "perf-scan-last")
        elapsed = time.monotonic() - started
        self.assertEqual(status, 200)
        self.assertLess(elapsed, 1.0)

    def test_acceptances_suppress_overdue_risk_and_plans(self):
        self.create_stage_four_exposure()
        missing = self.request("POST", "/acceptances", {
            "deployment_id": "d1", "advisory_id": "missing", "until": 4, "day": 3,
        }, "team-token", "accept-missing")
        self.assertEqual((missing[0], missing[1]["error"]["code"]), (409, "not_exposed"))
        invalid = self.request("POST", "/acceptances", {
            "deployment_id": "d1", "advisory_id": "A1", "until": 2, "day": 3,
        }, "team-token", "accept-invalid")
        self.assertEqual(invalid[0], 422)

        first = self.request("POST", "/acceptances", {
            "deployment_id": "d1", "advisory_id": "A1", "until": 10, "day": 3,
        }, "team-token", "accept-first")
        second = self.request("POST", "/acceptances", {
            "deployment_id": "d1", "advisory_id": "A1", "until": 12, "day": 5,
        }, "ops-token", "accept-second")
        self.assertEqual(first, (201, {"acceptance": {
            "deployment_id": "d1", "advisory_id": "A1", "from": 3, "until": 10}}))
        self.assertEqual(second[0], 201)
        plan = self.request("POST", "/plans", {"day": 7, "slots": 1},
                            "ops-token", "accepted-plan")[1]["plan"]
        self.assertEqual(plan["upgrades"], [])
        summary = self.request("GET", "/summary?as_of=7", token="ops-token")[1]
        exposure = self.request("GET", "/exposures?as_of=7",
                                token="team-token")[1]["exposures"][0]
        self.assertEqual((exposure["accepted_until"], exposure["overdue"]), (12, False))
        self.assertEqual((summary["open_exposures"], summary["overdue"], summary["risk"]),
                         (1, 0, 0))

        self.assertEqual(self.request("POST", "/tokens",
            {"role": "feed", "token": "feed-token-new", "day": 13},
            "ops-token", "advance-to-13")[0], 200)
        at_expiry = self.request("GET", "/exposures?as_of=12",
                                 token="team-token")[1]["exposures"][0]
        after_expiry = self.request("GET", "/exposures?as_of=13",
                                    token="team-token")[1]["exposures"][0]
        self.assertEqual(at_expiry["accepted_until"], 12)
        self.assertIsNone(after_expiry["accepted_until"])
        self.assertEqual(self.request("GET", "/summary?as_of=13",
                                      token="ops-token")[1]["risk"], 225)

    def test_stage_three_import_sets_known_and_late_scan_floor(self):
        release_body = {"package": "otherlib", "version": "1.0.0", "day": 0}
        prior = self.request("POST", "/releases", release_body, "feed-token", "imported-replay")
        self.create_stage_four_exposure()
        stage_four_data = self.request("GET", "/_test/export")[1]["state"]["data"]
        stage_three_data = json.loads(json.dumps({
            key: stage_four_data[key] for key in server.STAGE3_STATE_KEYS
        }))
        stage_three_data["history"][str(stage_three_data["highest_day"])] = (
            server.snapshot_data(stage_three_data))
        for advisory in stage_three_data["advisories"].values():
            advisory.pop("amended_day", None)
            advisory.pop("withdrawn_day", None)
        import hashlib
        checksum = hashlib.sha256(json.dumps(
            stage_three_data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        document = {"format": "exposure-stage-3", "data": stage_three_data,
                    "sha256": checksum}
        self.assertEqual(self.request("POST", "/_test/import",
                                      {"state": document})[0], 204)
        self.assertEqual(self.request("POST", "/releases", release_body,
                                      "feed-token", "imported-replay"), prior)
        self.assertEqual(self.request("GET", "/summary?as_of=1",
                                      token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/summary?as_of=2&known=1",
                                      token="ops-token")[0], 422)
        self.assertEqual(self.request("GET", "/summary?as_of=2&known=2",
                                      token="ops-token")[0], 200)
        stale_scan = self.request("POST", "/deployments/d1/scans", {
            "day": 1, "packages": [{"package": "libz", "version": "1.0.0"}],
        }, "scanner-token", "imported-old-scan")
        self.assertEqual(stale_scan[1]["error"]["code"], "stale_time")

    def test_stage_one_export_import_preserves_completed_response(self):
        release_body = {"package": "libz", "version": "1.0.0", "day": 0}
        fingerprint = json.dumps(["/releases", release_body], sort_keys=True, separators=(",", ":"))
        prior_response = {"release": dict(release_body)}
        old = {
            "teams": {"t1": {"token": "team-token"}},
            "deployments": {"d1": {"team_id": "t1", "criticality": 3, "windows": [0, 3]}},
            "feed_token": "feed-token", "scanner_token": "scanner-token", "ops_token": "ops-token",
            "used_tokens": ["team-token", "feed-token", "scanner-token", "ops-token"],
            "releases": [dict(release_body)],
            "advisories": {"A1": {"advisory_id": "A1", "package": "libz",
                                  "ranges": [{"introduced": "1.0.0", "fixed": None}],
                                  "severity": 75, "likelihood": 0, "published_day": 0,
                                  "exploited_day": None}},
            "scans": {"d1": {"day": 0, "packages": [
                {"package": "libz", "version": "1.0.0"}]}},
            "changes": {},
            "exposures": {("d1" + chr(0) + "A1"): {
                "deployment_id": "d1", "advisory_id": "A1", "package": "libz",
                "version": "1.0.0", "opened_day": 0, "fix_by": 30, "closed_day": None}},
            "plans": {"0": {"day": 0, "slots": 0, "upgrades": []}},
            "highest_day": 0,
            "idempotency": {("feed" + chr(0) + "prior"): {
                "fingerprint": fingerprint, "status": 201, "body": prior_response}},
        }
        import hashlib
        checksum = hashlib.sha256(
            json.dumps(old, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        exported = {"state": {"format": "exposure-stage-1", "data": old, "sha256": checksum}}
        self.assertEqual(self.request("POST", "/_test/import", exported)[0], 204)
        replay = self.request("POST", "/releases", release_body, "feed-token", "prior")
        self.assertEqual(replay, (201, prior_response))
        result = self.request("GET", "/_test/export")[1]["state"]["data"]
        self.assertEqual(result["releases"][0]["ecosystem"], "plain")
        self.assertEqual(result["advisories"]["A1"]["ecosystem"], "plain")
        self.assertEqual(result["scans"]["d1"]["packages"][0]["ecosystem"], "plain")
        self.assertEqual(self.request("GET", "/exposures", token="team-token")[1]
                         ["exposures"][0]["ecosystem"], "plain")


if __name__ == "__main__":
    unittest.main()
