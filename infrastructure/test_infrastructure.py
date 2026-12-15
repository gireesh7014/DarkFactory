"""Local tests for operator tooling. No agent calls or submission artifacts."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bootstrap import LOCAL
import benchmark
import practice
import review
from room_audit import validate_export
import usage


class UsageTests(unittest.TestCase):
    def test_cost_and_cache_are_separate(self):
        info = {"role": "assistant", "providerID": "test", "modelID": "unit",
                "time": {"created": 1000, "completed": 2500}, "cost": 0.5,
                "tokens": {"input": 5, "output": 2, "reasoning": 1, "cache": {"read": 30}}}
        result = usage.totals([{"info": info}, {"info": {"role": "user"}}])
        self.assertEqual(result["span_seconds"], 1.5)
        stats = result["models"]["test/unit"]
        self.assertEqual((stats["input"], stats["cache_read"], stats["reported_usd"]), (5, 30, 0.5))
        self.assertIsNone(benchmark.measure([])["cost_usd"])

    def test_ledger_preserves_restarts_and_rejects_duplicate_seats(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp, patch.object(usage, "LOCAL", Path(temp)):
            first = ["room=test uuid=ses_" + name for name in practice.ROLES]
            with patch.object(usage, "run", side_effect=first):
                usage.remember_sessions("test")
            with patch.object(usage, "run", side_effect=[first[0], "room=test uuid=ses_new", first[2]]):
                ledger = usage.remember_sessions("test")
            self.assertEqual(ledger["Implementer"], ["ses_Implementer", "ses_new"])
            with patch.object(usage, "run", return_value=first[0]), self.assertRaises(ValueError):
                usage.remember_sessions("test")


class CheckTests(unittest.TestCase):
    def test_export_identity_and_chronology(self):
        event = {"id": "first", "insertedAt": "2026-12-15T16:00:01Z"}
        doc = {"room": {"id": "toy"}, "scope": "full", "messages": [event],
               "exportedAt": "2026-12-15T16:01:00Z"}
        validate_export(doc, "toy")
        for mismatch in (dict(room={"id": "elsewhere"}), dict(scope="filtered"),
                         dict(messages=[event, event]), dict(exportedAt="2026-12-15T15:00:00Z")):
            with self.subTest(mismatch=mismatch), self.assertRaises(ValueError):
                validate_export(doc | mismatch, "toy")

    def test_report_must_be_complete_and_match_commit(self):
        body = dict(state="completed", mode="isolated", revision="head",
                    claimed_stage="1", highest_contiguous=1, probe=dict(suite="2", status="fail"))
        with patch.object(review.report, "validate", side_effect=lambda *_: []):
            self.assertEqual(review.stage_errors(body, 1, "head", "isolated"), [])
            for mismatch in (dict(state="running"), dict(mode="host"), dict(revision="old"),
                             dict(overshoot="2"), dict(pytest_args=["-k", "subset"]),
                             dict(probe=None), dict(highest_contiguous=0), dict(claimed_stage=None)):
                with self.subTest(mismatch=mismatch):
                    self.assertTrue(review.stage_errors(body | mismatch, 1, "head", "isolated"))

    def test_blocked_dispatch_never_opens_spec_or_sends(self):
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            repo = Path(temp)
            (repo / ".git").mkdir()
            with (patch.object(practice, "REPO", repo), patch.object(practice, "LOCAL", repo),
                  patch.object(practice, "verify"), patch.object(practice, "participants"),
                  patch.object(practice, "run", return_value="") as calls,
                  patch.object(subprocess, "run", side_effect=subprocess.CalledProcessError(1, "verify")),
                  patch.object(Path, "read_text", autospec=True, return_value="docker build ./stage-1") as reads):
                with self.assertRaises(subprocess.CalledProcessError):
                    practice.dispatch("test", 2)
                reads.assert_called_once_with(repo / "stage-1/RUN.md", encoding="utf-8")
                self.assertTrue(all(c.args[0] == "git" for c in calls.call_args_list))
                self.assertFalse(list(repo.glob("*.txt")))
                reads.return_value = "docker build ./stage-2"
                with self.assertRaisesRegex(ValueError, "different stage"):
                    practice.dispatch("test", 2)


if __name__ == "__main__":
    unittest.main()
