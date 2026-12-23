"""Compare rules on identical worlds and check transfer without selecting the best run."""
from collections import defaultdict
from json import loads
from pathlib import Path
from statistics import fmean, stdev
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "engineering/six"))
from check import attempt, credit, require, verify


def panel():
    """Verify the overlap with the original report. Include all eight levels for each rule."""
    report = loads((here / "measurements.json").read_text())
    verify(report)
    original = loads((here.parent / "frontier-2/measurements.json").read_text())
    require(report["seal"] == original["seal"], "archive")
    overlap = 0
    drift = []
    groups = defaultdict(list)
    shares = defaultdict(lambda: [0., 0.])
    for item in report["results"]:
        split, model, task = (item[key] for key in ("split", "model", "task"))
        prior = next(r for r in original[split][model]["results"]
                     if r["round"] == item["round"] and r["task"] == task)
        require(prior["source"] == item["source"], "program changed")
        levels = defaultdict(list)
        complete = [0, 0]
        for row in item["rows"]:
            family, level, copy = (row[key] for key in ("family", "level", "copy"))
            if copy == 0:
                old = prior["families"][family]
                records = [v["rows"] for v in old["levels"]] + old.get("extraRows", [])
                if level < len(records):
                    ref = records[level][0]
                    drift.append(abs(row["cost"] / ref["cost"] - 1))
                    metered = {"instructions", "peakBytes", "startupInstructions", "startupPeakBytes", "cost", "startupCost"}
                    require(all(row[k] == v for k, v in ref.items() if k not in metered),
                            f"changed familiar case {task} {level} {family}")
                    overlap += 1
            points, finished = credit(task, row, False)
            complete[copy] += finished
            budget = (2048 if task == "cluster" else 512) / 2 ** level
            levels[family, level].append((row["quality"] / (1 + row["cost"] / budget), points))
        groups[split, model, task].append((item["score"], *complete))
        for family in prior["families"]:
            weight = 1
            for level in range(8):
                old, new = map(fmean, zip(*levels[family, level]))
                weight = weight * old if weight >= .001 else 0
                for rule, value in zip(("product", "independent", "new"), (weight, old, new)):
                    shares[task, rule][level // 4] += value
    print("Matching familiar outcomes", overlap, f"max cost drift {max(drift):.4%}")
    for (task, rule), (early, late) in sorted(shares.items()):
        print(task, rule, f"late share {late / (early + late):.2%}")
    for key, rows in sorted(groups.items()):
        scores, base, shifted = zip(*rows)
        print(*key, f"mean {fmean(scores):.4f} sample SD {stdev(scores):.4f}",
              f"complete {sum(base)}/160 and {sum(shifted)}/160")


def cache():
    """Compare policy ranks for simulated I/O savings before and after the resource charge."""
    scores = {}
    for name, data in loads((here / "cache.json").read_text()).items():
        observed = data["observed"]
        synthetic = [r for draw in data["synthetic"] for r in draw["rows"]]
        require(len(synthetic) == 128 and len(observed) == 4, "trace count")
        require(all(not r["error"] for r in synthetic + observed), "invalid cache policy")
        require(all(sum(r["byLevel"][4:]) >= .25 * r["score"] > 0 for r in data["synthetic"]),
                "cache control late share")
        for draw in data["synthetic"]:
            attempt(dict(draw, task="cache", source=name), 8)
        for row in observed:
            require(row["requests"] == 512 and not row["writeCost"], "observed reads")
            work = row["instructions"] / 1e6 + row["peakBytes"] / 65536
            quality = 1 - row["readCost"] / row["uncachedCost"]
            require(quality == row["quality"] and row["points"] == quality / (1 + work / 512), "trace score")
        scores[name] = (
            fmean(row["quality"] for row in synthetic),
            fmean(row["quality"] for row in observed),
            fmean(credit("cache", row, False)[0] for row in synthetic),
            fmean(row["points"] for row in observed),
        )
        print(name, *(f"{score:.4f}" for score in scores[name]))
    for column in (0, 2):
        a, b = (sorted(scores, key=lambda name: scores[name][i]) for i in (column, column + 1))
        n = len(a)
        require(n == 6 and all(len(set(values)) == n for values in zip(*scores.values())), "rank ties")
        print("Spearman", 1 - 6 * sum((a.index(k) - b.index(k))**2 for k in scores) / (n**3 - n))


if __name__ == "__main__":
    for file in ("ledgers.json", "confirmation.json"):
        for name, draws in loads((here / file).read_text()).items():
            for draw in draws:
                total = attempt(dict(draw, task="cluster", source=name), 8)
                print(file, name, draw["complete"], f"{total:.4f}", f"{sum(draw['byLevel'][4:])/total:.2%}")
    panel()
    cache()
