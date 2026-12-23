"""Summarize the two frozen draws and check how much the five programs matter."""
from collections import Counter
import json
from math import sqrt
from pathlib import Path
from random import Random
from statistics import fmean

HERE = Path(__file__).resolve().parent
TASKS = ("cluster", "lab")
MODELS = ("astra", "opus56")
SAMPLES = 20_000


def combined(cluster, lab):
    """Give the two assignments equal weight after adding one to each score."""
    return sqrt((1 + cluster) * (1 + lab)) - 1


def intervals(scores):
    """Resample programs independently within each model and task, holding worlds fixed."""
    rng = Random(12983)
    differences = {key: [] for key in (*TASKS, "overall")}
    for _ in range(SAMPLES):
        draw = {}
        for model in MODELS:
            values = {task: fmean(rng.choices(scores[model][task], k=5)) for task in TASKS}
            values["overall"] = combined(**values)
            draw[model] = values
        for key, values in differences.items():
            values.append(draw["astra"][key] - draw["opus56"][key])
    for key, values in differences.items():
        values.sort()
        print(key, "Astra minus Opus", round(values[SAMPLES // 40], 5), round(values[-SAMPLES // 40 - 1], 5))


def summarize(group):
    """Show every program and count missed replies separately from invalid worlds."""
    scores = {}
    for task in TASKS:
        programs = sorted((p for p in group["results"] if p["task"] == task), key=lambda p: p["round"])
        assert [p["round"] for p in programs] == [1, 2, 3, 4, 5]
        scores[task] = [p["score"] for p in programs]
        print(task, round(fmean(scores[task]), 6), "rounds", *[round(x, 5) for x in scores[task]])
        for family in programs[0]["families"]:
            runs = [p["families"][family] for p in programs]
            outcomes = Counter()
            for run in runs:
                for level, pair in enumerate(run["levels"]):
                    for row in pair["rows"]:
                        outcome = row["error"] or "ok"
                        if task == "cluster" and not row["error"] and sum(row["replies"]) < 5 + min(level, 7):
                            outcome = "omission"
                        outcomes[outcome] += 1
            print(family, round(fmean(r["score"] for r in runs), 5), dict(outcomes))
    lab = fmean(scores["lab"][:-1])
    print("Without lab round five", round(lab, 6), "overall", round(combined(fmean(scores["cluster"]), lab), 6))
    return scores


def matched_ledger(report, model):
    """Compare only the common levels, with both draws kept in the count."""
    completed, resources = [], []
    for split in ("primary", "repeat"):
        for program in report[split][model]["results"]:
            if program["task"] != "cluster":
                continue
            for family in program["families"].values():
                assert len(family["levels"]) >= 7
                for level, pair in enumerate(family["levels"][:7]):
                    for row in pair["rows"]:
                        ok = row["error"] is None and sum(row["replies"]) == 5 + level
                        completed.append(ok)
                        if level < 5:
                            assert ok
                            resources.append(row)
    print(model, "completed", sum(completed), "of", len(completed))
    print("Levels 0 to 4", {k: fmean(row[k] for row in resources) for k in ("cost", "network", "bytes")})


def retries():
    """Compare the same ledger worlds with only the rejected retry payloads changed."""
    data = json.loads((HERE / "retries.json").read_text())
    reference = [(r["family"], r["level"], r["copy"], r["changed"]) for r in data["control"]]
    assert len(reference) == 16 and sum(x[-1] for x in reference) == 171
    for name, rows in data.items():
        assert [(r["family"], r["level"], r["copy"], r["changed"]) for r in rows] == reference
        print(name, dict(Counter((r["original"], r["varied"]) for r in rows)))


if __name__ == "__main__":
    report = json.loads((HERE / "measurements.json").read_text())
    for split in ("primary", "repeat"):
        scores = {}
        for model in MODELS:
            group = report[split][model]
            print(split, model, "overall", round(group["score"], 6))
            scores[model] = summarize(group)
        intervals(scores)
    for name in MODELS:
        matched_ledger(report, name)
    retries()
