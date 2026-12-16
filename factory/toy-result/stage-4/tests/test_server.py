#!/usr/bin/env python3
"""Local checks for the stage-4 shared counter service."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

MAX_VALUE = 1_000_000

_httpd = None
_base = None


def setUpModule():
    global _httpd, _base
    _httpd = server.CounterHTTPServer(("127.0.0.1", 0), server.Handler)
    _base = "http://127.0.0.1:%d" % _httpd.server_address[1]
    thread = threading.Thread(target=_httpd.serve_forever, daemon=True)
    thread.start()


def tearDownModule():
    _httpd.shutdown()
    _httpd.server_close()


def request(method, path, body=None, content_type="application/json"):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else body.encode("utf-8")
    req = urllib.request.Request(_base + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read()


def get_json(path):
    status, headers, body = request("GET", path)
    return status, headers, json.loads(body.decode("utf-8"))


class CounterAPITest(unittest.TestCase):
    def setUp(self):
        status, _, _ = request("POST", "/_test/reset", '{"value":0}')
        self.assertEqual(status, 204)

    def test_health(self):
        status, headers, payload = get_json("/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"status": "ok"})
        self.assertIn("application/json", headers.get("Content-Type", ""))

    def test_counter_starts_at_zero(self):
        status, headers, payload = get_json("/counter")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"value": 0})
        self.assertIn("application/json", headers.get("Content-Type", ""))

    def test_increment_returns_new_value(self):
        status, _, payload = request("POST", "/counter/increment")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 1})

    def test_counter_read_does_not_change_value(self):
        request("POST", "/counter/increment")
        _, _, first = get_json("/counter")
        _, _, second = get_json("/counter")
        self.assertEqual(first, {"value": 1})
        self.assertEqual(second, {"value": 1})

    def test_increment_accepts_empty_body_and_object(self):
        status, _, payload = request("POST", "/counter/increment", b"")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 1})
        status, _, payload = request("POST", "/counter/increment", "{}")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 2})

    def test_increment_accepts_explicit_one_and_positive_amount(self):
        status, _, body = request("POST", "/_test/reset", '{"value":7}')
        self.assertEqual(status, 204)

        status, _, payload = request("POST", "/counter/increment", '{"by":5}')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 12})

        status, _, body = request("POST", "/_test/reset", '{"value":7}')
        self.assertEqual(status, 204)

        status, _, payload = request("POST", "/counter/increment", '{"by":1}')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 8})

    def test_invalid_increment_amount_does_not_change_value_and_next_request_works(self):
        invalid_bodies = (
            '{"by":0}',
            '{"by":-1}',
            '{"by":"5"}',
            '{"by":1.5}',
            '{"by":true}',
        )
        for body in invalid_bodies:
            with self.subTest(body=body):
                status, _, _ = request("POST", "/_test/reset", '{"value":7}')
                self.assertEqual(status, 204)

                status, _, _ = request("POST", "/counter/increment", body)
                self.assertEqual(status, 400)
                status, _, payload = get_json("/counter")
                self.assertEqual(status, 200)
                self.assertEqual(payload, {"value": 7})

                status, _, payload = request("POST", "/counter/increment")
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(payload), {"value": 8})

    def test_every_request_is_a_new_increment(self):
        values = []
        for _ in range(3):
            _, _, payload = request("POST", "/counter/increment")
            values.append(json.loads(payload)["value"])
        self.assertEqual(values, [1, 2, 3])

    def test_reset_returns_204_with_empty_body(self):
        status, _, body = request("POST", "/_test/reset", '{"value":7}')
        self.assertEqual(status, 204)
        self.assertEqual(body, b"")

    def test_reset_is_synchronous(self):
        request("POST", "/_test/reset", '{"value":7}')
        status, _, payload = get_json("/counter")
        self.assertEqual(status, 200)
        self.assertEqual(payload, {"value": 7})

    def test_shared_sequence_from_seven(self):
        request("POST", "/_test/reset", '{"value":7}')
        _, _, first = request("POST", "/counter/increment")
        _, _, second = request("POST", "/counter/increment")
        self.assertEqual(json.loads(first), {"value": 8})
        self.assertEqual(json.loads(second), {"value": 9})
        _, _, payload = get_json("/counter")
        self.assertEqual(payload, {"value": 9})

    def test_repeated_reset_leaves_no_earlier_state(self):
        request("POST", "/_test/reset", '{"value":999999}')
        request("POST", "/counter/increment")
        request("POST", "/_test/reset", '{"value":3}')
        _, _, payload = get_json("/counter")
        self.assertEqual(payload, {"value": 3})
        request("POST", "/_test/reset", '{"value":0}')
        _, _, payload = get_json("/counter")
        self.assertEqual(payload, {"value": 0})

    def test_reset_boundaries(self):
        for value in (0, MAX_VALUE):
            status, _, body = request(
                "POST", "/_test/reset", json.dumps({"value": value})
            )
            self.assertEqual(status, 204)
            self.assertEqual(body, b"")
            _, _, payload = get_json("/counter")
            self.assertEqual(payload, {"value": value})

    def test_reset_rejects_invalid_payloads(self):
        bad_payloads = [
            "{}",
            '{"value":-1}',
            '{"value":%d}' % (MAX_VALUE + 1),
            '{"value":1.5}',
            '{"value":"7"}',
            '{"value":true}',
            "[]",
            "not-json",
            "",
        ]
        for raw in bad_payloads:
            request("POST", "/_test/reset", '{"value":42}')
            status, _, _ = request("POST", "/_test/reset", raw)
            self.assertEqual(status, 400, raw)
            _, _, payload = get_json("/counter")
            self.assertEqual(payload, {"value": 42}, raw)

    def test_unknown_path_is_404(self):
        status, _, _ = request("GET", "/nope")
        self.assertEqual(status, 404)
        status, _, _ = request("POST", "/nope", "{}")
        self.assertEqual(status, 404)

    def test_wrong_method_is_405(self):
        status, headers, _ = request("GET", "/counter/increment")
        self.assertEqual(status, 405)
        self.assertEqual(headers.get("Allow"), "POST")
        status, headers, _ = request("POST", "/health", "{}")
        self.assertEqual(status, 405)
        self.assertEqual(headers.get("Allow"), "GET")

    def test_concurrent_increments_are_serialized(self):
        request("POST", "/_test/reset", '{"value":0}')
        threads = 8
        per_thread = 25
        results = []
        lock = threading.Lock()
        barrier = threading.Barrier(threads)

        def worker():
            barrier.wait()
            local = []
            for _ in range(per_thread):
                _, _, payload = request("POST", "/counter/increment")
                local.append(json.loads(payload)["value"])
            with lock:
                results.extend(local)

        workers = [threading.Thread(target=worker) for _ in range(threads)]
        for thread in workers:
            thread.start()
        for thread in workers:
            thread.join(timeout=30)

        expected = list(range(1, threads * per_thread + 1))
        self.assertEqual(sorted(results), expected)
        _, _, payload = get_json("/counter")
        self.assertEqual(payload, {"value": threads * per_thread})

    def test_simultaneous_client_bursts_preserve_every_increment(self):
        client_count = 20
        expected_statuses = [200] * client_count

        def increment_after_barrier(barrier):
            barrier.wait(timeout=10)
            status, _, body = request("POST", "/counter/increment")
            return status, json.loads(body.decode("utf-8"))["value"]

        with ThreadPoolExecutor(max_workers=client_count) as executor:
            for seed in (0, 7):
                for repetition in range(3):
                    with self.subTest(seed=seed, repetition=repetition):
                        status, _, body = request(
                            "POST", "/_test/reset", json.dumps({"value": seed})
                        )
                        self.assertEqual(status, 204)
                        self.assertEqual(body, b"")

                        barrier = threading.Barrier(client_count)
                        futures = [
                            executor.submit(increment_after_barrier, barrier)
                            for _ in range(client_count)
                        ]
                        responses = [future.result(timeout=15) for future in futures]

                        self.assertEqual(
                            [status for status, _ in responses], expected_statuses
                        )
                        self.assertEqual(
                            sorted(value for _, value in responses),
                            list(range(seed + 1, seed + client_count + 1)),
                        )
                        status, _, body = get_json("/counter")
                        self.assertEqual(status, 200)
                        self.assertEqual(body, {"value": seed + client_count})

    def test_simultaneous_chosen_amounts_are_atomic(self):
        amounts = list(range(1, 21))
        total = sum(amounts)

        def increment_after_barrier(barrier, amount):
            barrier.wait(timeout=10)
            status, _, body = request(
                "POST", "/counter/increment", json.dumps({"by": amount})
            )
            return status, json.loads(body.decode("utf-8"))["value"]

        with ThreadPoolExecutor(max_workers=len(amounts)) as executor:
            for seed in (0, 7):
                for repetition in range(3):
                    with self.subTest(seed=seed, repetition=repetition):
                        status, _, body = request(
                            "POST", "/_test/reset", json.dumps({"value": seed})
                        )
                        self.assertEqual(status, 204)
                        self.assertEqual(body, b"")

                        barrier = threading.Barrier(len(amounts))
                        futures = [
                            executor.submit(increment_after_barrier, barrier, amount)
                            for amount in amounts
                        ]
                        responses = [future.result(timeout=15) for future in futures]
                        statuses = [status for status, _ in responses]
                        values = [value for _, value in responses]

                        self.assertEqual(statuses, [200] * len(amounts))
                        self.assertEqual(len(set(values)), len(amounts))
                        self.assertTrue(all(seed < value <= seed + total for value in values))
                        status, _, payload = get_json("/counter")
                        self.assertEqual(status, 200)
                        self.assertEqual(payload, {"value": seed + total})


if __name__ == "__main__":
    unittest.main()
