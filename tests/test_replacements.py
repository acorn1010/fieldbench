"""Exhaust small solution spaces and test larger graphs from both external distributions."""

import itertools
from unittest import TestCase

from field import audit, data, judge


class Replacements(TestCase):
    def test_grid_permutations_and_asymmetry(self):
        args = [2, [[0, 1, 5], [1, 2, 3], [2, 0, 1], [3, 1, 3]]]
        values = set()
        for seq in itertools.permutations(range(4)):
            plan = list(seq)
            cost = judge.score("mesh", args, plan)
            self.assertEqual(cost, audit._mesh(args, plan))
            values.add(cost)
        self.assertGreater(len(values), 3)

    def test_cable_subsets(self):
        links = [[u, v, 12 + u, 1 + (u + 2 * v) % 7] for u, v in itertools.combinations(range(5), 2)]
        args = [5, links, [2, 4], 3]
        accepted = 0
        for mask in range(1 << len(links)):
            plan = [i for i in range(len(links)) if (mask >> i) & 1]
            try:
                score = judge.score("backbone", args, plan)
            except judge.Invalid:
                with self.assertRaises(audit.Mismatch):
                    audit._backbone(args, plan)
            else:
                self.assertEqual(score, audit._backbone(args, plan))
                accepted += 1
        self.assertGreater(accepted, 0)
        self.assertLess(accepted, 1 << len(links))

    def test_topologies_are_valid_and_seeded(self):
        for c in (0, 1):
            for task in ("mesh", "backbone"):
                args = data._graph(task, c, 7121)
                self.assertEqual(args, data._graph(task, c, 7121))
                self.assertNotEqual(args, data._graph(task, c, 997))
                if task == "mesh":
                    n, flows = args
                    self.assertTrue(
                        all(0 <= u < n * n and 0 <= v < n * n and u != v and 1 <= d <= 8 for u, v, d in flows)
                    )
                    plan = list(range(n * n))
                else:
                    n, links, clients, _ = args
                    self.assertTrue(
                        all(0 <= a < b < n and 12 <= p <= 120 and 1 <= d <= 21 for a, b, p, d in links)
                    )
                    self.assertEqual(len(set(clients)), (16, 32)[c])
                    self.assertTrue(all(1 <= k < n for k in clients))
                    plan = list(range(len(links)))
                self.assertEqual(judge.score(task, args, plan), audit.COSTS[task](args, plan))
