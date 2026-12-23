"""Recompute ladder reports from trace measurements without access to the private programs."""
import json
from math import expm1, isclose, log1p
from pathlib import Path
from statistics import fmean
import sys

FAMILIES = {
    "lookup": {"aliases", "popular", "ties", "pipeline"},
    "pages": {"deep", "deleted", "shifting", "ties"},
    "billing": {"boundary", "refund", "collisions", "storm"},
    "journal": {"rollback", "expiry", "replicas", "restart"},
}
FAILURE = 70_400


def level_cost(pair, name, size):
    """Check pair totals, charging failed traces even if they exited early."""
    rows = pair["rows"]
    assert len(rows) == 2
    costs, starts = [], []
    for row in rows:
        assert row["size"] == size and row["family"] == name
        if row["error"] is not None:
            costs.append(FAILURE)
            starts.append(FAILURE)
            continue
        assert row["starts"] >= 1 and 0 <= row["bytes"] <= 2**20
        assert 0 < row["instructions"] + row["startupInstructions"] <= 65_536_000_000
        assert 0 < row["peakBytes"] <= 48 * 2**20 and 0 <= row["startupPeakBytes"] <= 48 * 2**20
        assert row["instructions"] > 0 and row["startupInstructions"] > 0
        costs.append(row["instructions"] / 1e6 + row["peakBytes"] / 65536 + row["bytes"] / 256)
        starts.append(row["startupInstructions"] / row["starts"] / 1e6 + row["startupPeakBytes"] / 65536)
    correct = sum(r["error"] is None for r in rows)
    assert pair["correct"] == correct and isclose(pair["startupCost"], fmean(starts))
    assert pair["cells"] == {f"{name}/{size}": {"units": correct * size, "cost": sum(costs)}}
    rate = correct * size / sum(costs)
    assert isclose(rate, pair["score"])
    return rate


def attempt(entry):
    """Check the advancing weights and reject early stops and surplus levels."""
    if entry.get("missing"):
        assert entry["score"] == 0
        return 0
    assert entry["families"].keys() == FAMILIES[entry["task"]]
    scores, starts = [], []
    for name, family in entry["families"].items():
        weight, score = 1, 0
        for level, pair in enumerate(family["levels"]):
            target = 0.5 * 2**level
            assert weight >= 0.001 and pair["target"] == target
            rate = level_cost(pair, name, 128 * 2**min(level, 5))
            weight *= min(1, rate / target)
            assert isclose(weight, pair["weight"])
            score += weight
        assert weight < 0.001 and isclose(score, family["score"])
        starts.append(family["levels"][0]["startupCost"])
        scores.append(score)
    assert isclose(entry["startupCost"], fmean(starts))
    assert isclose(entry["score"], fmean(scores))
    return fmean(scores)


def verify(path, mode="ladder", tasks=FAMILIES, check=attempt, headline=None):
    """Verify arithmetic and matching submissions across both draws."""
    if not __debug__:
        raise SystemExit("Enable Python assertions to check measurements")
    data = json.loads(path.read_text())
    assert data["mode"] == mode and data["primary"]
    assert data["primary"].keys() == data["repeat"].keys()
    expected = {(t, i + 1) for t in tasks for i in range(data["rounds"])}
    for name in data["primary"]:
        sources = None
        for split in ("primary", "repeat"):
            group = data[split][name]
            entries = group["results"]
            fingerprints = {(x["task"], x["round"]): (x["source"], x.get("missing", False)) for x in entries}
            assert len(entries) == len(expected) and fingerprints.keys() == expected
            assert sources is None or sources == fingerprints
            sources = fingerprints
            scores = {t: fmean(check(x) for x in entries if x["task"] == t) for t in tasks}
            assert all(isclose(v, group["tasks"][t]) for t, v in scores.items())
            score = expm1(fmean(log1p(v) for v in scores.values()))
            assert isclose(score, group["score"])
            if any(x.get("missing") for x in entries):
                assert group["startupCost"] is None
            else:
                assert isclose(group["startupCost"], fmean(x["startupCost"] for x in entries))
            metrics = headline(data, group) if headline else ()
            print(split, name, round(score, 5), *metrics)


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
