import json
import os
import tempfile
import threading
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

    def setUp(self):
        status, _ = self.request("POST", "/_test/reset", {
            "teams": [{"team_id": "t1", "token": "team-token"}],
            "deployments": [{"deployment_id": "d1", "team_id": "t1",
                             "criticality": 3, "windows": [0, 3]}],
            "feed_token": "feed-token", "scanner_token": "scanner-token",
            "ops_token": "ops-token",
        })
        self.assertEqual(status, 204)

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


if __name__ == "__main__":
    unittest.main()
