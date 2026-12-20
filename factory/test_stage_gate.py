"""Regression tests for literal delivery of a multipart BAND handoff."""
import unittest

from stage_gate import complete_packet, messages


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
