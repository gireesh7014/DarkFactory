#!/usr/bin/env python3
"""Local checks for the unchanged page at /."""

import json
import os
import re
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

from http.server import ThreadingHTTPServer  # noqa: E402

_httpd = None
_base = None


def setUpModule():
    global _httpd, _base
    _httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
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


class PageTest(unittest.TestCase):
    def setUp(self):
        status, _, _ = request("POST", "/_test/reset", '{"value":0}')
        self.assertEqual(status, 204)

    def _html(self):
        status, headers, body = request("GET", "/")
        return status, headers, body.decode("utf-8")

    def test_root_serves_html(self):
        status, headers, html = self._html()
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn("charset=utf-8", headers.get("Content-Type", ""))
        self.assertIn("<!DOCTYPE html>", html)

    def test_index_alias_serves_same_page(self):
        status, headers, body = request("GET", "/index.html")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get("Content-Type", ""))
        self.assertIn(b"<!DOCTYPE html>", body)

    def test_counter_value_testid_visible_integer_only(self):
        _, _, html = self._html()
        match = re.search(
            r'<[^>]*data-testid="counter-value"[^>]*>([^<]*)<', html
        )
        self.assertIsNotNone(match, "counter-value element missing")
        visible = match.group(1).strip()
        self.assertRegex(visible, r"^\d+$", "visible text must be only an integer")

    def test_increment_button_testid_present(self):
        _, _, html = self._html()
        match = re.search(r'<button[^>]*data-testid="increment-button"[^>]*>', html)
        self.assertIsNotNone(match, "increment-button element missing")

    def test_testids_appear_exactly_once(self):
        _, _, html = self._html()
        self.assertEqual(html.count('data-testid="counter-value"'), 1)
        self.assertEqual(html.count('data-testid="increment-button"'), 1)

    def test_no_external_assets(self):
        _, _, html = self._html()
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("//cdn", html)
        self.assertNotIn("src=", html)
        self.assertNotIn("href=", html)

    def test_page_load_reads_counter(self):
        _, _, html = self._html()
        self.assertIn("fetch('/counter')", html)

    def test_button_posts_increment_once_per_click(self):
        _, _, html = self._html()
        self.assertIn("fetch('/counter/increment', { method: 'POST' })", html)
        self.assertEqual(html.count("addEventListener('click'"), 1)

    def test_page_does_not_touch_test_endpoints(self):
        _, _, html = self._html()
        self.assertNotIn("/_test/reset", html)

    def test_post_root_is_405(self):
        status, headers, _ = request("POST", "/", "{}")
        self.assertEqual(status, 405)
        self.assertEqual(headers.get("Allow"), "GET")

    def test_api_still_works_alongside_page(self):
        status, _, payload = request("POST", "/counter/increment")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 1})
        status, _, payload = request("GET", "/counter")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"value": 1})
        status, _, payload = request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"status": "ok"})


if __name__ == "__main__":
    unittest.main()
