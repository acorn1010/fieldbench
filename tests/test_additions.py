"""Verify a separate model entry without starting the judge or reading hidden cases."""

import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase

from verify import DRAWS, ROOT, TASKS, digest, read, verified_study, verify


class LaterEntry(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        source = ROOT / "results"
        for name in ("study-lock", "entries", "sessions", *DRAWS):
            copyfile(source / f"{name}.json", self.base / f"{name}.json")
        self.tag = "opus56"
        self.addition = self.base / self.tag
        self.addition.mkdir()
        self.files = read(source / "additions.json")[self.tag]
        for name in self.files:
            copyfile(source / self.tag / f"{name}.json", self.addition / f"{name}.json")
        self.write_manifest()

    def write_manifest(self):
        (self.base / "additions.json").write_text(json.dumps({self.tag: self.files}))

    def change(self, name, edit):
        """Recompute the file digest to exercise content checks as well as file identity."""
        path = self.addition / f"{name}.json"
        data = read(path)
        edit(data)
        path.write_text(json.dumps(data))
        self.files[name] = digest(path)
        self.write_manifest()

    def test_preserves_original_scores_and_covers_every_workload(self):
        models, sessions, draws, tables = verified_study(self.base)
        self.assertEqual(models[self.tag]["model"], "claude-opus-5-6")
        new = [row for row in sessions if row["model"] == self.tag]
        self.assertEqual(len(new), 36)
        self.assertEqual(sum(len(row["practice"]) for row in new), 70)
        self.assertEqual(sum(row["practice_stdin_errors"] for row in new), 3)
        self.assertEqual(sum(row["practice_reply_recovered"] for row in new), 1)
        (self.base / "additions.json").unlink()
        original = verify(self.base)
        for split in DRAWS:
            self.assertGreater(tables[split].pop(self.tag)["all"], 0)
            self.assertEqual(tables[split], original[split])
            self.assertEqual(len(draws[split]["additional_timers"][self.tag]), 6)
            for key in TASKS:
                for block in draws[split]["workloads"][key]:
                    self.assertEqual(len(block["runs"][self.tag]), 3)

    def test_unlisted_change(self):
        (self.addition / "repeat.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Changed opus56 repeat"):
            verify(self.base)

    def test_wrong_model(self):
        self.change("sessions", lambda rows: rows[0].update(executed_model="different"))
        with self.assertRaisesRegex(ValueError, "Different model setting"):
            verify(self.base)

    def test_shortened_deadline(self):
        self.change("registration", lambda row: row.update(seconds=600))
        with self.assertRaisesRegex(ValueError, "Different authoring limits"):
            verify(self.base)

    def test_invalid_practice_incident(self):
        self.change("sessions", lambda rows: rows[0].update(practice_reply_recovered="no"))
        with self.assertRaisesRegex(ValueError, "Invalid practice incident"):
            verify(self.base)

    def test_bad_practice_workload_count(self):
        self.change("sessions", lambda rows: rows[0]["practice"][0].update(gains=[1]))
        with self.assertRaisesRegex(ValueError, "Invalid practice record"):
            verify(self.base)

    def test_different_cases(self):
        self.change("repeat", lambda d: d["workloads"]["shop"][0][self.tag][1].update(input="0" * 64))
        with self.assertRaisesRegex(ValueError, "Wrong cases"):
            verify(self.base)

    def test_different_submission_on_second_draw(self):
        self.change("repeat", lambda d: d["workloads"]["same"][1][self.tag][0].update(code="0" * 64))
        with self.assertRaisesRegex(ValueError, "Different program"):
            verify(self.base)

    def test_requires_new_timer_checks(self):
        self.change("primary", lambda d: d["workloads"]["areas"][1].pop("starter"))
        with self.assertRaisesRegex(ValueError, "Missing or extra measurements"):
            verify(self.base)

    def test_cannot_rewrite_control(self):
        self.change("primary", lambda d: d["workloads"]["log"][0].update(control=[]))
        with self.assertRaisesRegex(ValueError, "Missing or extra measurements"):
            verify(self.base)

    def test_rejects_unknown_final_method(self):
        self.change("sessions", lambda rows: rows[0].update(method="other"))
        with self.assertRaisesRegex(ValueError, "Invalid final method"):
            verify(self.base)

    def test_cannot_keep_missing_draft(self):
        self.change("sessions", lambda rows: rows[0].update(method="keep2", practice=[]))
        with self.assertRaisesRegex(ValueError, "Missing practice draft"):
            verify(self.base)

    def test_cannot_add_a_workload(self):
        self.change("primary", lambda d: d["workloads"]["areas"].append({}))
        with self.assertRaisesRegex(ValueError, "A workload is missing"):
            verify(self.base)
