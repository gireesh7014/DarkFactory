"""Offline checks for the preparation files only. Run via unittest discovery."""

from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import prepare


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.seats = json.loads((prepare.ROOT / "seats.example.json").read_text("utf-8"))
        for role, seat in self.seats.items():
            seat.update(harness="Example runtime", model=f"example/{role}-id")

    def test_blank_headers_are_rejected(self):
        for field in ("harness", "model"):
            with self.subTest(field=field):
                seat = self.seats["reviewer"]
                prior, seat[field] = seat[field], ""
                with self.assertRaisesRegex(ValueError, "reviewer." + field):
                    prepare.render(self.seats)
                seat[field] = prior

    def test_bad_seat_data_is_rejected(self):
        for key, value in (
            ("handle", "@COORDINATOR"), ("handle", "missing-at"),
            ("model", "TBD"), ("model", "<model>"), ("effort", "high\nextra"),
            ("provider", None), ("unexpected", "extra"), ("handle", "@a/b/c"),
            ("handle", "@a/"), ("handle", "@/qa"), ("handle", "@a b/qa"),
        ):
            with self.subTest(key=key, value=value):
                bad = self.seats | {"implementer": self.seats["implementer"] | {key: value}}
                with self.assertRaises(ValueError):
                    prepare.render(bad)
        del self.seats["reviewer"]
        with self.assertRaises(ValueError):
            prepare.render(self.seats)

    def test_owner_qualified_handles(self):
        for role, seat in self.seats.items():
            seat["handle"] = "@example.owner/" + role
        for name, data in prepare.render(self.seats).items():
            role = name.removesuffix(".md")
            self.assertEqual(set(prepare.MENTION.findall(data.decode())),
                             {"example.owner/" + r for r in prepare.ROLES if r != role})
        self.seats["reviewer"]["handle"] = "@EXAMPLE.owner/IMPLEMENTER"
        with self.assertRaisesRegex(ValueError, "distinct"):
            prepare.render(self.seats)

    def test_exact_headers_and_peer_handles(self):
        self.seats["implementer"]["handle"] = "@reviewer"
        self.seats["reviewer"].update(handle="@qa-2", provider="Example host", effort="high")
        self.seats["coordinator"]["handle"] = "@lead"
        files = prepare.render(self.seats)
        self.assertEqual(set(files), {"coordinator.md", "implementer.md", "reviewer.md"})
        for role, seat in self.seats.items():
            header, body = files[role + ".md"].decode().split("\n\n", 1)
            expected = f"Harness: Example runtime\nModel: example/{role}-id"
            if role == "reviewer":
                expected += "\nEffort: high\nProvider: Example host"
            self.assertEqual(header, expected)
            peers = {other["handle"] for other in self.seats.values() if other != seat}
            self.assertEqual({"@" + name for name in prepare.MENTION.findall(body)}, peers)

    def test_candidate_is_complete_and_never_overwritten(self):
        with tempfile.TemporaryDirectory(dir=prepare.ROOT) as directory:
            root = Path(directory)
            settings = root / "seats.local.json"
            settings.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                prepare.prepare(root)
            self.assertFalse((root / "candidate").exists())
            settings.write_text(json.dumps(self.seats), encoding="utf-8-sig")
            output = io.StringIO()
            with redirect_stdout(output):
                prepare.prepare(root)
            with self.assertRaisesRegex(ValueError, "Archive"):
                prepare.prepare(root)
            for name, data in prepare.render(self.seats).items():
                self.assertEqual((root / "candidate" / "mandates" / name).read_bytes(), data)
                self.assertIn(hashlib.sha256(data).hexdigest(), output.getvalue())
