"""Rebuild edition six scores from public measurements alone, without running submissions."""
from collections import defaultdict
from itertools import product
import json
from math import isclose
from pathlib import Path
import re
from statistics import fmean
import sys

PILOT_SEAL = "a044d2f5bc7b5015031e1f2cbbd1750b52ad80bbcb606aec912cbef79133ee18"
SPLITS = ("primary", "repeat")
FAMILIES = {
    "cluster": {"stable", "partition", "churn", "storm"},
    "lab": {"linear", "coupled", "switches", "cascade"},
    "cache": {"catalog", "scans", "sessions", "updates"},
    "lookup": {"aliases", "popular", "ties", "pipeline"},
    "pages": {"deep", "deleted", "shifting", "ties"},
    "billing": {"boundary", "refund", "collisions", "storm"},
    "journal": {"rollback", "expiry", "replicas", "restart"},
}
GUEST_ERRORS = {"load", "budget", "exception", "output", "malformed"}
TASK_ERRORS = {
    "cluster": {"format", "snapshot", "storage", "packets", "address", "network", "wrong", "missing audit"},
    "lab": {"experiment", "prediction", "design"},
    "cache": {"selection", "duplicate", "unknown", "capacity"},
    "journal": {"snapshot", "storage", "wrong"},
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def count(value):
    return type(value) is int and 0 <= value < 2**53


def matches(value, expected):
    return type(value) in (int, float) and isclose(value, expected, rel_tol=1e-12)


def cache_credit(row, level):
    """Check the cold start, dirty flush and I/O savings against the public ledger."""
    for field in ("requests", "hits", "readCost", "writeCost", "flushCost", "ioCost", "uncachedCost"):
        require(count(row[field]), field)
    pressure = min(level, 7)
    width = 6 + pressure // 2
    requests = (32 + pressure * 4) * width
    misses = requests - row["hits"]
    require(row["requests"] == requests and misses >= width, "cache requests or hits")
    require(6 * misses <= row["readCost"] <= 72 * misses, "cache reads")
    require(row["flushCost"] <= row["writeCost"] <= 116 * requests, "cache writes")
    require(row["ioCost"] == row["readCost"] + row["writeCost"], "I/O sum")
    # Only a hit can save a fetch and possibly combine two updates.
    saved = row["uncachedCost"] - row["ioCost"]
    require(6 * row["hits"] <= saved <= 188 * row["hits"], "cache savings")
    return 1 - row["ioCost"] / row["uncachedCost"], requests


def credit(task, row, missing):
    """Return verified points and completion for one world, including any failed attempt."""
    error, level = row["error"], row["level"]
    if missing:
        require(row.keys() == {"family", "level", "copy", "error", "quality"} and
                error == "missing" and matches(row["quality"], 0), "missing submission")
        return 0, False
    require(error is None or error in GUEST_ERRORS or error in TASK_ERRORS.get(task, {"wrong"}), "error")
    for field in ("instructions", "peakBytes", "startupInstructions", "startupPeakBytes",
                  "starts", "interrupts", "bytes"):
        require(count(row[field]), field)
    work = row["instructions"] / 1e6 + row["peakBytes"] / 65536 + row["bytes"] / 256
    nodes = min_starts = max_starts = 1
    if task in ("cluster", "lab"):
        require(count(row["network"]) and count(row["experiments"]), "interactive counts")
        work += row["network"] / 1024 + row["experiments"]
        require(matches(row["cost"], work), "cost")
        if task == "cluster":
            nodes = 3 + 2 * min(2, level // 2)
            # Crashing families also reboot one active node at tick one of each wave.
            active = nodes // 2 + 1
            epochs = 5 + min(level, 7)
            waves = epochs + 1
            min_starts, max_starts = {
                "stable": (nodes, nodes),
                "partition": (active, nodes),
                "churn": (2 * active + waves, (active + 1) * waves),
                "storm": ((active + 1) * waves, (active + 1) * waves),
            }[row["family"]]
            replies = row["replies"]
            require(isinstance(replies, list) and len(replies) == 5 and all(map(count, replies))
                    and sum(replies) <= epochs, "replies")
            require(row["experiments"] == 0 and (row["network"] > 4 * 2**20) == (error == "network"),
                    "cluster resources")
        else:
            dimensions = 5 + 2 * min(level, 20 if row["copy"] else 10)
            require(row["network"] == 0 and row["experiments"] <= 6 * dimensions, "lab resources")
    else:
        require("network" not in row and "experiments" not in row, "unexpected interactive counts")
        if task != "cache":
            size = 128 << min(level, 5)
            require(count(row["size"]) and row["size"] == size, "service size")
        if task == "journal":
            min_starts = max_starts = 5 + min(level, 8) if row["family"] == "restart" else 4
    require(row["starts"] <= max_starts and (error or row["starts"] >= min_starts), "starts")
    require((row["bytes"] > 2**20) == (error == "storage"), "storage limit")
    if task not in ("cluster", "journal"):
        require(row["bytes"] == 0, "unexpected storage")
    if error is not None:
        require(matches(row["quality"], 0), "failed quality")
        if task in ("cluster", "lab"):
            require(matches(row["startupCost"], 70400), "failed startup cost")
        return 0, False

    require(row["instructions"] and row["startupInstructions"], "empty run")
    require(row["instructions"] + row["startupInstructions"] <= 65536 * 10**6
            and row["interrupts"] <= 4096, "CPU limit")
    require(0 < row["peakBytes"] <= nodes * 48 * 2**20 and row["startupPeakBytes"] <= 48 * 2**20,
            "heap limit")
    if task in ("cluster", "lab"):
        setup = row["startupInstructions"] / row["starts"] / 1e6 + row["startupPeakBytes"] / 65536
        require(matches(row["startupCost"], setup), "startup cost")
    complete = True
    if task == "cluster":
        complete = sum(replies) == epochs
        quality = sum(n * 4 / (4 + tick) for tick, n in enumerate(replies)) / epochs
        allowance = 256
    elif task == "lab":
        for field in ("prediction", "design"):
            require(type(row[field]) in (int, float) and 0 <= row[field] <= 1, field)
        quality = (row["prediction"] + row["design"]) / 2
        allowance = 128
    elif task == "cache":
        quality, allowance = cache_credit(row, level)
    else:
        quality = 1
        allowance = size / {"billing": 12, "journal": 5}.get(task, 1)
    require(matches(row["quality"], quality), "quality")
    billed = work * max(1, level - 6)
    return quality * allowance / (allowance + billed), complete


def attempt(entry, depth):
    """Require each world once and recompute the equally weighted level means."""
    task = entry["task"]
    total = len(FAMILIES[task]) * depth * 2
    require(count(entry["total"]) and entry["total"] == total == len(entry["rows"]), "total")
    remaining = set(product(FAMILIES[task], range(depth), range(2)))
    levels = [[] for _ in range(depth)]
    complete = 0
    for row in entry["rows"]:
        key = row["family"], row["level"], row["copy"]
        require(count(row["level"]) and count(row["copy"]) and key in remaining, f"unexpected world {key}")
        remaining.remove(key)
        try:
            points, finished = credit(task, row, entry["source"] is None)
        except ValueError as exc:
            raise ValueError(f"{key} {exc}") from exc
        levels[row["level"]].append(points)
        complete += finished
    means = list(map(fmean, levels))
    require(count(entry["complete"]) and entry["complete"] == complete, "complete")
    require(len(entry["byLevel"]) == depth and all(map(matches, entry["byLevel"], means)), "byLevel")
    require(matches(entry["score"], sum(means)), "score")
    return sum(means)


def verify(data):
    """Return means by split, model and task. Reject incomplete draws or inconsistent sources."""
    depth = data["depth"]
    require(count(depth) and depth > 0, "depth")
    pilot = data.get("seal") == PILOT_SEAL
    if pilot or "models" not in data:
        require(data.keys() == {"seal", "depth", "results"} and data["seal"] == PILOT_SEAL
                and depth == 8, "pilot metadata")
        models, rounds, tasks = ["astra", "opus56"], 5, ["cluster", "lab"]
    else:
        models, rounds, tasks = data["models"], data["rounds"], data["tasks"]
    for labels in (models, tasks):
        require(isinstance(labels, list) and labels and all(isinstance(s, str) and s.strip() for s in labels)
                and len(set(labels)) == len(labels), "expected distinct labels")
    require(all(re.fullmatch("[a-z][a-z0-9-]{0,39}", model) for model in models), "model label")
    require(set(tasks) <= FAMILIES.keys(), "unknown task")
    require(count(rounds) and 1 <= rounds <= 100 and len(data["results"]) == len(models) * rounds * len(tasks) * 2,
            "result count")
    remaining = set(product(models, range(1, rounds + 1), tasks, SPLITS))
    sources, scores = {}, defaultdict(list)
    for entry in data["results"]:
        slot = entry["model"], entry["round"], entry["task"]
        key = (*slot, entry["split"])
        require(count(entry["round"]) and key in remaining, f"unexpected result {key}")
        remaining.remove(key)
        source = entry["source"]
        require(not pilot or source is not None, f"missing pilot entry {key}")
        require(source is None or re.fullmatch("[a-f0-9]{64}", source), f"source {key}")
        require(source == sources.setdefault(slot, source), f"source changed {key}")
        try:
            score = attempt(entry, depth)
        except ValueError as exc:
            raise ValueError(f"{key} {exc}") from exc
        scores[entry["split"], entry["model"], entry["task"]].append(score)
    return {key: fmean(values) for key, values in scores.items()}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 engineering/six/check.py REPORT.json")
    try:
        summary = verify(json.loads(Path(sys.argv[1]).read_text()))
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, OSError) as exc:
        raise SystemExit(f"Invalid report: {exc}") from exc
    for key, mean in sorted(summary.items()):
        print(*key, f"{mean:.6f}")
