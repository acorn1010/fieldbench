"""A calibration control may be selected only by practice results, without hidden feedback."""

from unittest import TestCase, skipUnless

from field import audit, controls, data, runner


class Controls(TestCase):
    def test_selection_includes_starter_and_requires_two_conditions(self):
        self.assertEqual(controls.pick([[1, 1], [3, 0], [1.3, 1.2]]), 2)
        self.assertEqual(controls.pick([[1, 1], [1, 1], [1.9, 0.4]]), 0)
        with self.assertRaises(ValueError):
            controls.pick([[1, 1], [1.01]])

    @skipUnless((data.ROOT / "trial" / "complete.json").exists(), "Need the ignored calibration data")
    def test_all_variants_are_valid_and_repeatable(self):
        for name in data.TASKS:
            for variant in (1, 2):
                with self.subTest(task=name, variant=variant):
                    root = data.ROOT / "trial"
                    levels = [data.read(data.path(root, name, c))[0] for c in (0, 1)]
                    code = controls.source(name, variant)
                    result = runner.grade(name, code, levels)
                    self.assertFalse(any(result["errors"]), result["errors"])
                    self.assertEqual(audit.verify(name, levels, result), 2)
                    self.assertEqual(result["plans"], runner.grade(name, code, levels)["plans"])
