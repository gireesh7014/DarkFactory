"""Offline regression tests for the bridge between the two packages."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import practice_seats as seats
from practice_usage import assistant_records, totals
import toy_room as room
import workspace


class PracticeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=workspace.ROOT)
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.enterContext(patch.object(seats, "REPO", self.folder))
        self.enterContext(patch.object(room, "WORK", self.folder))
        self.band = self.enterContext(patch.object(room, "band"))
        self.enterContext(patch.object(seats, "band", side_effect=AssertionError("live call")))

    def test_open_code_schema_does_not_change_route(self):
        seats.check_config(create=True)
        path = self.folder / "opencode.json"
        config = json.loads(path.read_text())
        self.assertTrue(config["model"].endswith("-free"))
        self.assertEqual(config["model"], config["small_model"])
        config["$schema"] = "https://opencode.ai/config.json"
        path.write_text(json.dumps(config))
        seats.check_config()
        config["small_model"] = "other/model"
        path.write_text(json.dumps(config))
        with self.assertRaises(SystemExit):
            seats.check_config()

    def test_never_replace_prior_files(self):
        path = self.folder / "seats.json"
        workspace.write_once(path, b"original")
        workspace.write_once(path, b"original")
        with self.assertRaises(FileExistsError):
            workspace.write_once(path, b"replacement")
        self.assertEqual(path.read_bytes(), b"original")

    def test_room_status_supports_plain_text_interrupts(self):
        for raw in ("interrupted", None, "null", ["error"]):
            self.assertEqual(room.event_fields(raw), {})
        self.assertEqual(room.event_fields('{"event":"complete"}')["event"], "complete")

    def test_status_distinguishes_saved_policy_from_running_seat(self):
        requests = [{"status": status, "request": {"chat_id": chat}}
                    for status, chat in [("pending", "here"), ("pending", "elsewhere"),
                                         ("resolved", "here")]]
        self.band.side_effect = [
            json.dumps({"approval_policy": "approve-all"}),
            json.dumps({"desired_generation": 9, "effective_generation": 8}),
            json.dumps({"value": requests}),
        ]
        result = room.seat_status("here", "reviewer")
        self.assertIn("saved policy=approve-all", result)
        self.assertIn("change pending", result)
        self.assertIn("pending tool requests=1", result)
        self.assertEqual([call.args[2:4] for call in self.band.call_args_list],
                         [("runtime", "settings"), ("runtime", "configuration"),
                          ("permissions", "list")])
        self.assertEqual(self.band.call_args_list[0].args[4:], ("--host-session", "default-here"))

    def test_status_reports_inherited_policy_and_unknown_permissions(self):
        active = json.dumps({"desired_generation": 9, "effective_generation": 9})
        self.band.side_effect = ["{}", active, "[]", "{}", active, "{}"]
        result = room.seat_status("here", "coordinator")
        self.assertIn("saved policy=inherited", result)
        self.assertIn("in sync", result)
        self.assertIn("pending tool requests=0", result)
        with self.assertRaisesRegex(ValueError, "permissions response"):
            room.seat_status("here", "coordinator")

    def test_open_code_two_usage_keeps_cost_unknown_and_deduplicates(self):
        message = {"id": "message", "type": "assistant",
                   "model": {"id": "route:free", "providerID": "openrouter"},
                   "time": {"created": 1000, "completed": 2000},
                   "tokens": {"input": 8, "cache": {"read": 7}}}
        result = totals(assistant_records([{"type": "user"}, message, message]))
        stats = result["models"]["openrouter/route:free"]
        self.assertEqual((stats["input"], stats["cache_read"], stats["missing_cost"]), (8, 7, 1))
        self.assertIsNone(stats.get("reported_usd"))

    def test_real_bodies_and_qualified_mentions(self):
        cfg = seats.settings("test.owner")
        files = room.render(cfg)
        for role in seats.ROLES:
            content = files[role + ".md"].decode()
            self.assertIn("Model: " + seats.MODEL, content)
            for peer in set(seats.ROLES) - {role}:
                self.assertIn("@test.owner/" + peer, content)
            args = seats.create_args(role, probe=True)
            self.assertIn("--dry-run", args)
            self.assertNotIn("--instructions-stdin", args)
            self.assertIn("--instructions-stdin", seats.create_args(role, probe=False))

    def test_access_and_body_mismatch_block_dispatch(self):
        files = room.render(seats.settings("test"))
        coordinator_allowed = True
        for name, content in files.items():
            workspace.write_once(self.folder / "mandates" / name, content)
        def fake(*args):
            if args[0] == "whoami":
                return json.dumps({"handle": "test"})
            role = args[1].removeprefix("toy-")
            if "template" in args:
                return json.dumps({"template": {"thread": {"model": seats.MODEL},
                    "spawn_cwd": str(room.REPO), "spawn_command": str(seats.EXE),
                    "transport": "opencode"}})
            if "access" in args:
                return json.dumps({"manage_chat_people": coordinator_allowed and role == "coordinator",
                                   "send_as_owner": False})
            return json.dumps({"instructions": {"content": files[role+".md"].decode().replace("\n", "\r\n")}})
        self.band.side_effect = fake
        with patch.object(room, "check_config"), patch.object(room, "participants"):
            room.check_seats("local")
            coordinator_allowed = False
            with self.assertRaisesRegex(ValueError, "unexpected grants"):
                room.check_seats("local")
            coordinator_allowed = True
            files["coordinator.md"] += b"\nChanged"
            with self.assertRaisesRegex(ValueError, "different owner instructions"):
                room.check_seats("local")

    def test_private_paths_and_one_dispatch_even_after_send_error(self):
        self.assertEqual(room.KICKOFF, room.INFRA / ".local" / "starfield-buildathon-2026")
        self.assertEqual((room.REPO / "../../../toy.sh").resolve(), room.INFRA / "toy.sh")
        (self.folder / "room-id.txt").write_text("a"*36)
        (self.folder / ".git").mkdir()
        with (patch.object(room, "REPO", self.folder), patch.object(room, "verify"),
              patch.object(room, "check_seats", return_value={"Coordinator": "seat"}),
              patch.object(subprocess, "check_output", return_value=b""),
              patch.object(subprocess, "run") as run):
            run.return_value.returncode = 1
            self.band.side_effect = ['{"messages":[]}', TimeoutError()]
            with self.assertRaises(TimeoutError):
                room.dispatch()
            with self.assertRaisesRegex(SystemExit, "replay"):
                room.dispatch()
            self.assertEqual(self.band.call_count, 2)
            self.assertEqual(self.band.call_args.args[-2:], ("--mention", "seat"))
            text = (self.folder / "dispatch.txt").read_text()
            self.assertIn("unscored Toy", text)
            self.assertNotIn("scaffold", text)
            self.assertIn("single inline string", text)
            self.assertIn("wsl.exe -d Ubuntu --exec bash ../../../toy.sh N isolated", text)
