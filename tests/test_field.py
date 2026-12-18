"""Test all twelve public contracts and nontrivial controls before starting the pilot."""

import copy
import unittest

from field import data, judge


class Contracts(unittest.TestCase):
    def test_every_problem_has_two_distinct_conditions(self):
        self.assertEqual(len(data.AREAS), 4)
        self.assertEqual(len(data.TASKS), 12)
        self.assertTrue(all(len(v) == 3 for v in data.AREAS.values()))
        self.assertEqual(len(set(data.TASKS)), 12)
        self.assertEqual(len(data.NAMES), 12)

    def test_distance_and_network_answers(self):
        self.assertEqual(judge.expected("reuse", [[0, 1, 0, 0, 2, 1, 2]]), [-1, -1, 1, 0, -1, 2, 1])
        network = [5, [[0, 1, 5], [1, 2, 8], [2, 0, 2], [3, 4, 21]], [[0, 2], [1, 0], [0, 4], [3, 4]]]
        self.assertEqual(judge.expected("paths", network), [5, 5, 0, 21])
        report = [[[1, 1, 3, 4], [1, 1, 2, 1], [2, 2, 5, 6]], [[1, 1, 3, 4], [5, 6, 5, 6], [0, 0, 0, 0]]]
        self.assertEqual(judge.expected("areas", report), [13, 7, 0])
        self.assertEqual(
            judge.expected("areas", [[[1, 7, 1, 9], [1, 2, 1, 12]], [[1, 2, 1, 3], [1, 5, 1, 7]]]), [10, 2]
        )
        with self.assertRaises(judge.Invalid):
            judge.score("reuse", [[0, 0]], [-1, False])

    def test_euclidean_tours_exact_and_legal(self):
        args = [[[0, 0, 0], [3, 0, 1], [3, 4, 1]], 2, 7, 2]
        self.assertEqual(judge.score("route", args, [[1, 2]]), 12 + 7 + 24)
        self.assertEqual(judge.score("route", args, [[1], [2]]), 16 + 14 + 20)
        for bad in [[], [[1], [2], [2]], [[0, 1, 2]], [[1], [2], []], [[True, 2]], [1, 2]]:
            with self.subTest(bad=bad), self.assertRaises(judge.Invalid):
                judge.score("route", args, bad)
        with self.assertRaises(judge.Invalid):
            judge.score("route", [args[0], 1, 7, 2], [[2, 1]])

    def test_job_sequence_precedence_and_repeat(self):
        jobs = [[[0, 5], [1, 7]], [[1, 6], [0, 4]]]
        self.assertEqual(judge.score("shop", [jobs, 0], [0, 1, 0, 1]), 13)
        self.assertEqual(judge.score("shop", [jobs, 0], [0, 0, 1, 1]), 22)
        self.assertEqual(judge.score("shop", [jobs, 1], [0, 1, 0, 1]), 2 * 13 + 13 + 10)
        for bad in [[0, 1], [0, 0, 0, 1], [0, 0, 2, 3]]:
            with self.assertRaises(judge.Invalid):
                judge.score("shop", [jobs, 0], bad)

    def test_horizontal_first_and_reversed_traffic(self):
        cells = [0, 1, 2, 3]
        # The two opposite demands on the top edge combine. The third uses the right column.
        args = [2, [[0, 3, 2], [1, 0, 3], [3, 1, 1]]]
        self.assertEqual(judge.score("mesh", args, cells), 5 * 9 + 3 * 7)
        for bad in [cells[:-1], [0, 0, 2, 3], [-1, 0, 1, 2], [True, 0, 2, 3], [2, 3, 4, 5]]:
            with self.assertRaises(judge.Invalid):
                judge.score("mesh", args, bad)

    def test_worst_failure_is_per_client(self):
        # Losing either spoke delays a different client. Adding the two worst delays matters.
        args = [4, [[0, 1, 12, 1], [0, 2, 12, 1], [1, 2, 12, 2], [2, 3, 12, 5]], [1, 2], 4]
        self.assertEqual(judge.score("backbone", args, [0, 1, 2]), 36 + 4 * (3 + 3))
        self.assertEqual(judge.score("backbone", args, [0, 1, 2, 3]), 48 + 4 * (3 + 3))
        for bad in [[], [2, 3], [0, 1], [0, 1, 2, 2], [0, 1, -1], [0, True, 2], [0, 1, 2, 4]]:
            with self.assertRaises(judge.Invalid):
                judge.score("backbone", args, bad)

    def test_checkpoint_survives_only_after_commit(self):
        # With one worker two tasks cost 10+2 ms and 4+1 ms.
        tasks = [[10, 2, []], [4, 1, [0]]]
        order = [[0, 1], [1, 0]]
        self.assertEqual(judge.recover(tasks, 1, order, 11), 28)
        self.assertEqual(judge.recover(tasks, 1, order, 12), 17)
        self.assertEqual(judge.recover(tasks, 1, order, 16), 21)
        self.assertEqual(judge.recover(tasks, 1, [[0, 0], [1, 1]], 13), 28)
        with self.assertRaises(judge.Invalid):
            judge.score("recover", [tasks, 1, [40, 78]], [[0, 1], [0, 0]])

    def test_log_compaction_cold_read_and_stale_data(self):
        # Two keys per page. Restoring an obsolete version must fail.
        args = [4, 2, 3, [[1, 1, 2], [0, 1], [2, 3]]]
        first = [[[1, 2], [2, 1]], [[0, 1], [1, 3]], [[2, 2], [3, 1]]]
        self.assertEqual(judge.score("log", args, first), 36)
        self.assertEqual(judge.score("log", [4, 2, 2, args[-1]], first), 36)
        for bad in [
            first[:-1],
            [first[0], [[0, 1], [1, 1]], first[2]],
            [[], *first[1:]],
            [first[0], [[1, 3], [0, 1], [0, 1]], first[2]],
        ]:
            with self.assertRaises(judge.Invalid):
                judge.score("log", args, bad)
        with self.assertRaises(judge.Invalid):
            judge.score("log", [4, 2, 2, [[0, 1], [2], [3]]], [[[0, 1], [1, 1]], [[2, 1]], [[3, 1]]])

    def test_games_use_actual_history_and_new_rules(self):
        board = [[2] * 15 for _ in range(15)]
        original = copy.deepcopy(board)
        self.assertEqual(judge.score("same", [board, 40, 0], [[0, 0]]), 223**2 + 1000)
        self.assertEqual(judge.score("same", [board, 32, 1], [[0, 0]]), 2 * 223**2 + 1000)
        self.assertEqual(board, original)
        self.assertEqual(judge.score("rail", [12000, [[0, 0, 0, 5]], 5, 0], [[0, 0, 2], [0, 0, 3]]), 2020)
        self.assertEqual(judge.score("rail", [12000, [], 5, 2], []), 24000)
        args = [[1] * 10, [[1] * 10 for _ in range(4)], 4, 0]
        self.assertEqual(judge.apple_assets(args, [[0, 0]]), 4)
        self.assertEqual(judge.score("apple", args, [[0, 0]]), 200000)
        for name, inp, moves in [
            ("same", [board, 40, 0], [[0, 1], [0, 2]]),
            ("rail", [10000, [], 10, 0], [[0, 1, 1], [0, 1, 1]]),
            ("apple", args, [[0, 0], [0, 0]]),
        ]:
            with self.assertRaises(judge.Invalid):
                judge.score(name, inp, moves)
