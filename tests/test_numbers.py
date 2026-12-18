"""Test the public score calculation without starting any models or solver code."""

import copy
from decimal import Decimal
from hashlib import sha256
from unittest import TestCase

from verify import ROOT, check_cases, check_load, gain, geometric

CODE = "c" * 64
SOURCE = (ROOT / "field/starters/reuse.js").read_bytes()
START = sha256(SOURCE).hexdigest()
TIMED = sha256(SOURCE.strip()).hexdigest()
REF = "e" * 64


def measurement():
    """Return one artificial correct row with seven paired timing passes."""
    return {
        "code": CODE,
        "plan_hash": REF,
        "selection": "final",
        "checked": 12,
        "stats": {},
        "node": "test",
        "meter": "cycles",
        "input": "sample",
        "lock": "study",
        "values": [80] * 12,
        "errors": [None] * 12,
        "work": [1] * 12,
        "stops": [False] * 12,
        "saves": [0] * 12,
        "assets": [],
        "gain": 2,
        "trials": [[k, 2] for k in (1, 2, 3, 4, 5, 6, 1000)],
    }


class Numbers(TestCase):
    def setUp(self):
        self.spec = {"input": "sample", "count": 12}
        self.lock = {
            "tasks": {"reuse": {"control_source": CODE, "control": {"mode": 1}, "work": 4096}},
            "files": {"field/starters/reuse.js": START},
            "meter": "cycles",
            "node": {"node.exe": "test"},
            "models": {"a": {}},
        }
        self.entries = {("reuse", i, "a"): (CODE, "final") for i in range(3)}
        row = measurement()
        self.load = {
            "reference": dict(row, code=START, gain=1, trials=[]),
            "runs": {
                "a": [copy.deepcopy(row) for _ in range(3)],
                "control": [dict(row, selection="choice1")],
                "starter": [dict(row, code=TIMED, selection="timer", trials=[[5, 5]] * 7, gain=1)],
            },
        }

    def calculate(self):
        return check_load("reuse", self.load, self.spec, self.lock, "study", self.entries, {})

    def test_timing_median_and_arithmetic_mean_with_failure(self):
        self.assertEqual(self.calculate()["a"], 2)
        row = self.load["runs"]["a"][0]
        row.update(gain=0, trials=[], checked=11)
        row["errors"][0] = "incorrect"
        row["values"][0] = None
        self.assertEqual(self.calculate()["a"], Decimal(4) / 3)

    def test_swaps_and_truncation(self):
        row = self.load["runs"]["a"][0]
        for field, value in [
            ("input", "another"),
            ("code", START),
            ("selection", "draft1"),
            ("checked", 11),
            ("errors", [None] * 11),
            ("plan_hash", START),
            ("meter", "thread-ns"),
            ("trials", [[2, 2]] * 7),
            ("gain", 1.9),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load["runs"]["a"][0] = dict(row, **{field: value})
                self.calculate()

    def test_harvest_and_checkpoint(self):
        row = {
            "values": [200000, None],
            "errors": [None, "budget"],
            "checked": 1,
            "assets": [4],
            "plan_hash": REF,
            "stops": [True, True],
            "saves": [1, 0],
            "work": [4097, 4097],
        }
        check_cases("apple", row, 2, 4096)
        for changes in ({"assets": [5]}, {"saves": [0, 0]}, {"plans": [[]]}, {"work": [10, 4097]}):
            with self.assertRaises(ValueError):
                check_cases("apple", row | changes, 2, 4096)

    def test_valid_railway_plan_can_spend_everything(self):
        row = {
            "values": [0],
            "errors": [None],
            "checked": 1,
            "assets": [],
            "plan_hash": REF,
            "stops": [False],
            "saves": [0],
            "work": [4],
            "trials": [],
        }
        check_cases("rail", row, 1, 4096)
        self.assertEqual(gain("rail", row, {"values": [20000]}), 0)

    def test_native_direction_and_offsets(self):
        for task, want in [
            ("route", Decimal(2)),
            ("rail", Decimal("0.5")),
            ("same", Decimal(3) / 5),
            ("apple", Decimal(3) / 5),
        ]:
            row = {"errors": [None], "trials": [], "values": [2]}
            self.assertEqual(gain(task, row, {"values": [4]}), want)
        self.assertEqual(geometric([Decimal(4), Decimal(0)]), 0)

    def test_missing_entry_has_empty_digest_and_no_valid_cases(self):
        row = measurement()
        row.update(selection="missing", code=sha256(b"").hexdigest())
        with self.assertRaises(ValueError):
            check_cases("reuse", row, 12, 4096)
        row.update(errors=["exception"] * 12, values=[None] * 12, checked=0, trials=[])
        check_cases("reuse", row, 12, 4096)
        with self.assertRaises(ValueError):
            check_cases("reuse", row | {"code": CODE}, 12, 4096)
