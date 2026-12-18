"""Check diagnostic comparisons separately from the registered score."""

from unittest import TestCase

from field.data import TASKS
from report import pair_order, repeatability, sensitivity, subset_index, task_mean


def sample():
    return {task: [[1, 1] for _ in range(3)] for task in TASKS}


class Diagnostics(TestCase):
    def test_omitting_the_same_attempt_for_both_authors(self):
        a, b = sample(), sample()
        a["reuse"][0] = [0, 0]
        b["reuse"][0] = [10, 10]
        result = sensitivity(a, b, {("reuse", 0)})
        self.assertEqual(result["clean"], 1)
        self.assertEqual(result["only_build"][0], 0)
        self.assertLess(result["omit_area"]["games"], 1)
        self.assertEqual(result["omit_area"]["speed"], 1)
        self.assertAlmostEqual(task_mean(a["reuse"]), 2 / 3)

    def test_areas_keep_their_weight_when_a_problem_is_removed(self):
        a = sample()
        a["mesh"] = [[256, 256]] * 3
        self.assertAlmostEqual(subset_index(a, skip=["route"]), 2)
        result = sensitivity(a, sample(), {("mesh", i) for i in range(3)})
        self.assertEqual(result["omitted_tasks"], ["mesh"])
        self.assertEqual(result["clean"], 1)
        self.assertAlmostEqual(result["two_new"], 16)

    def test_reversal_and_tie_are_different(self):
        equal = {t: 1 for t in TASKS}
        results = {
            split: {"index": {"a": {"tasks": dict(equal)}, "b": {"tasks": dict(equal)}}}
            for split in ("primary", "repeat")
        }
        results["primary"]["index"]["a"]["tasks"].update(mesh=2, shop=3)
        results["repeat"]["index"]["b"]["tasks"]["mesh"] = 2
        (row,) = repeatability(results, ["a", "b"])
        self.assertEqual(row["reversals"], ["mesh"])
        self.assertIn("shop", row["ties_in_either"])

    def test_each_pair_is_compared_once(self):
        pairs = pair_order(["sol", "opus48", "astra", "opus55"])
        self.assertEqual(len(set(map(frozenset, pairs))), 6)
        self.assertEqual(len(pairs), 6)
        self.assertEqual(pairs[:2], [("astra", "sol"), ("opus55", "opus48")])
