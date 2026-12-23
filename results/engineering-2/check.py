"""Verify the frozen pilot rescore and test how the cost weights affect its ranking."""
from collections import defaultdict
import json
import math
from pathlib import Path
from random import Random
from statistics import fmean, quantiles

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "engineering-1"
TASKS = ("lookup", "pages", "billing", "journal")
MODELS = ("astra", "opus56")
ROUNDS = range(1, 6)


def shifted(values):
    """Match the judge's equal weighting of tasks and incident groups."""
    return math.expm1(fmean(math.log1p(v) for v in values))


def attempt(entry, previous, heap=1, storage=1, setup=0):
    """Rebuild a trace group from raw counts, optionally changing its resource weights."""
    groups = defaultdict(list)
    for row, old in zip(entry["rows"], previous["rows"], strict=True):
        assert all(row[k] == old[k] for k in ("size", "family", "error", "bytes"))
        if heap == storage == 1 and setup == 0:
            assert row["interrupts"] == old["work"]
        assert 0 < row["instructions"] <= 65_536_000_000
        assert 0 < row["peakBytes"] <= 48 * 2**20
        assert 0 <= row["bytes"] <= 2**20
        groups[f'{row["family"]}/{row["size"]}'].append(row)
    assert groups.keys() == previous["cells"].keys()
    cells = {}
    for label, rows in groups.items():
        units = sum(r["size"] for r in rows if not r["error"])
        cost = sum(
            70_400 if r["error"] else
            setup + r["instructions"] / 1e6 + heap * r["peakBytes"] / 65536 + storage * r["bytes"] / 256
            for r in rows
        )
        cells[label] = dict(units=units, cost=cost)
    score = shifted(x["units"] / x["cost"] for x in cells.values())
    if heap == storage == 1 and setup == 0:
        assert entry["cells"] == cells
        assert entry["correct"] == sum(r["error"] is None for r in entry["rows"])
        assert math.isclose(entry["score"], score)
    return score


def aggregate(scores, rounds=ROUNDS, tasks=TASKS):
    """Average attempts for each assignment before combining them."""
    return shifted(fmean(scores[t, r] for r in rounds) for t in tasks)


def compare(current, previous, untimed):
    """Check the original source fingerprints and vary the scoring assumptions."""
    expected = {(t, r) for t in TASKS for r in ROUNDS}
    samples = {}
    for model in MODELS:
        group = current[model]
        prior = {(x["task"], x["round"]): x for x in previous[model]["results"]}
        entries = {(x["task"], x["round"]): x for x in group["results"]}
        assert entries.keys() == prior.keys() == expected
        assert len(entries) == len(group["results"])
        assert all(entry["source"] == prior[key]["source"] for key, entry in entries.items())
        assert all(len(entry["rows"]) == 24 for entry in entries.values())
        scores = {key: attempt(entry, prior[key]) for key, entry in entries.items()}
        samples[model] = scores
        for task in TASKS:
            values = [scores[task, r] for r in ROUNDS]
            assert math.isclose(fmean(values), group["tasks"][task])
            rows = [r for key, entry in entries.items() if key[0] == task for r in entry["rows"]]
            print(model, task, f"{fmean(values):.4f}", [round(x, 4) for x in values],
                  "mean instructions", fmean(r["instructions"] for r in rows),
                  "mean interrupts", fmean(r["interrupts"] for r in rows))
        assert math.isclose(aggregate(scores), group["score"])
        print(model, "overall", aggregate(scores), "untimed", aggregate(scores, untimed),
              "correct", sum(x["correct"] for x in entries.values()))
    a, b = (samples[m] for m in MODELS)
    print("Astra / Opus", aggregate(a) / aggregate(b), "untimed", aggregate(a, untimed) / aggregate(b, untimed))
    for task in TASKS:
        keep = [t for t in TASKS if t != task]
        print("Without", task, aggregate(a, tasks=keep) / aggregate(b, tasks=keep))

    rng = Random(20261222)

    def sample(scores):
        return shifted(fmean(rng.choices([scores[t, r] for r in ROUNDS], k=5)) for t in TASKS)

    ratios = [sample(a) / sample(b) for _ in range(20_000)]
    bounds = quantiles(ratios, n=40, method="inclusive")
    print("Astra / Opus 95% interval", bounds[0], bounds[-1])
    for heap, storage, setup in [
        (0, 0, 0), (0, 1, 0), (1, 0, 0), (0.5, 1, 0), (2, 1, 0),
        (1, 0.5, 0), (1, 2, 0), (0, 1, 1),
    ]:
        totals = []
        for model in MODELS:
            scores = {(x["task"], x["round"]): attempt(x, x, heap, storage, setup) for x in current[model]["results"]}
            totals.append(aggregate(scores))
        print("heap", heap, "storage", storage, "setup", setup, "Astra / Opus", totals[0] / totals[1])


def main():
    """Verify both hidden draws and the separate public stress check."""
    previous = json.loads((ORIGINAL / "measurements.json").read_text())
    current = json.loads((HERE / "measurements.json").read_text())
    assert all(current[k] == previous[k] for k in ("commitment", "seal", "rounds"))
    assert current["meterProtocol"] == "a98bd7e2513a9573d83e5532bb6be11e07a3fd9bd000593b4c3563f82312bc0b"
    assert current["seal"] == "7261759b73ccf442ed8db859763f619dba9ac87901f8ca2a5808731bb7d0bde1"
    sessions = json.loads((ORIGINAL / "sessions.json").read_text())
    untimed = sorted(set(ROUNDS) - {s["round"] for s in sessions if s["sawOriginalLimit"]})
    assert untimed == [4, 5]
    for split in ("primary", "repeat"):
        print(split)
        compare(current[split], previous[split], untimed)
    stress = json.loads((HERE / "stress.json").read_text())
    original = json.loads((ORIGINAL / "stress.json").read_text())
    assert stress["seal"] == original["seal"] == current["seal"]
    assert len(stress["results"]) == 40
    for entry, old in zip(stress["results"], original["results"], strict=True):
        assert entry["path"] == old["path"] and len(entry["rows"]) == 4
        attempt(entry, old)
    print("Correct at size 4096", sum(x["correct"] for x in stress["results"]))
    for task in TASKS:
        for model in MODELS:
            entries = [x for x in stress["results"] if x["path"].split("/")[::2] == [model, task]]
            print(model, task, "distinct scores at size 4096", len({x["score"] for x in entries}))


if __name__ == "__main__":
    main()
