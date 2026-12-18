"""Lock the scale, paired uncertainty and treatment of failed attempts before testing models."""

from unittest import TestCase

from field import data, scores


def build(x):
    return {task: [[x, x] for _ in range(3)] for task in data.TASKS}


class Index(TestCase):
    def test_open_scale_and_equal_weight(self):
        sample = build(1)
        self.assertEqual(scores.index(sample)["all"], 1)
        self.assertAlmostEqual(scores.index(build(123))["all"], 123)
        sample["reuse"] = [[64, 64]] * 3
        self.assertAlmostEqual(scores.index(sample)["speed"], 4)
        self.assertAlmostEqual(scores.index(sample)["all"], 4**0.25)

    def test_zeros_count_and_missing_is_not_zero(self):
        sample = build(1)
        sample["shop"][0] = [0, 0]
        self.assertAlmostEqual(scores.index(sample)["all"], (2 / 3) ** (1 / 12))
        sample["shop"] = [[1, 0]] * 3
        self.assertEqual(scores.index(sample)["all"], 0)
        sample["route"] = []
        with self.assertRaises(ValueError):
            scores.index(sample)

    def test_paired_areas_and_build_omission(self):
        a = build(2)
        b = build(1)
        for k in data.TASKS:
            for i in range(3):
                a[k][i] = [1, 4]
        summary = scores.compare(a, b, samples=250)
        self.assertEqual(summary["all"]["verdict"], "first")
        self.assertAlmostEqual(summary["all"]["interval"][0], 2)
        self.assertEqual(len(summary["all"]["omissions"]), 3)
        self.assertEqual(scores.compare(b, b, samples=250)["all"]["verdict"], "tie")
        self.assertEqual(scores.compare(b, a, samples=250)["all"]["verdict"], "second")
        self.assertEqual(scores.compare(build(0), build(0), samples=250)["all"]["verdict"], "uncertain")

    def test_independent_builds_and_paired_workloads(self):
        a = build(1)
        b = build(1)
        for k in data.TASKS:
            a[k] = b[k] = [[0.5, 0.5], [1, 1], [2, 2]]
        result = scores.compare(a, b, samples=1200)
        self.assertLess(result["all"]["interval"][0], 1)
        self.assertGreater(result["all"]["interval"][1], 1)
        self.assertEqual(result["all"]["verdict"], "uncertain")
