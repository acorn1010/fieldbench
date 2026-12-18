"""Regression tests for case grading, sealed answers and the practice interface."""

from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from field import data, runner, tasks


class Grade(TestCase):
    def test_working_starter_and_public_task_for_all_programs(self):
        for task in data.TASKS:
            prompt = tasks.public(task)
            self.assertIn(tasks.starter(task), prompt)
            self.assertIn("workLeft()", prompt)
            self.assertIn(str(tasks.BUDGET[task]), prompt)
            self.assertIn("function solve(", prompt)
            self.assertEqual("submit(plan)" in prompt, task not in data.AREAS["speed"])

    def test_brief_uses_the_timer_selected_for_a_study(self):
        for timer, text, unit in (
            ("cycles", "thread cycles", "cycle"),
            ("thread-ns", "thread CPU time in nanoseconds", "CPU time"),
            ("elapsed-ns", "elapsed time in nanoseconds", "elapsed time"),
        ):
            with self.subTest(timer=timer):
                prompt = tasks.public("paths", timer)
                self.assertIn(f"Minimize measured {text}", prompt)
                self.assertIn(f"paired {unit} ratios", prompt)

    def test_restricted_processor_choice_matches_the_record(self):
        with patch.object(runner, "meter", return_value="thread-ns"):
            with patch("os.sched_getaffinity", return_value={9, 4, 5}):
                self.assertEqual(runner.processor(), 4)
            with patch("os.sched_getaffinity", return_value={0, 1, 2}):
                self.assertEqual(runner.processor(), 2)
        with patch.object(runner, "meter", return_value="cycles"):
            self.assertEqual(runner.processor(), tasks.PROCESSOR)

    def test_a_failure_zeroes_one_entire_condition(self):
        levels = [[[[0, 0, 0], [3, 4, 1]], 2, 5, 0], [[[0, 0, 0], [2, 0, 1], [1, 1, 1]], 2, 5, 0]]
        base = runner.grade("route", tasks.starter("route"), levels)
        self.assertEqual(base["gain"], 1)
        self.assertEqual(base["values"][0], 15)
        bad = runner.grade("route", "function solve(){return [[1]]}", levels, ref=base)
        self.assertEqual(bad["gain"], 0)
        self.assertEqual(bad["errors"], [None, "missing customer"])
        self.assertEqual(len(bad["plans"]), 2)

    def test_offset_handles_zero_points(self):
        board = [[1 for _ in range(15)] for _ in range(15)]
        levels = [[board, 32, 4]]
        base = runner.grade("same", tasks.starter("same"), levels)
        trial = runner.grade("same", "function solve(){return []}", levels, ref=base)
        self.assertTrue(isclose(trial["gain"], 1 / (1 + 223**2 + 1000)))

    def test_recover_saved_output_and_count_stops(self):
        levels = [[12000, [], 4, 0]]
        source = "function solve(){submit([]);while(true){}}"
        result = runner.grade("rail", source, levels, limit=3)
        self.assertEqual(result["values"], [12000])
        self.assertEqual(result["stops"], [True])
        self.assertEqual(result["errors"], [None])

    def test_sealed_case_files_are_never_overwritten(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.json"
            data.save(path, [[1, 2]])
            with self.assertRaises(FileExistsError):
                data.save(path, [[2, 3]])
            self.assertEqual(data.read(path), [[1, 2]])
