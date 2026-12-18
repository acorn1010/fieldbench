"""Check that the public record binds a trial to one code hash and excludes hidden outputs."""

from unittest import TestCase

from field import evaluate, runner


class Trial(TestCase):
    def test_public_trial_keeps_failures_but_no_input_or_plan(self):
        rows = runner.grade(
            "rail",
            "function solve(cash){return cash===17000 ? [] : [[1,99,0]]}",
            [[17000, [], 4, 0], [18000, [], 4, 0]],
        )
        result = evaluate.project(rows)
        self.assertEqual(result["gain"], 0)
        self.assertEqual(result["errors"], [None, "action"])
        self.assertNotIn("plans", result)
        self.assertEqual(len(result["plan_hash"]), 64)

    def test_unreproducible_attempt_fails_validation(self):
        obj = runner.grade("rail", "function solve(){return []}", [[17000, [], 4, 0]])
        evaluate.same_output(obj, {**obj, "clock": 100})
        with self.assertRaises(RuntimeError):
            evaluate.same_output(obj, {**obj, "work": [999]})
        with self.assertRaises(RuntimeError):
            evaluate.same_output(obj, {**obj, "plans": [[-1]]})
