"""Verify practice quotas, finality and scoring all repeated attempts with no hidden feedback."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from field import data, desk, protocol, tasks


class Access(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.token = "b51ec58d3c"
        self.code = tasks.starter("route")
        data.save(self.root / "tickets.json", [[self.token, "route", 0, "opus"]])
        data.save(self.root / "public" / "route.json", tasks.public("route"))

    def call(self, verb, source="", at=1):
        with patch("field.desk.time.time", return_value=at):
            return desk.execute(self.root, self.token, verb, source)

    def test_limits_and_receipt(self):
        self.assertIn(self.code, self.call("brief"))
        with patch("field.desk.practice", return_value="results") as fake:
            self.call("test", self.code)
            self.call("test", self.code + " ")
            with self.assertRaises(desk.Rejected):
                self.call("test", "function solve(){}")
            self.assertEqual(fake.call_count, 2)
        self.assertIn("SAVED", self.call("keep1"))
        self.assertEqual(desk.submission(self.root, self.token)[0], self.code)
        with self.assertRaises(desk.Rejected):
            self.call("save", "function solve(){}")

    def test_clock_cannot_reset_and_draft_is_retained(self):
        self.call("brief")
        self.call("brief", at=900)
        with patch("field.desk.practice", return_value="results"):
            self.call("test", self.code, at=1180)
        with self.assertRaises(desk.Rejected):
            self.call("save", "function solve(){}", at=1300)
        self.assertEqual(desk.submission(self.root, self.token), (self.code, "draft1"))

    def test_no_reading_other_seats_and_no_privileged_operations(self):
        with self.assertRaises(desk.Rejected):
            desk.execute(self.root, "../hidden", "brief", "")
        for action in ["save", "keep1", "hidden"]:
            with self.assertRaises(desk.Rejected):
                self.call(action, self.code)
        self.call("brief")
        with self.assertRaises(desk.Rejected):
            self.call("save", "a" * 65537)

    def test_each_seat_has_a_unique_task_model_build_combination(self):
        tickets = protocol.tickets()
        n = len(protocol.MODELS)
        self.assertEqual(len(tickets), 36 * n)
        self.assertEqual(len({t[0] for t in tickets}), 36 * n)
        self.assertEqual(len({tuple(t[1:]) for t in tickets}), 36 * n)
        for i in range(0, len(tickets), n):
            block = tickets[i : i + n]
            self.assertEqual(len({tuple(x[1:3]) for x in block}), 1)
            self.assertEqual({x[3] for x in block}, set(protocol.MODELS))
