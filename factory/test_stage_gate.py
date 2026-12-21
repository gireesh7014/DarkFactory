"""Regression tests for literal delivery of a multipart BAND handoff."""
from datetime import datetime, timedelta, timezone
import unittest

from stage_gate import Message, close_stage, complete_packet, messages


class PacketTests(unittest.TestCase):
    task = "DISPATCH stage 1\nBuild the requested artifact"
    spec = 'First line\n\n| "x" |  y |\nLast line'
    header = "Roles and base\nScope and evidence\n"

    def test_preserve_raw_message_endings(self):
        seats = {"Coordinator": "c", "Implementer": "i", "Reviewer": "r"}
        row = dict(id="a", sender_id="c", sender_type="Agent", message_type="text",
                   inserted_at="2026-01-10T10:00:00Z",
                   content="@[[i]] @[[r]]\r\nHeader\r\nFirst line\r\n\r\n")
        event, = messages([row], seats)
        self.assertEqual(event.text, "Header\nFirst line\n\n")
        self.assertEqual(event.targets, {"Implementer", "Reviewer"})

    def test_repeated_headers_and_exact_payload(self):
        parts = [self.header + self.task + "\nFirst line\n\n",
                 self.header + '| "x" |  y |\n', self.header + "Last line\n"]
        self.assertTrue(complete_packet(parts, self.task, self.spec))
        for change in ('| x |  y |\n', '| "x" | y |\n', "", 'Extra line\n| "x" |  y |\n'):
            with self.subTest(change=change):
                self.assertFalse(complete_packet(
                    [parts[0], self.header + change, parts[2]], self.task, self.spec))
        self.assertFalse(complete_packet([parts[0].rstrip(), *parts[1:]], self.task, self.spec))
        self.assertFalse(complete_packet([parts[0], "Changed " + parts[1], parts[2]],
                                         self.task, self.spec))

    def test_ordinary_packets(self):
        self.assertTrue(complete_packet([self.task, self.spec], self.task, self.spec))
        self.assertTrue(complete_packet([self.task + "\n" + self.spec], self.task, self.spec))
        self.assertFalse(complete_packet([self.spec], self.task, self.spec))
        self.assertFalse(complete_packet([self.task, self.spec[:-1]], self.task, self.spec))

    def test_repeated_section_label_only_at_message_boundary(self):
        label = "CURRENT SPECIFICATION (verbatim):\n"
        first = self.header + self.task + "\n" + label + "First line\n\n"
        tail = '| "x" |  y |\nLast line'
        self.assertTrue(complete_packet([first, self.header + label + tail], self.task, self.spec))
        self.assertFalse(complete_packet([first, self.header + "Extra\n" + tail], self.task, self.spec))
        self.assertFalse(complete_packet([first, self.header + label + tail[1:]], self.task, self.spec))
        self.assertFalse(complete_packet([first + label + tail], self.task, self.spec))

    def test_numbered_verbatim_blocks(self):
        first = self.task + "\nCURRENT SPECIFICATION (verbatim, part 1/2):\nFirst line\n\n"
        last = 'Continuation\nCURRENT SPECIFICATION (verbatim, part 2/2):\n| "x" |  y |\nLast line\n'
        self.assertTrue(complete_packet([first, last], self.task, self.spec))
        page = first.removeprefix(self.task + "\n")
        self.assertTrue(complete_packet([self.task, page, last], self.task, self.spec))
        self.assertTrue(complete_packet([first, last + "\nEvidence: tests passed"], self.task, self.spec))
        self.assertFalse(complete_packet([self.task, last, page], self.task, self.spec))
        for bad in (last.replace("2/2", "1/2"), last.replace("2/2", "2/3"),
                    last.replace("  y", " y"), last + "additional spec"):
            self.assertFalse(complete_packet([first, bad], self.task, self.spec))

    def test_one_directed_resend_does_not_start_a_second_assignment(self):
        commit, tree = "a" * 40, "b" * 40
        first = "ASSIGN stage 1 plan 1 part 1/2\n" + self.task
        second = "ASSIGN stage 1 plan 1 part 2/2\n" + self.spec
        ready = f"READY stage 1 plan 1 commit {commit} part 1/1\n{self.task}\n{self.spec}"
        accept = f"ACCEPT stage 1 plan 1 commit {commit} report run-1\nChecked"
        final = f"FINAL stage 1 plan 1 commit {commit} tree {tree} report run-1\nDone"
        peers = {"Coordinator", "Implementer", "Reviewer"}

        def verify(*retry, recap=None, submission=(ready,), repair=(), receipt=None):
            rows = [("User", self.task), ("Coordinator", first), ("Coordinator", second),
                    *(("Coordinator", text) for text in retry),
                    *repair,
                    *(("Implementer", text) for text in submission),
                    ("Reviewer", accept), ("Coordinator", final)]
            if receipt:
                rows.insert(-2, ("Coordinator", receipt))
            start = datetime(2026, 1, 1, tzinfo=timezone.utc)
            events = [Message(start + timedelta(seconds=i), sender,
                              {"Coordinator"} if sender == "User" else
                              {"Reviewer"} if text == receipt else peers - {sender}, text)
                      for i, (sender, text) in enumerate(rows)]
            if recap:
                events.append(Message(start + timedelta(seconds=len(rows)), "Reviewer",
                                      {"Coordinator"}, recap))
            return close_stage(1, events, self.task, self.spec)

        self.assertEqual(verify(first).commit, commit)
        with self.assertRaises(ValueError):
            verify(first + " changed")
        with self.assertRaises(ValueError):
            verify(first, first)
        with self.assertRaises(ValueError):
            verify(first.replace("1/2", "1/3"))
        summary = f"ACCEPT stage 1 plan 1, commit `{commit}`, report `run-1` (sent earlier)."
        self.assertEqual(verify(recap=summary).commit, commit)
        for invalid in (summary.replace(commit, tree), summary.replace("run-1", "run-10"),
                        summary + " REJECT", accept):
            with self.assertRaises(ValueError):
                verify(recap=invalid)
        one = f"FIXED stage 1 plan 1 part 1/2\nCommit: {commit}\n{self.task}\nFirst line\n\n"
        two = (f"FIXED stage 1 plan 1 part 2/2\nEvidence: frozen commit {commit}; tested\n"
               '| "x" |  y |\nLast line')
        with self.assertWarnsRegex(UserWarning, "first candidate labeled FIXED"):
            self.assertEqual(verify(submission=(one, two)).commit, commit)
        for bad in (two.replace(commit, tree), two.replace(commit, ""), two[:-2]):
            with self.assertRaises(ValueError):
                verify(submission=(one, bad))
        original = "c" * 40
        reject = (("Implementer", ready.replace(commit, original)),
                  ("Reviewer", f"REJECT stage 1 plan 1 commit {original}\nRegression"))
        brief = (f"ASSIGN stage 1 plan 1 part 1/1\nRepair 1, scope\n"
                 f"Evidence: clean rejected base {original}\n{self.task}\n{self.spec}")
        fixed = ready.replace("READY", "FIXED")
        self.assertEqual(verify(submission=(fixed,),
                                repair=(*reject, ("Coordinator", brief))).commit, commit)
        for bad in (brief.replace(original, tree), brief.replace("Repair 1", "Repair 2")):
            with self.assertRaises(ValueError):
                verify(submission=(fixed,), repair=(*reject, ("Coordinator", bad)))
        receipt = f"FIXED stage 1 plan 1 repair 1 received: commit {commit}, reported"
        followup = (*reject, ("Coordinator", brief.replace("clean rejected base", "base")))
        self.assertEqual(verify(submission=(fixed,), repair=followup, receipt=receipt).commit, commit)
        with self.assertRaises(ValueError):
            verify(submission=(fixed,), repair=followup, receipt=receipt.replace(commit, tree))
