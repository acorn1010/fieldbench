"""Exercise a separate replay implementation on all twelve contracts."""

from unittest import TestCase, skipUnless

from field import audit, data, judge, runner


class Independent(TestCase):
    @skipUnless(
        (data.ROOT / "trial" / "complete.json").exists(), "Need the ignored pilot calibration level set"
    )
    def test_independent_replay_of_starters(self):
        root = data.ROOT / "trial"
        for task in data.TASKS:
            for c in (0, 1):
                with self.subTest(task=task, condition=c):
                    levels = data.read(data.path(root, task, c))
                    ref = runner.reference(root, task, c)
                    audit.verify(task, levels, ref)
                    tampered = {**ref, "values": [v + 1 for v in ref["values"]]}
                    if task in data.AREAS["speed"]:
                        tampered["plans"] = [[10000]] * len(levels)
                    with self.assertRaises(audit.Mismatch):
                        audit.verify(task, levels, tampered)

    def test_apple_exact_with_setup_delay(self):
        args = [[1] * 10, [[1] * 10 for _ in range(4)], 12, 6]
        plan = [[0, 0], [1, 0], [2, 0], [3, 0]]
        self.assertEqual(audit.harvest(args, plan), judge.apple_assets(args, plan))

    def test_workflow_equal_finishes(self):
        tasks = [[2, 1, []], [3, 1, []], [4, 5, [1]], [2, 1, [0]], [8, 1, [2, 3]]]
        plan = [[3, 0], [2, 0], [4, 0], [0, 1], [1, 0]]
        args = [tasks, 2, [20, 45, 75]]
        self.assertEqual(audit.workflow(args, plan), judge.score("recover", args, plan))

    def test_stale_or_lost_durable_data_does_not_recover(self):
        with self.assertRaises(audit.Mismatch):
            audit.pages([2, 1, 2, [[0, 0], [1], [1]]], [[[0, 2]], [[1, 1]], [[0, 1], [1, 2]]])
