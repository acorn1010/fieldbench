"""Exercise the public checker with small synthetic reports and single-field edits."""
from itertools import product
from unittest import TestCase, main

if __package__:
    from .check import FAMILIES, verify
else:
    from check import FAMILIES, verify


def result(task, split, model="a", round_number=1, missing=False, depth=8):
    rows, levels = [], []
    for level in range(depth):
        pressure = min(level, 7)
        billed = 2 if level < 8 else 2 * (level - 6)
        fields = dict(starts=1, startupInstructions=1000000, startupPeakBytes=65536,
                      interrupts=0, instructions=1000000, peakBytes=65536, bytes=0, error=None)
        if missing:
            fields = dict(error="missing", quality=0)
            points = 0
        elif task in ("cluster", "lab"):
            fields.update(network=0, experiments=0, cost=2, startupCost=2)
            if task == "cluster":
                fields.update(replies=[0, 5 + pressure, 0, 0, 0], quality=.8)
                points = .8 * 256 / (256 + billed)
            else:
                fields.update(prediction=1, design=.5, quality=.75)
                points = .75 * 128 / (128 + billed)
        elif task == "cache":
            count = (32 + pressure * 4) * (6 + pressure // 2)
            fields.update(requests=count, hits=count // 2, readCost=3 * count,
                          writeCost=count, flushCost=8, ioCost=4 * count,
                          uncachedCost=8 * count, quality=.5)
            points = .5 * count / (count + billed)
        else:
            size = 128 << min(5, level)
            fields.update(size=size, quality=1)
            points = size / (size + billed * {"journal": 5, "billing": 12}.get(task, 1))
        levels.append(points)
        for family, copy in product(sorted(FAMILIES[task]), range(2)):
            row = dict(level=level, family=family, copy=copy, **fields)
            if task == "cluster" and not missing:
                nodes = 3 + 2 * min(level // 2, 2)
                row["starts"] = nodes if family in ("stable", "partition") else (nodes // 2 + 2) * (6 + pressure)
                row["startupInstructions"] *= row["starts"]
            if task == "journal" and not missing:
                row["starts"] = 5 + min(level, 8) if family == "restart" else 4
            rows.append(row)
    return dict(task=task, split=split, model=model, round=round_number, source=None if missing else "a" * 64,
                score=sum(levels), total=8 * depth, complete=0 if missing else 8 * depth, byLevel=levels, rows=rows)


def report(task="cache", missing=False, depth=8):
    return dict(depth=depth, models=["a"], rounds=1, tasks=[task],
                results=[result(task, split, missing=missing, depth=depth) for split in ("primary", "repeat")])


class CheckReport(TestCase):
    def test_all_tasks(self):
        for task in FAMILIES:
            for depth in (1, 8, 24):
                verify(report(task, depth=depth))

    def test_pilot(self):
        results = [result(*args) for args in product(("cluster", "lab"), ("primary", "repeat"),
                                                   ("astra", "opus56"), range(1, 6))]
        pilot = dict(seal="a044d2f5bc7b5015031e1f2cbbd1750b52ad80bbcb606aec912cbef79133ee18",
                     depth=8, results=results)
        verify(pilot)
        with self.assertRaises(ValueError):
            verify(dict(pilot, rounds=4, tasks=["cluster", "lab"], models=["astra", "opus56"],
                        results=[r for r in results if r["round"] <= 4]))
        with self.assertRaises(ValueError):
            verify(dict(pilot, depth=1, results=[
                result(r["task"], r["split"], r["model"], r["round"], depth=1) for r in results
            ]))
        with self.assertRaises(ValueError):
            verify(dict(pilot, results=results[:-1]))
        for entry in results:
            if (entry["model"], entry["task"], entry["round"]) == ("astra", "cluster", 1):
                entry.update(result("cluster", entry["split"], "astra", missing=True))
        with self.assertRaises(ValueError):
            verify(pilot)

    def test_missing(self):
        data = report(missing=True)
        verify(data)
        data["results"][0]["rows"][0]["quality"] = 1
        with self.assertRaises(ValueError):
            verify(data)

    def test_failure_and_partial_ledger_credit(self):
        data = report("cluster")
        entry = data["results"][0]
        failed, partial = entry["rows"][:2]
        failed.update(error="wrong", quality=0, startupCost=70400)
        partial.update(replies=[0, 4, 0, 0, 0], quality=.64)
        entry["byLevel"][0] *= 6.8 / 8
        entry.update(score=sum(entry["byLevel"]), complete=62)
        verify(data)
        entry["complete"] += 1
        with self.assertRaises(ValueError):
            verify(data)

    def test_invalid_model_label(self):
        data = report()
        data["models"] = ["a "]
        for entry in data["results"]:
            entry["model"] = "a "
        with self.assertRaises(ValueError):
            verify(data)

    def test_changed_grid_and_summaries(self):
        for change in (
            lambda d: d.update(rounds=2),
            lambda d: d["results"][0]["rows"][0].update(starts=2),
            lambda d: d.update(models=["a", "a"]),
            lambda d: d.update(tasks=["cache", "cache"]),
            lambda d: d.update(depth=7),
            lambda d: d["results"][0].update(split="repeat"),
            lambda d: d["results"][0].update(source="b" * 64),
            lambda d: d["results"][0].update(score=0),
            lambda d: d["results"][0].update(total=63),
            lambda d: d["results"][0]["byLevel"].reverse(),
            lambda d: d["results"][0]["rows"].pop(),
        ):
            data = report()
            change(data)
            with self.assertRaises(ValueError):
                verify(data)

    def test_changed_world(self):
        for task, changes in {
            "cache": dict(copy=1, level=8, family="unknown", requests=193, hits=193, ioCost=1,
                          flushCost=500, readCost=-1, error="missing", instructions=True, interrupts=4097,
                          startupInstructions=10**11, peakBytes=0, bytes=1, quality=float("nan")),
            "lab": dict(experiments=31, design=1.5, prediction=-1, cost=3, startupCost=3),
            "cluster": dict(replies=[6, 0, 0, 0, 0], network=-1, experiments=1, starts=4),
            "journal": dict(size=64, bytes=2**21, starts=1, quality=0),
        }.items():
            for key, value in changes.items():
                with self.subTest(task=task, key=key), self.assertRaises(ValueError):
                    data = report(task)
                    data["results"][0]["rows"][0][key] = value
                    verify(data)


if __name__ == "__main__":
    main()
