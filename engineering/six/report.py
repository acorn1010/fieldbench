"""Summarize a checked study. Keep each program paired across draws and give tasks equal weight."""
from collections import Counter, defaultdict
from itertools import combinations
from json import loads
from pathlib import Path
from statistics import fmean, stdev
import sys

from check import verify


def report(data):
    """Keep correctness, omitted replies and sensitivity to new inputs visible beside points."""
    scores = verify(data)
    groups = defaultdict(dict)
    for result in data["results"]:
        key = result["model"], result["task"], result["split"]
        groups[key][result["round"]] = result
    overall = defaultdict(list)
    for (model, task, split), runs in sorted(groups.items()):
        rows = [row for run in runs.values() for row in run["rows"]]
        complete = sum(entry["complete"] for entry in runs.values())
        failures = Counter(row["error"] for row in rows if row["error"])
        omissions = len(rows) - complete - sum(failures.values())
        if omissions:
            failures["incomplete"] = omissions
        mean = scores[split, model, task]
        overall[model, split].append(mean)
        deviation = stdev(r["score"] for r in runs.values()) if len(runs) > 1 else None
        spread = "" if deviation is None else f" SD {deviation:.4f}"
        half = data["depth"] // 2
        late = fmean(sum(r["byLevel"][-half:]) for r in runs.values()) if half else 0
        share = f"{late / mean:.1%}" if mean and half else "n/a"
        print(model, task, split, f"{mean:.4f}{spread}  complete {complete}/{len(rows)}",
              f"last {half} levels {share}", dict(failures))
    for (model, split), means in sorted(overall.items()):
        print(model, split, f"equal task mean {fmean(means):.4f}")
    for task in sorted({key[1] for key in groups}):
        pairs = [(runs[i]["score"], groups[model, task, "repeat"][i]["score"])
                 for (model, name, split), runs in groups.items()
                 if task == name and split == "primary" for i in runs]
        counts = Counter()
        for (a, b), (c, d) in combinations(pairs, 2):
            direction = (a - c) * (b - d)
            counts["same" if direction > 0 else "reversal" if direction < 0 else "tie"] += 1
        print(task, "all programs", *(f"{fmean(values):.4f}" for values in zip(*pairs)),
              f"largest change {max(abs(a - b) for a, b in pairs):.4f}", dict(counts))


if __name__ == "__main__":
    report(loads(Path(sys.argv[1]).read_text()))
