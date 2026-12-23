"""Rebuild the pilot scores from measured traces and resample independent authoring attempts."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
from statistics import fmean, median, quantiles

HERE = Path(__file__).parent
TASKS = ("lookup", "pages", "billing", "journal")
MODELS = ("astra", "opus56")
ROUNDS = range(1, 6)
DRAWS = 20_000


def shifted_mean(values):
    """Keep zero scores and give equal weight to each value."""
    return math.expm1(fmean(math.log1p(v) for v in values))


def verify_attempt(entry, sizes=(128, 512, 2048), copies=2):
    """Check all groups of measurements and rebuild the score without calling the judge."""
    groups = defaultdict(list)
    for row in entry["rows"]:
        groups[row["family"], row["size"]].append(row)
    assert len({family for family, _ in groups}) == 4
    assert Counter(size for _, size in groups) == {size: 4 for size in sizes}
    cells = {}
    for (family, size), pair in groups.items():
        assert len(pair) == copies
        units = sum(size for row in pair if not row["error"])
        cost = sum(8193 if row["error"] else 1 + row["work"] + row["bytes"] / 256 for row in pair)
        cells[f"{family}/{size}"] = dict(units=units, cost=cost)
    assert cells == entry["cells"]
    assert sum(row["error"] is None for row in entry["rows"]) == entry["correct"]
    score = shifted_mean(cell["units"] / cell["cost"] for cell in cells.values())
    assert math.isclose(score, entry["score"])
    return score


def aggregate(samples, tasks=TASKS, rounds=ROUNDS):
    """Average attempts before combining assignments."""
    return shifted_mean(fmean(samples[t][r] for r in rounds) for t in tasks)


def compare(split, results, untimed):
    """Resample attempts within each model and task, holding workloads and tasks fixed."""
    print(split)
    samples = {}
    for model in MODELS:
        data = results[model]
        scores = {task: {} for task in TASKS}
        assert len(data["results"]) == 20
        for entry in data["results"]:
            scores[entry["task"]][entry["round"]] = verify_attempt(entry)
        for task, group in scores.items():
            assert set(group) == set(ROUNDS)
            assert math.isclose(fmean(group.values()), data["tasks"][task])
            correct = sum(x["correct"] for x in data["results"] if x["task"] == task)
            print(model, task, f"{fmean(group.values()):.3f}", f"{correct}/120",
                  [round(x, 2) for x in group.values()])
        assert math.isclose(aggregate(scores), data["score"])
        print(model, "overall", aggregate(scores), "untimed from start", aggregate(scores, rounds=untimed))
        samples[model] = scores
    a, b = (samples[m] for m in MODELS)
    print("Astra / Opus", aggregate(a) / aggregate(b))
    print("Excluding each assignment")
    for omitted in TASKS:
        keep = [task for task in TASKS if task != omitted]
        print(omitted, aggregate(a, keep) / aggregate(b, keep))
    rng = random.Random(20261222)

    def resample(scores):
        return shifted_mean(fmean(rng.choices(list(group.values()), k=5)) for group in scores.values())

    ratios = [resample(a) / resample(b) for _ in range(DRAWS)]
    bounds = quantiles(ratios, n=40, method="inclusive")
    print("95% bootstrap interval", bounds[0], bounds[-1])
    print("Opus lead in percent", 100 * (1 / bounds[-1] - 1), 100 * (1 / bounds[0] - 1))


def check_stress(seal):
    """Check the separate public stress sample without including it in either score."""
    data = json.loads((HERE / "stress.json").read_text())
    assert data["seal"] == seal
    entries = {x["path"]: x for x in data["results"]}
    assert len(data["results"]) == len(entries) == 40
    print("Public stress sample, outside the score")
    for model in MODELS:
        for task in TASKS:
            attempts = [entries[f"{model}/{r}/{task}"] for r in ROUNDS]
            scores = [verify_attempt(x, (4096,), 1) for x in attempts]
            rows = [row for x in attempts for row in x["rows"]]
            print(model, task, fmean(scores), "correct", sum(x["correct"] for x in attempts),
                  "one interrupt", sum(row["work"] == 1 for row in rows))


def main():
    """Confirm the same sources were used for both draws and print the comparison."""
    sessions = json.loads((HERE / "sessions.json").read_text())
    data = json.loads((HERE / "measurements.json").read_text())
    assert data["commitment"] == "446ea7725a9b487f89655698ebab263f1816a9290184c278d710b4b2c5d932ed"
    assert data["seal"] == "7261759b73ccf442ed8db859763f619dba9ac87901f8ca2a5808731bb7d0bde1"
    assert data["rounds"] == 5
    expected = {(m, t, r) for m in MODELS for t in TASKS for r in ROUNDS}
    assert len(sessions) == len(expected)
    assert {(s["model"], s["task"], s["round"]) for s in sessions} == expected
    untimed = sorted(set(ROUNDS) - {s["round"] for s in sessions if s["sawOriginalLimit"]})
    assert all(s["sawOriginalLimit"] == (s["round"] <= 3) for s in sessions)
    assert all(s["practice"] in range(3) and s["selection"] == "submit" for s in sessions)
    print("Fully untimed rounds", untimed)
    for model in MODELS:
        entries = [s for s in sessions if s["model"] == model]
        print(model, "median seconds", median(s["seconds"] for s in entries),
              "practice checks", sum(s["practice"] for s in entries))

        def sources(split):
            return {(x["task"], x["round"]): x["source"] for x in data[split][model]["results"]}

        assert sources("primary") == sources("repeat")
    for split in ("primary", "repeat"):
        compare(split, data[split], untimed)
    check_stress(data["seal"])


if __name__ == "__main__":
    main()
