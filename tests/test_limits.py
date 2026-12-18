"""Challenge the relaxed bounds on small problems with known optima."""

from itertools import combinations, permutations
from random import Random
from unittest import TestCase

from field import judge, limits


class Limits(TestCase):
    def test_every_grid_placement(self):
        random = Random(931)
        for count in range(1, 7):
            graph = list(combinations(range(4), 2))
            for _ in range(6):
                edges = [[a, b, random.randint(1, 8)] for a, b in random.sample(graph, count)]
                args = [2, edges]
                best = min(judge.score("mesh", args, list(perm)) for perm in permutations(range(4)))
                self.assertLessEqual(limits.mesh(args), best)
        with self.assertRaises(ValueError):
            limits.mesh([2, [[0, 1, 1], [1, 0, 2]]])

    def test_every_link_subset_with_different_clients(self):
        random = Random(981)
        for n in range(3, 6):
            for count in range(1, n):
                links = [
                    [u, v, random.randint(12, 120), random.randint(1, 21)]
                    for u, v in combinations(range(n), 2)
                ]
                args = [n, links, list(range(1, count + 1)), 4]
                bound = limits.backbone(args)
                valid = 0
                for width in range(1, len(links) + 1):
                    for subset in combinations(range(len(links)), width):
                        try:
                            cost = judge.score("backbone", args, list(subset))
                        except judge.Invalid:
                            continue
                        self.assertGreaterEqual(cost, bound)
                        valid += 1
                self.assertGreater(valid, 0)

    def test_two_independent_routes_are_required(self):
        # Two routes of price 40 each. Losing the short one leaves a delay of 8.
        args = [4, [[0, 1, 20, 1], [1, 3, 20, 2], [0, 2, 20, 4], [2, 3, 20, 4]], [3], 4]
        self.assertEqual(limits.backbone(args), 112)

    def test_rounded_distances_can_break_the_triangle_inequality(self):
        args = [[[0, 0, 0], [1, 1, 1], [2, 2, 4]], 5, 8, 2]
        # The direct rounded distance to (2,2) is 3. Via (1,1) it is 2.
        self.assertEqual(limits.route(args), 20)
        self.assertLessEqual(limits.route(args), judge.score("route", args, [[1, 2]]))

    def test_required_work_and_duplicate_updates(self):
        self.assertEqual(limits.shop([[[[0, 4]], [[0, 7]]], 0]), 11)
        self.assertEqual(limits.recover([[[4, 2, []], [5, 3, [0]]], 2, [50]]), 24)
        self.assertEqual(limits.pages([3, 2, 3, [[0, 1, 1], [1, 2, 0]]]), 35)

    def test_early_credit_and_single_clear_bonus(self):
        self.assertEqual(limits.rail([12000, [[0, 0, 1, 6]], 400, 50]), 24000)
        self.assertEqual(limits.same([[[1, 2, 2], [2, 2, 1]], 4, 4]), 1008)
        self.assertEqual(limits.ideal_units(1), 1)
        self.assertEqual(limits.ideal_units(2), 4)
        self.assertGreater(limits.apple([[1], [], 3, 2]), limits.apple([[1], [], 3, 0]))
