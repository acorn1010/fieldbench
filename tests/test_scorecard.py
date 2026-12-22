"""Check chart labels, task data and safe replacement of the published numbers."""

import json
from math import comb
from pathlib import Path
from unittest import TestCase

from field.data import AREAS, TASKS, read
from scorecard import MARKER, TEMPLATE, payload, render
from verify import verify


def row(value, missing=()):
    return {
        "scores": {k: value for k in ("all", *AREAS)},
        "tasks": {t: value for t in TASKS},
        "loads": {t: [value, value] for t in TASKS},
        "missing": missing,
    }


class Scorecard(TestCase):
    def test_only_the_payload_changes_and_cannot_end_the_script(self):
        template = "first" + MARKER + "{}" + "</script>last"
        content = {"test": "</script><strong>example</strong>"}
        page = render(template, content)
        self.assertEqual(page.count("</script>"), 1)
        self.assertEqual(json.loads(page.split(MARKER)[1].split("</script>")[0]), content)
        self.assertEqual(render(page, {}), template)
        with self.assertRaises(ValueError):
            render(template * 2, content)
        with self.assertRaises(ValueError):
            render(MARKER, content)

    def test_one_model_can_make_a_chart_without_the_study_labels(self):
        study = {"models": {"sol": {"model": "example"}}, "meter": "thread-ns"}
        primary = {"index": {"sol": row(2, [["shop", 1]]), "control": row(1)}, "comparisons": []}
        repeat = {"index": {"sol": row(3), "control": row(1)}}
        page = payload({"primary": primary, "repeat": repeat}, study)
        self.assertEqual(page["grades"]["all"]["scores"]["sol"], [2, 3])
        self.assertEqual(page["labels"]["sol"], "sol")
        self.assertIn("thread CPU", page["grades"]["speed"]["note"])
        self.assertIn("Missing submissions by sol", page["grades"]["shop"]["note"])
        self.assertNotIn("Missing", page["grades"]["rail"]["note"])
        self.assertFalse(page["pairs"])

    def test_published_chart_has_the_study_models_and_all_views(self):
        template = TEMPLATE.read_text(encoding="utf-8")
        content = json.loads(template.split(MARKER)[1].split("</script>")[0])
        self.assertEqual(render(template, content), template)
        original = read(Path("results/study-lock.json"))
        manifest = Path("results/additions.json")
        models = set(original["models"]) | (set(read(manifest)) if manifest.exists() else set())
        self.assertEqual(set(content["models"]), models)
        self.assertEqual(set(content["grades"]), {"all", *AREAS, *TASKS})
        self.assertEqual(len(content["pairs"]), comb(len(models), 2))
        self.assertEqual(sum(p["intervals"]["all"]["level"] == "97.5%" for p in content["pairs"]), 2)
        scores = verify(Path("results"))
        for i, split in enumerate(("primary", "repeat")):
            for tag, row in scores[split].items():
                for area, value in row.items():
                    self.assertAlmostEqual(content["grades"][area]["scores"][tag][i], float(value), places=12)
