"""Rebuild request and startup scores from the original pilot programs, with no model access."""
from collections import defaultdict
import json
from math import expm1, isclose, log1p
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
TASKS = ["lookup", "pages", "billing", "journal"]


def combine(values):
    """Use the same shifted mean for trace groups and assignments."""
    return expm1(fmean(log1p(v) for v in values))


def verify(group, old):
    """Match every submitted tree and check both phases of every successful trace."""
    samples = defaultdict(list)
    starts = []
    prior = {(e["task"], e["round"]): e for e in old["results"]}
    assert len(group["results"]) == len(prior) == 20
    for entry in group["results"]:
        task, number = entry["task"], entry["round"]
        original = prior.pop((task, number))
        assert entry["source"] == original["source"]
        assert entry["correct"] == len(entry["rows"]) == 24
        costs = defaultdict(float)
        units = defaultdict(int)
        startup = []
        for row, baseline in zip(entry["rows"], original["rows"], strict=True):
            assert all(row[k] == baseline[k] for k in ("family", "size", "bytes", "error"))
            assert row["error"] is None
            assert row["starts"] == (1 if task != "journal" else 2 if row["family"] == "session" else 5)
            assert all(row[k] > 0 for k in ("instructions", "peakBytes", "startupInstructions", "startupPeakBytes"))
            key = f'{row["family"]}/{row["size"]}'
            units[key] += row["size"]
            costs[key] += row["instructions"] / 1e6 + row["peakBytes"] / 65536 + row["bytes"] / 256
            startup.append(row["startupInstructions"] / row["starts"] / 1e6 + row["startupPeakBytes"] / 65536)
        assert entry["cells"] == {k: dict(cost=costs[k], units=v) for k, v in units.items()}
        score = combine(units[k] / costs[k] for k in units)
        assert isclose(score, entry["score"]) and isclose(fmean(startup), entry["startupCost"])
        samples[task].append((number, score))
        starts.extend(startup)
    averages = {k: fmean(x for _, x in samples[k]) for k in TASKS}
    for key, value in averages.items():
        assert isclose(value, group["tasks"][key])
    assert isclose(fmean(starts), group["startupCost"])
    score = combine(averages.values())
    assert isclose(score, group["score"])
    untimed = combine(fmean(x for i, x in samples[k] if i >= 4) for k in TASKS)
    print(averages, "score", score, "startup", fmean(starts), "fully untimed", untimed)
    return score


def main():
    """Check the study, both draws and all 40 original program digests."""
    data = json.loads((HERE / "measurements.json").read_text())
    old = json.loads((HERE.parent / "engineering-1/measurements.json").read_text())
    assert data["meterProtocol"] == "906f7d3a5191f6eb4301b3ae07d1dc85b4a6d57bce3180a46113f5ee0e195af5"
    assert all(data[k] == old[k] for k in ("seal", "commitment", "rounds"))
    for split in ("primary", "repeat"):
        a, b = (verify(data[split][m], old[split][m]) for m in ("astra", "opus56"))
        print(split, "Astra / Opus", a / b)


if __name__ == "__main__":
    main()
