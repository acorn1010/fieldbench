"""Summarize a FieldBench export. Run after verify.py succeeds.

Primary decisions use the two registered comparisons. All other contrasts,
including exclusions and the repeat, diagnose stability on these tasks.
"""

import argparse
from collections import Counter
from itertools import combinations
from math import isclose
from pathlib import Path
from statistics import mean, median

import numpy as np

from field import scores
from field.data import AREAS, NAMES, TASKS, compact, read
from field.export import matrix
from field.runner import geometric
from field.runner import ratio as case_gain
from verify import verified_study

PAIRS = (("astra", "sol"), ("opus55", "opus48"))
REPLACEMENTS = ("mesh", "backbone")


def ratio(a, b):
    return a / b if b else None


def task_mean(rows):
    """A task gets equal weight for both workloads, including any failed attempts."""
    return geometric(mean(load) for load in zip(*rows, strict=True))


def subset_index(values, skip=(), omit=()):
    """Renormalize within each area so dropping one task does not drop the area's weight."""
    areas = []
    for tasks in AREAS.values():
        task_means = []
        for task in tasks:
            if task in skip:
                continue
            rows = [row for b, row in enumerate(values[task]) if (task, b) not in omit]
            if rows:
                task_means.append(task_mean(rows))
        if task_means:
            areas.append(geometric(task_means))
    return geometric(areas) if areas else None


def sensitivity(a, b, omitted):
    """When one submission went outside the command list, remove its paired build too."""

    def result(skip=(), omit=()):
        left, right = (subset_index(m, skip, omit) for m in (a, b))
        return ratio(left, right) if left is not None and right is not None else None

    return {
        "omit_task": {task: result([task]) for task in TASKS},
        "omit_area": {k: result(v) for k, v in AREAS.items()},
        "ten_retained": result(REPLACEMENTS),
        "two_new": result(set(TASKS) - set(REPLACEMENTS)),
        "clean": result(omit=omitted),
        "omitted_builds": sorted(omitted),
        "omitted_tasks": [t for t in TASKS if all((t, k) in omitted for k in range(3))],
        "only_build": [result(omit={(t, b) for t in TASKS for b in range(3) if b != i}) for i in range(3)],
    }


def task_stats(draw, tag, task):
    """Structure counts use the same source for both loads. Count each program once."""
    rows = draw["workloads"][task][0]["runs"][tag]
    stats = [r["stats"] for r in rows if r["selection"] != "missing"]
    if not stats or not all(stats):
        return None
    return {key: median(r[key] for r in stats) for key in ("decisions", "nested_decisions", "max_depth")}


def close_tasks(draw, first, second, left, right):
    """Report two separate measures for comparable task scores. No length penalty."""
    rows = {}
    for t in TASKS:
        x, y = left[t], right[t]
        if min(x, y) > 0 and max(x, y) <= min(x, y) * scores.MARGIN:
            rows[t] = {tag: task_stats(draw, tag, t) for tag in (first, second)}
    return rows


def starter_on_exhaustion(draw, values, tag):
    """Estimate a different host policy, with no changes to the programs or the official score.

    For untimed cases that ran out of work without a usable save, supply
    the starter plan for that case only. Retain every other failure.
    """
    alternative = {t: [list(row) for row in pairs] for t, pairs in values.items()}
    affected = []
    for task, loads in draw["workloads"].items():
        if task in AREAS["speed"]:
            continue
        for c, load in enumerate(loads):
            for attempt, row in enumerate(load["runs"][tag]):
                failures = [e for e in row["errors"] if e]
                if not failures or set(failures) != {"budget"}:
                    continue
                if row["selection"] == "missing":
                    continue
                ratios = (
                    1 if error else case_gain(task, base, value)
                    for base, value, error in zip(
                        load["reference"]["values"], row["values"], row["errors"], strict=True
                    )
                )
                gain = geometric(ratios)
                alternative[task][attempt][c] = gain
                affected.append(
                    {"task": task, "load": c, "build": attempt, "cases": len(failures), "gain": gain}
                )
    return {"affected": affected, "index": scores.index(alternative)["all"]}


def summarize(draw, values, tag):
    """Keep execution quality visible even if a load scores zero."""
    workloads = [load["runs"][tag] for pair in draw["workloads"].values() for load in pair]
    rows = [row for builds in workloads for row in builds]
    counts = Counter(
        "author deadline (no submission)" if r["selection"] == "missing" else error
        for r in rows
        for error in r["errors"]
        if error
    )
    absent = {
        (task, b)
        for task, loads in draw["workloads"].items()
        for b, r in enumerate(loads[0]["runs"][tag])
        if r["selection"] == "missing"
    }
    return {
        "scores": scores.index(values),
        "missing": sorted(absent),
        "without_missing": subset_index(values, omit=absent),
        "starter_on_exhaustion": starter_on_exhaustion(draw, values, tag),
        "tasks": {t: task_mean(v) for t, v in values.items()},
        "loads": {t: list(map(mean, zip(*v, strict=True))) for t, v in values.items()},
        "checks": sum(len(r["errors"]) for r in rows),
        "accepted": sum(r["checked"] for r in rows),
        "failures": dict(counts),
        "exhausted": sum(sum(r["stops"]) for r in rows),
        "saved_on_stop": sum(
            stopped and not error
            for r in rows
            for stopped, error in zip(r["stops"], r["errors"], strict=True)
        ),
        "load_attempts": len(rows),
        "failed_loads": sum(any(r["errors"]) for r in rows),
        "beat_starter": sum(r["gain"] > 1 for r in rows),
        "builds": [
            scores.index({t: [v[b]] for t, v in values.items()})["all"] for b in range(len(values[TASKS[0]]))
        ],
    }


def native(task, load):
    """Report raw objective medians over valid answers and timing medians in native units."""
    result = {}
    for name, rows in {"reference": [load["reference"]], **load["runs"]}.items():
        if task in AREAS["speed"]:
            if name == "reference":
                continue
            trials = [pair for row in rows for pair in row["trials"]]
            result[name] = {
                "pairs": len(trials),
                "median_totals": [median(x) for x in zip(*trials, strict=True)],
            }
        else:
            valid = [v for r in rows for v in r["values"] if v is not None]
            data = {"valid": len(valid), "median": median(valid) if valid else None}
            if task == "apple":
                raw = [v for r in rows for v in r["assets"]]
                data["median_assets"] = median(raw) if raw else None
            result[name] = data
    return result


def pair_summary(draw, values, summary, first, second, flags):
    a, b = values[first], values[second]
    left, right = (summary[m]["tasks"] for m in [first, second])
    removed = flags[first] | flags[second]
    result = {
        "first": first,
        "second": second,
        "ordinary": scores.compare(a, b),
        "sensitivity": sensitivity(a, b, removed),
        "close": close_tasks(draw, first, second, left, right),
        "task_ratios": {t: ratio(left[t], right[t]) for t in TASKS},
        "first_wins": [t for t in TASKS if left[t] > right[t]],
        "second_wins": [t for t in TASKS if right[t] > left[t]],
    }
    if (first, second) in PAIRS:
        result["screen"] = scores.compare(a, b, confidence=0.975)["all"]
    return result


def pair_order(models):
    """Put the registered comparisons first. Use a fixed direction for each descriptive pair."""
    order = list(
        dict.fromkeys([m for m in ("astra", "opus56", "opus55", "opus48", "sol") if m in models] + list(models))
    )
    pairs = [p for p in PAIRS if set(p) <= set(models)]
    registered = {frozenset(p) for p in pairs}
    if len(registered) != len(pairs) or any(len(p) != 2 for p in registered):
        raise ValueError("Each primary comparison needs a unique pair of different models")
    return pairs + [p for p in combinations(order, 2) if frozenset(p) not in registered]


def opportunities(task, loads, model_tags, bounds):
    """Keep three questions separate. Who led, which plans existed, and what is impossible?"""
    per_load = []
    for load, spec in zip(loads, bounds, strict=True):
        base = load["reference"]
        if spec["input"] != base["input"]:
            raise ValueError(f"Limits refer to a different input for {task}")
        candidates = [base] + [entry for entries in load["runs"].values() for entry in entries]
        best, ceilings = [], []
        for i, (value, bound) in enumerate(zip(base["values"], spec["limits"], strict=True)):
            if type(bound) is not int or bound <= 0:
                raise ValueError(f"Invalid relaxed limit for {task}")
            observed = [row["values"][i] for row in candidates if row["values"][i] is not None]
            reward = task in AREAS["games"]
            best_value = max(observed) if reward else min(observed)
            violated = best_value > bound if reward else best_value < bound
            if violated:
                raise ValueError(f"A measured plan beats the claimed limit for {task}")
            best.append(case_gain(task, value, best_value))
            ceilings.append(case_gain(task, value, bound))
        per_load.append({"best_by_case": geometric(best), "limit": geometric(ceilings)})

    # A single fixed program has to face both loads. Include attempts with a zero.
    individuals = []
    for m in model_tags:
        for rows in zip(*(load["runs"][m] for load in loads), strict=True):
            individuals.append(geometric(row["gain"] for row in rows))
    means = [geometric(mean(r["gain"] for r in load["runs"][m]) for load in loads) for m in model_tags]
    return {
        "best_model": max(means),
        "best_program": max(individuals),
        "best_by_case": geometric(row["best_by_case"] for row in per_load),
        "limit": geometric(row["limit"] for row in per_load),
        "loads": per_load,
    }


def analyze_draw(draw, models, flags, checked, limits=None):
    values = {m: matrix(draw, m) for m in [*models, "control"]}
    summary = {m: summarize(draw, x, m) for m, x in values.items()}
    for tag, row in summary.items():
        for name, value in row["scores"].items():
            if not isclose(value, float(checked[tag][name]), rel_tol=1e-12):
                raise ValueError(f"Different result for {tag} in {name}")
    timer = [row["runs"]["starter"][0]["gain"] for task in AREAS["speed"] for row in draw["workloads"][task]]
    bounds = {}
    if limits is not None:
        if limits["lock"] != draw["lock"]:
            raise ValueError("Limits refer to a different study")
        part = limits[draw["split"]]
        if set(part) != set(TASKS) - set(AREAS["speed"]):
            raise ValueError("Missing or extra limits")
        for task, loads in part.items():
            bounds[task] = opportunities(task, draw["workloads"][task], models, loads)
    return {
        "opportunities": bounds,
        "index": summary,
        "comparisons": [pair_summary(draw, values, summary, a, b, flags) for a, b in pair_order(models)],
        "timer_check": timer,
        "additional_timers": draw.get("additional_timers", {}),
        "native": {task: [native(task, row) for row in loads] for task, loads in draw["workloads"].items()},
    }


def repeatability(results, models):
    """Report strict reversals separately from ties. Task order compares all three builds."""
    primary, repeat = (results[split]["index"] for split in ("primary", "repeat"))
    checks = []
    for first, second in pair_order(models):
        changes = []
        ties = []
        for task in TASKS:
            p, r = (draw[first]["tasks"][task] - draw[second]["tasks"][task] for draw in (primary, repeat))
            if p * r < 0:
                changes.append(task)
            if p == 0 or r == 0:
                ties.append(task)
        checks.append({"first": first, "second": second, "reversals": changes, "ties_in_either": ties})
    return checks


def single_attempt_indices(values, order=TASKS):
    """Enumerate one program per task. Each choice has to handle both workloads.

    The four areas have the same number of tasks, so every workload has
    equal weight. Leave a failed workload at zero in every affected choice.
    """
    totals = np.array([1.0])
    for task in order:
        gains = np.asarray(values[task], dtype=float)
        if gains.shape != (3, 2) or not np.isfinite(gains).all() or (gains < 0).any():
            raise ValueError("Need three attempts with two gains each")
        totals = np.multiply.outer(totals, gains.prod(axis=1)).ravel()
    return totals ** (1 / (2 * len(order)))


def single_attempt(primary, repeat, order=TASKS):
    """Describe all observed combinations. These percentiles are not confidence intervals."""
    a, b = (single_attempt_indices(draw, order) for draw in (primary, repeat))

    def describe(values):
        p05, median_value, p95 = np.quantile(values, (0.05, 0.5, 0.95), method="inverted_cdf")
        return {
            "p05": float(p05),
            "median": float(median_value),
            "p95": float(p95),
            "zeroes": int((values == 0).sum()),
        }

    positive = (a > 0) & (b > 0)
    within = np.maximum(a, b) <= scores.MARGIN * np.minimum(a, b)
    return {
        "count": len(a),
        "primary": describe(a),
        "repeat": describe(b),
        "positive_both": int(positive.sum()),
        "within_margin": int((positive & within).sum()),
        "zero_on_one_draw": int(((a == 0) ^ (b == 0)).sum()),
    }


def variation(primary, repeat, order=TASKS):
    """Compare changes from new inputs with changes from new programs.

    Each task and workload contributes three comparisons to each side.
    Comparisons share attempts. They describe this sample only.
    """
    programs, cases = [], []
    for task in order:
        rows = primary[task], repeat[task]
        if any(len(draw) != 3 or any(len(r) != 2 for r in draw) for draw in rows):
            raise ValueError("Expected three attempts per workload in each set")
        for load in (0, 1):
            a, b = ([r[load] for r in draw] for draw in rows)
            programs.extend(combinations(a, 2))
            cases.extend(zip(a, b, strict=True))

    def describe(pairs):
        gains = [max(a, b) / min(a, b) for a, b in pairs if min(a, b) > 0]
        return {
            "count": len(pairs),
            "one_zero": sum((a == 0) != (b == 0) for a, b in pairs),
            "both_zero": sum(a == b == 0 for a, b in pairs),
            "positive": len(gains),
            "median_factor": median(gains) if gains else None,
            "within_margin": sum(x <= scores.MARGIN for x in gains),
        }

    return {"different_programs": describe(programs), "different_inputs": describe(cases)}


def author_summary(sessions):
    """Elapsed time includes any wait for practice feedback and excludes initial setup."""
    return {
        "count": len(sessions),
        "carried": sum(s["selection"] == "carried" for s in sessions),
        "methods": dict(Counter(s["method"] for s in sessions)),
        "practice_tests": sum(len(s["practice"]) for s in sessions),
        "median_seconds": median(s["seconds"] for s in sessions),
        "median_feedback_seconds": median(s["practice_seconds"] for s in sessions),
        "extra_sessions": sum(bool(s["extras"]) for s in sessions),
    }


def analyze(folder):
    models, sessions, draws, checked = verified_study(folder)
    flags = {
        tag: {(s["task"], s["build"]) for s in sessions if s["model"] == tag and s["extras"]}
        for tag in models
    }
    bound_file = folder / "limits.json"
    limits = read(bound_file) if bound_file.exists() else None
    results = {s: analyze_draw(draws[s], models, flags, table, limits) for s, table in checked.items()}
    results["models"] = models
    results["single_attempt"] = {
        m: single_attempt(matrix(draws["primary"], m), matrix(draws["repeat"], m)) for m in models
    }
    results["variation"] = {
        m: variation(matrix(draws["primary"], m), matrix(draws["repeat"], m)) for m in models
    }
    results["repeatability"] = repeatability(results, models)
    if sessions:
        results["authors"] = {m: author_summary([s for s in sessions if s["model"] == m]) for m in models}
        # Drop the same task and attempt on every side, keeping both workloads together.
        affected = {
            (s["task"], s["build"]) for s in sessions
            if s.get("practice_stdin_errors") or s.get("practice_reply_recovered")
        }
        if affected:
            results["practice_incidents"] = {
                "excluded": sorted(affected),
                **{
                    split: {m: subset_index(matrix(draw, m), omit=affected) for m in models}
                    for split, draw in draws.items()
                },
            }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("results"))
    parser.add_argument("--json", action="store_true", help="print every comparison and sensitivity check")
    args = parser.parse_args()
    result = analyze(args.directory)
    if args.json:
        print(compact(result))
        return
    for split in ("primary", "repeat"):
        data = result[split]
        print(f"\n{split:<25}" + "".join(f"{tag:>11}" for tag in data["index"]))
        for t in TASKS:
            print(f"{NAMES[t][0]:<25}" + "".join(f"{v['tasks'][t]:10.3f}x" for v in data["index"].values()))
        print(f"{'Overall':<25}" + "".join(f"{v['scores']['all']:10.3f}x" for v in data["index"].values()))
        for pair in data["comparisons"]:
            view = pair.get("screen", pair["ordinary"]["all"])
            level = "97.5%" if "screen" in pair else "95%"
            low, high = view["interval"]
            point = "undefined" if view["ratio"] is None else f"{view['ratio']:.4f}"
            bounds = f"{low:.4f}" if low is not None else "unbounded"
            bounds += f" to {high:.4f}" if high is not None else " to infinity"
            decision = view["verdict"] if "screen" in pair else "descriptive"
            print(f"{pair['first']} / {pair['second']}   {point}   {level} interval {bounds}   {decision}")
    print("\nReversals across the two draws")
    for row in result["repeatability"]:
        print(row["first"], "/", row["second"], ", ".join(row["reversals"]) or "none")


if __name__ == "__main__":
    main()
