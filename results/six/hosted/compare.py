"""Check the five-model results and compare the two pagination entry points."""
from collections import Counter
from json import loads
from pathlib import Path
from random import Random
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "engineering" / "six"))
from check import SPLITS, credit, verify


def read(name):
    return loads((HERE / name).read_text())


def check_sessions(data):
    """Require a submitted program and a session record in each planned slot."""
    sessions = read("sessions.json")
    slots = {(r["model"], r["round"], r["task"]) for r in data["results"]}
    for session in sessions:
        slots.remove((session["model"], session["round"], session["task"]))
        if session["effort"] != "high" or session["practice"] not in range(3):
            raise ValueError("Unexpected effort or practice count")
    if slots or any(r["source"] is None for r in data["results"]):
        raise ValueError("Missing session or submission")
    print(len(sessions), "submissions,", sum(s["practice"] for s in sessions), "practice reports")


def replace_pages(official, pages):
    """Check that the alternate results cover the same pagination programs and case grid."""
    verify(pages)
    for field in ("protocol", "commitment", "seal", "models", "depth", "rounds"):
        if pages[field] != official[field]:
            raise ValueError(f"Different original study {field}")
    if pages["tasks"] != ["pages"]:
        raise ValueError("Expected only the pagination rerun")
    alternate = iter(pages["results"])
    results = []
    for original in official["results"]:
        if original["task"] != "pages":
            results.append(original)
            continue
        other = next(alternate)
        for key in ("model", "round", "split", "source"):
            if original[key] != other[key]:
                raise ValueError(f"Pagination mismatch in {key}")
        for a, b in zip(original["rows"], other["rows"], strict=True):
            if any(a[k] != b[k] for k in ("level", "family", "copy", "size")):
                raise ValueError("Pagination case grid changed")
        results.append(other)
    return {**official, "results": results}


def gap_interval(data, split, tasks):
    """Resample five programs per model and task, holding the tasks and inputs fixed."""
    rng = Random(20261223)
    cells = []
    for model, sign in (("opus56", 1), ("astra", -1)):
        for task in tasks:
            cells.append([sign * r["score"] for r in data["results"]
                          if (r["split"], r["model"], r["task"]) == (split, model, task)])
    gaps = []
    for _ in range(20000):
        total = sum(sum(rng.choices(cell, k=len(cell))) for cell in cells)
        gaps.append(total / (len(tasks) * data["rounds"]))
    gaps.sort()
    return gaps[500], gaps[19499]


def summarize(data, label):
    """Report each draw separately because both use the same submitted programs."""
    means = verify(data)
    for split in SPLITS:
        print(label, split)
        by_task = {m: {t: means[split, m, t] for t in data["tasks"]} for m in data["models"]}
        overall = {m: fmean(tasks.values()) for m, tasks in by_task.items()}
        print("model", "mean", "without-pages", *data["tasks"])
        for model in sorted(overall, key=overall.get, reverse=True):
            tasks = by_task[model]
            rest = fmean(v for t, v in tasks.items() if t != "pages")
            print(model, *(f"{x:.4f}" for x in [overall[model], rest, *tasks.values()]))
            for task in ("pages", "cluster"):
                runs = [r for r in data["results"]
                        if (r["split"], r["model"], r["task"]) == (split, model, task)]
                errors = Counter(row["error"] for r in runs for row in r["rows"] if row["error"])
                complete = sum(r["complete"] for r in runs)
                missing = sum(r["total"] for r in runs) - complete - sum(errors.values())
                print(" ", task, "complete", complete, "incomplete without error", missing, dict(errors))
                if task == "cluster":
                    finished = [row for r in runs for row in r["rows"] if credit(task, row, False)[1]]
                    by_copy = Counter(row["copy"] for row in finished)
                    print("  familiar", by_copy[0], "changed", by_copy[1])
                    if finished:
                        print("  mean cost per complete case", f"{fmean(r['cost'] for r in finished):.2f}")
                print("  scores by round", *(f"{r['score']:.3f}" for r in runs))
        selections = [data["tasks"]]
        if label == "Official":
            selections.append([t for t in data["tasks"] if t != "pages"])
        for tasks in selections:
            low, high = gap_interval(data, split, tasks)
            gap = fmean(by_task["opus56"][t] - by_task["astra"][t] for t in tasks)
            print(f"Opus 5.6 minus Astra ({len(tasks)} tasks) {gap:+.4f}",
                  f"bootstrap range [{low:+.4f}, {high:+.4f}]")


if __name__ == "__main__":
    original = read("measurements.json")
    check_sessions(original)
    summarize(original, "Official")
    summarize(replace_pages(original, read("pagination.json")), "Public exports")
