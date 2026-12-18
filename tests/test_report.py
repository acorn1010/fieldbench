"""Check diagnostic comparisons separately from the registered score."""

from unittest import TestCase
from unittest.mock import patch

from field.data import TASKS
from report import (
    opportunities,
    pair_order,
    repeatability,
    sensitivity,
    single_attempt,
    single_attempt_indices,
    starter_on_exhaustion,
    subset_index,
    summarize,
    task_mean,
    task_stats,
    variation,
)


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

    def test_workload_variation_compares_different_authors_and_matched_inputs(self):
        a = {"one": [[1, 0], [2, 0], [4, 3]]}
        b = {"one": [[1, 0], [2, 2], [4, 3]]}
        summary = variation(a, b, order=["one"])
        programs, cases = summary["different_programs"], summary["different_inputs"]
        self.assertEqual(programs["count"], 6)
        self.assertEqual(programs["median_factor"], 2)
        self.assertEqual(programs["one_zero"], 2)
        self.assertEqual(programs["both_zero"], 1)
        self.assertEqual(programs["within_margin"], 0)
        self.assertEqual(cases["count"], 6)
        self.assertEqual(cases["positive"], 4)
        self.assertEqual(cases["within_margin"], 4)
        self.assertEqual(cases["one_zero"], 1)
        self.assertEqual(cases["both_zero"], 1)
        with self.assertRaises(ValueError):
            variation({"one": a["one"][:-1]}, b, order=["one"])

    def test_areas_keep_their_weight_when_a_problem_is_removed(self):
        a = sample()
        a["mesh"] = [[256, 256]] * 3
        self.assertAlmostEqual(subset_index(a, skip=["route"]), 2)
        result = sensitivity(a, sample(), {("mesh", i) for i in range(3)})
        self.assertEqual(result["omitted_tasks"], ["mesh"])
        self.assertEqual(result["clean"], 1)
        self.assertAlmostEqual(result["two_new"], 16)

    def test_shorter_run_pairs_both_loads_and_matches_the_same_build_on_each_draw(self):
        primary = {"a": [[4, 1], [1, 4], [1, 0]], "b": [[4, 4], [1, 1], [1, 1]]}
        repeat = {**primary, "a": [[4, 1], [1, 0], [1, 4]]}
        indices = single_attempt_indices(primary, ("a", "b"))
        self.assertEqual(len(indices), 9)
        self.assertAlmostEqual(indices[0], 64**0.25)
        result = single_attempt(primary, repeat, ("a", "b"))
        self.assertEqual(result["count"], 9)
        self.assertEqual(result["primary"]["zeroes"], 3)
        self.assertEqual(result["zero_on_one_draw"], 6)
        self.assertEqual(result["positive_both"], 3)
        self.assertEqual(result["within_margin"], 3)
        self.assertEqual(result["primary"]["p05"], 0)
        self.assertAlmostEqual(result["primary"]["median"], 2**0.5)
        self.assertAlmostEqual(result["primary"]["p95"], 64**0.25)

    def test_two_failed_attempts_do_not_count_as_a_stable_positive_score(self):
        values = {"x": [[0, 0], [0, 0], [1, 4]]}
        changed = {"x": [[0, 0], [0, 0], [1, 9]]}
        result = single_attempt(values, changed, ("x",))
        self.assertEqual(result["primary"]["median"], 0)
        self.assertEqual(result["within_margin"], 0)
        self.assertEqual(result["positive_both"], 1)
        with self.assertRaises(ValueError):
            single_attempt_indices({"x": [[1, 2], [3, 4]]}, ("x",))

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

    def test_reverse_primary_pair_is_not_compared_again(self):
        with patch("report.PAIRS", (("b", "a"),)):
            self.assertEqual(pair_order(["a", "b", "c"]), [("b", "a"), ("a", "c"), ("b", "c")])
        for invalid in [(("a", "b"), ("b", "a")), (("a", "a"),)]:
            with patch("report.PAIRS", invalid), self.assertRaises(ValueError):
                pair_order(["a", "b"])

    def test_relaxed_limit_and_hindsight_are_distinct(self):
        load = {
            "reference": {"input": "abc", "values": [100, 100]},
            "runs": {
                "a": [{"values": [50, None], "gain": 0}, {"values": [100, 50], "gain": 2**0.5}],
                "b": [{"values": [80, 80], "gain": 1.25}],
            },
        }
        spec = {"input": "abc", "limits": [25, 25]}
        result = opportunities("mesh", [load, load], ["a", "b"], [spec, spec])
        self.assertAlmostEqual(result["best_model"], 1.25)
        self.assertAlmostEqual(result["best_program"], 2**0.5)
        self.assertAlmostEqual(result["best_by_case"], 2)
        self.assertAlmostEqual(result["limit"], 4)
        with self.assertRaises(ValueError):
            opportunities("mesh", [load], ["a", "b"], [{**spec, "input": "other"}])
        with self.assertRaises(ValueError):
            opportunities("mesh", [load], ["a", "b"], [{**spec, "limits": [80, 80]}])
        reward = opportunities("same", [load], ["a", "b"], [{**spec, "limits": [201, 201]}])
        self.assertAlmostEqual(reward["limit"], 2)
        self.assertAlmostEqual(reward["best_by_case"], 1)

    def test_optional_starter_covers_only_untimed_budget_failures(self):
        values = sample()
        values["route"][0][1] = 0
        values["rail"][0][1] = 0
        values["reuse"][0][1] = 0
        baseline = {"values": [400, 100]}
        ok = {"selection": "final", "errors": [None, None], "values": [400, 100]}
        budget = {**ok, "errors": [None, "budget"], "values": [100, None]}
        error = {**budget, "errors": [None, "exception"]}
        first = {"reference": baseline, "runs": {"m": [ok] * 3}}
        draw = {
            "workloads": {
                t: [first, {"reference": baseline, "runs": {"m": [trial, ok, ok]}}]
                for t, trial in (("route", budget), ("rail", error), ("reuse", budget))
            }
        }
        result = starter_on_exhaustion(draw, values, "m")
        self.assertEqual(
            result["affected"], [{"task": "route", "load": 1, "build": 0, "cases": 1, "gain": 2}]
        )
        self.assertAlmostEqual(result["index"], ((4 / 3) * (2 / 3) ** 2) ** (1 / 24))
        self.assertEqual(values["route"][0][1], 0)

    def test_author_deadline_counts_zero_without_inventing_a_tiny_program(self):
        stats = {"decisions": 12, "nested_decisions": 20, "max_depth": 3}
        ok = {
            "selection": "final",
            "stats": stats,
            "checked": 1,
            "errors": [None],
            "stops": [False],
            "gain": 1,
        }
        missing = {
            "selection": "missing",
            "stats": dict.fromkeys(stats, 0),
            "checked": 0,
            "errors": ["exception"],
            "stops": [False],
            "gain": 0,
        }
        result = sample()
        result["rail"][2] = [0, 0]
        draw = {
            "workloads": {t: [{"runs": {"m": [ok, ok, missing if t == "rail" else ok]}}] * 2 for t in TASKS}
        }
        row = summarize(draw, result, "m")
        self.assertEqual(row["failed_loads"], 2)
        self.assertEqual(row["failures"], {"author deadline (no submission)": 2})
        self.assertAlmostEqual(row["scores"]["all"], (2 / 3) ** (1 / 12))
        self.assertEqual(row["without_missing"], 1)
        self.assertEqual(row["missing"], [("rail", 2)])
        draw["workloads"]["rail"][0]["runs"]["m"][1] = {**ok, "stats": {**stats, "decisions": 16}}
        self.assertEqual(task_stats(draw, "m", "rail")["decisions"], 14)
