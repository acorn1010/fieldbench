"""Rebuild both scores from published resource counts and per-world outcomes."""
from math import isclose
from pathlib import Path
from statistics import fmean
import sys

from check_ladder import verify

SUITES = {
    "cluster": {"stable", "partition", "churn", "storm"},
    "lab": {"linear", "coupled", "switches", "cascade"},
}
PILOT_PROTOCOL = "a4c17549c7d73921f086b65009668d4f578153bbc1a6adc45dce5b93ba526126"
RELIABILITY_LEVELS = 8


def credit(task, level, row, budget):
    """Check limits, startup accounting and the credit for one world."""
    for key in ("instructions", "peakBytes", "bytes", "network", "experiments",
                "starts", "interrupts", "startupInstructions", "startupPeakBytes"):
        assert type(row[key]) is int and row[key] >= 0
    cost = (row["instructions"] / 1e6 + row["peakBytes"] / 65536 +
            row["bytes"] / 256 + row["network"] / 1024 + row["experiments"])
    assert isclose(cost, row["cost"])
    if row["error"] is not None:
        assert row["quality"] == 0 and row["startupCost"] == 70400
        return 0
    assert row["starts"] and row["instructions"] and row["startupInstructions"]
    assert row["instructions"] + row["startupInstructions"] <= 65536 * 10**6
    assert row["interrupts"] <= 4096 and row["startupPeakBytes"] <= 48 * 2**20
    setup = row["startupInstructions"] / row["starts"] / 1e6 + row["startupPeakBytes"] / 65536
    assert isclose(setup, row["startupCost"])
    if task == "cluster":
        replies = row["replies"]
        epochs = 5 + min(level, 7)
        assert len(replies) == 5 and sum(replies) <= epochs
        assert all(type(n) is int and n >= 0 for n in replies)
        assert not row["experiments"] and row["bytes"] <= 2**20 and row["network"] <= 4 * 2**20
        assert row["peakBytes"] <= (3 + 2 * min(2, level // 2)) * 48 * 2**20
        quality = sum(n * 4 / (4 + tick) for tick, n in enumerate(replies)) / epochs
    else:
        assert row["starts"] == 1 and row["bytes"] == row["network"] == 0
        assert row["peakBytes"] <= 48 * 2**20 and row["experiments"] <= 6 * min(25, 5 + 2 * level)
        assert 0 <= row["prediction"] <= 1 and 0 <= row["design"] <= 1
        quality = (row["prediction"] + row["design"]) / 2
    assert isclose(row["quality"], quality)
    return quality / (1 + cost / budget)


def attempt(entry):
    """Recompute progression and require each family to stop at the first low weight."""
    if entry.get("missing"):
        assert entry["score"] == 0
        return 0
    task = entry["task"]
    assert entry["families"].keys() == SUITES[task]
    scores, starts = [], []
    for family in entry["families"].values():
        total, weight = 0, 1
        for level, pair in enumerate(family["levels"]):
            budget = (2048 if task == "cluster" else 512) / 2**level
            assert weight >= 0.001 and pair["target"] == 1 and pair["budget"] == budget
            assert len(pair["rows"]) == 2
            mean = fmean(credit(task, level, row, budget) for row in pair["rows"])
            assert isclose(mean, pair["score"])
            assert isclose(pair["startupCost"], fmean(row["startupCost"] for row in pair["rows"]))
            weight *= mean
            assert isclose(pair["weight"], weight)
            total += weight
        assert weight < 0.001 and isclose(total, family["score"])
        scores.append(total)
        starts.append(family["levels"][0]["startupCost"])
    assert isclose(fmean(starts), entry["startupCost"])
    assert isclose(fmean(scores), entry["score"])
    return fmean(scores)


def reliability(report, group):
    """Check every ledger world on the fixed panel, including those after scoring stopped."""
    if report["meterProtocol"] == PILOT_PROTOCOL:
        assert "frontierVersion" not in report and "ledgerReliability" not in group
        return ()
    assert report["frontierVersion"] == 2
    worlds = 2 * RELIABILITY_LEVELS * len(SUITES["cluster"])
    counts = dict(complete=0, wrong=0, missingAudit=0, omitted=0, other=0, missing=0)
    for entry in group["results"]:
        if entry["task"] != "cluster":
            continue
        if entry.get("missing"):
            counts["missing"] += worlds
            continue
        for family in entry["families"].values():
            panel = [pair["rows"] for pair in family["levels"][:RELIABILITY_LEVELS]]
            for rows in family["extraRows"]:
                level = len(panel)
                assert level < RELIABILITY_LEVELS and len(rows) == 2
                for row in rows:
                    credit("cluster", level, row, 2048 / 2**level)
                panel.append(rows)
            assert len(panel) == RELIABILITY_LEVELS
            for level, rows in enumerate(panel):
                for row in rows:
                    if row["error"] is None:
                        outcome = "complete" if sum(row["replies"]) == 5 + level else "omitted"
                    else:
                        outcome = {"wrong": "wrong", "missing audit": "missingAudit"}.get(row["error"], "other")
                    counts[outcome] += 1
    total = worlds * report["rounds"]
    assert sum(counts.values()) == total and total > 0
    rate = counts["complete"] / total
    assert group["ledgerReliability"] == dict(counts, total=total, rate=rate)
    return ("ledger reliability", f"{counts['complete']}/{total}", f"({rate:.2%})")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "frontier", SUITES, attempt, reliability)
