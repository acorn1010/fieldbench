"""Ensure prior entries, fresh entries and expired sessions cannot silently change."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from field import data, desk, evaluate, protocol, tasks


class Study(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for mod in (protocol, evaluate):
            self.enterContext(patch.object(mod, "ROOT", self.root))
        self.enterContext(patch.object(protocol, "LOCK", self.root / "lock.json"))
        data.save(protocol.LOCK, {"test": True})
        self.task = "mesh"
        self.code = tasks.starter(self.task)
        self.row = ["ticket", self.task, 0, next(iter(protocol.MODELS))]
        for file in ("tickets", "order"):
            data.save(self.root / f"{file}.json", [self.row])
        data.save(self.root / "public" / "mesh.json", tasks.public(self.task))

    def test_benchmark_columns_cannot_be_model_tags(self):
        for tag in ("starter", "control", "reference"):
            with patch.object(protocol, "MODELS", {tag: {}}), self.assertRaisesRegex(ValueError, "reserved"):
                protocol.tickets()

    def test_incomplete_or_tampered_submission(self):
        with self.assertRaises(RuntimeError):
            evaluate.sealed(create=True)
        desk.execute(self.root, "ticket", "brief", "")
        with self.assertRaises(RuntimeError):
            evaluate.sealed(create=True)
        desk.execute(self.root, "ticket", "save", self.code)
        self.assertEqual(evaluate.sealed(create=True), evaluate.sealed())
        record = self.root / "submissions" / "ticket" / "final.json"
        record.write_text(
            data.compact({"seconds": 5, "verb": "save", "code": "wrong", "sha256": protocol.digest("wrong")})
        )
        with self.assertRaises(ValueError):
            evaluate.sealed()

    def test_expiry_reuses_the_last_draft(self):
        with patch("time.time", return_value=5), patch.object(desk, "practice", return_value="ok"):
            desk.execute(self.root, "ticket", "brief", "")
            desk.execute(self.root, "ticket", "test", self.code)
            desk.execute(self.root, "ticket", "test", self.code + "\n")
        self.assertEqual(next(iter(evaluate.sealed(create=True).values())), (self.code + "\n", "draft2"))

    def test_replacement_cannot_be_imported(self):
        _, t, b, m = self.row
        data.save(self.root / "carry.json", {"entries": [{"task": t, "build": b, "model": m}]})
        with self.assertRaises(ValueError):
            protocol.imported()

    def test_timing_and_bonus_cannot_hide_duplicate_levels(self):
        for task in data.AREAS["games"]:
            self.assertEqual(protocol.case_id(task, [[1], 3, 0]), protocol.case_id(task, [[1], 30, 5]))
        self.assertNotEqual(protocol.case_id("shop", [[1], 3, 0]), protocol.case_id("shop", [[1], 3, 1]))
