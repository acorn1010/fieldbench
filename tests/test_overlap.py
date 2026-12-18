"""Check what the layout audit treats as a shared structure."""

from unittest import TestCase

from field.overlap import compare, structure


class Overlap(TestCase):
    def test_network_comparison_removes_prices_directions_weights_and_requests(self):
        a = [4, [[0, 1, 3], [0, 2, 5]], [[2, 1]]]
        b = [4, [[2, 0, 6], [1, 0, 7]], [[3, 1]]]
        for task in ("paths", "backbone", "mesh"):
            self.assertEqual(structure(task, a), structure(task, b))
            c = [4, [[1, 2, 6], [1, 0, 7]]]
            self.assertNotEqual(structure(task, a), structure(task, c))

    def test_workflow_keeps_dependencies_without_costs(self):
        a = [[[30, 4, []], [41, 12, [0]]], 8, [87]]
        b = [[[5, 7, []], [3, 6, [0]]], 12, [25]]
        self.assertEqual(structure("recover", a), structure("recover", b))
        b[0][1][-1] = []
        self.assertNotEqual(structure("recover", a), structure("recover", b))

    def test_machine_sequence_counts_even_when_durations_change(self):
        a = [[[[0, 3], [1, 15]]], 0]
        b = [[[[0, 9], [1, 5]]], 1]
        self.assertEqual(structure("shop", a), structure("shop", b))
        b[0][0].reverse()
        self.assertNotEqual(structure("shop", a), structure("shop", b))

    def test_each_matching_case_counts_once_per_column(self):
        rows = compare({"example": [1], "practice": [2, 2], "primary": [1, 1, 2, 2], "repeat": [1, 1, 1, 3]})
        self.assertEqual(rows["primary"]["match_practice"], 2)
        self.assertEqual(rows["repeat"]["distinct"], 2)
        self.assertEqual(rows["repeat"]["match_primary"], 3)
        self.assertEqual(rows["repeat"]["match_example"], 3)
