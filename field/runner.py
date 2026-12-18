"""Grade a frozen program. Exact answers and native rewards never enter the guest.

The same JavaScript runs on Linux and Windows. The clock selected at setup
determines which host measures speed. Host errors stop grading.
"""

import json
from math import exp, log
from pathlib import Path
from shutil import which
from statistics import median
from subprocess import run

from . import data, judge, tasks


def ratio(task, base, value):
    """Report relative objective improvement without a top score."""
    if task in data.AREAS["games"]:
        delta = int(task != "rail")
        return (value + delta) / (base + delta)
    return base / value


def geometric(values):
    """Respect failures rather than dropping them or replacing them with small wins."""
    values = list(values)
    if not values or min(values) < 0:
        raise ValueError("Expected nonnegative gains")
    return exp(sum(map(log, values)) / len(values)) if min(values) > 0 else 0


def meter():
    """Keep WSL measurements and local Linux studies in separate timing profiles."""
    if Path("runs/tools/cycles/cycles.node").is_file() and which("node.exe"):
        return "cycles"
    return "thread-ns" if Path("runs/tools/thread.node").is_file() else "elapsed-ns"


def processor():
    """Record the actual logical processor even when Linux restricts the allowed CPU set."""
    if meter() == "cycles":
        return tasks.PROCESSOR

    from os import sched_getaffinity

    allowed = sched_getaffinity(0)
    return tasks.PROCESSOR if tasks.PROCESSOR in allowed else min(allowed)


def run_guest(job):
    """Retain one plan per case. The grader can replay each without any model calls."""
    program = "node.exe" if job["speed"] and meter() == "cycles" else "node"
    command = [program, "jscheck/field.mjs"]
    if job["speed"] and meter() != "cycles":
        command = ["taskset", "--cpu-list", str(job["processor"]), *command]
    proc = run(
        command,
        check=False,
        input=data.compact(job),
        text=True,
        capture_output=True,
        timeout=120 + len(job["cases"]) * 60,
    )
    if proc.returncode:
        raise RuntimeError(f"Runner failed with {proc.returncode} {proc.stderr[-500:]}")
    response = json.loads(proc.stdout)
    if job["speed"] and response["meter"] != meter():
        raise RuntimeError("Unexpected timing profile")
    if len(response["results"]) != len(job["cases"]):
        raise RuntimeError("Incomplete runner response")
    return response


def grade(task, code, levels, ref=None, rounds=0, offset=0, limit=None):
    """One condition for one program. Do not replace a failed case with the starter."""
    speed = task in data.AREAS["speed"]
    if speed:
        answers = [judge.expected(task, x) for x in levels] if ref is None else ref["plans"]
    else:
        answers = []
    job = {
        "code": code,
        "cases": levels,
        "answers": answers,
        "speed": speed,
        "starter": tasks.starter(task),
        "budget": limit or tasks.BUDGET[task],
        "rounds": rounds if speed else 0,
        "processor": processor() if speed else None,
        "offset": offset,
    }
    raw = run_guest(job)
    values, errors, plans, assets = [], [], [], []
    for i, (row, args) in enumerate(zip(raw["results"], levels, strict=True)):
        error = row.get("error")
        if error == "incorrect":
            error += f" at output {row['index']}" if row["index"] >= 0 else " output length"
        plan = row.get("plan")
        value = None
        if not error:
            try:
                value = judge.score(task, args, plan, answers[i] if speed else None)
                if speed:
                    value = row["ticks"]
                if task == "apple":
                    assets.append(judge.apple_assets(args, plan))
            except judge.Invalid as exc:
                error = str(exc)
        plans.append(plan)
        values.append(value)
        errors.append(error)
    gain = 1.0
    if any(errors):
        gain = 0.0
    elif ref is not None:
        if any(ref["errors"]) or len(ref["plans"]) != len(levels):
            raise ValueError("Invalid reference")
        if speed and rounds:
            if len(raw["trials"]) != rounds:
                raise RuntimeError("Missing timing trial")
            gain = median(a / b for a, b in raw["trials"])
        elif speed:
            raise ValueError("Missing paired timings")
        else:
            gain = geometric(ratio(task, b, s) for b, s in zip(ref["values"], values, strict=True))
    return {
        "gain": gain,
        "values": values,
        "errors": errors,
        "plans": plans,
        "assets": assets,
        "trials": raw["trials"],
        "meter": raw["meter"],
        "node": raw["version"],
        "stats": raw["stats"],
        "stops": [r.get("stopped", False) for r in raw["results"]],
        "work": [r["used"] for r in raw["results"]],
        "saves": [r.get("saves", 0) for r in raw["results"]],
    }


def reference(root, task, c):
    """Freeze the starter's correct plans before model testing begins."""
    inp = data.path(root, task, c)
    file = data.path(root / "reference", task, c)
    if file.exists():
        obj = data.read(file)
        if obj["input"] != data.fingerprint(inp) or obj["code"] != data.fingerprint(
            tasks.FILES / "starters" / f"{task}.js"
        ):
            raise ValueError("Reference mismatch")
        return obj
    result = grade(task, tasks.starter(task), data.read(inp))
    if any(result["errors"]):
        raise RuntimeError(f"Starter failed for {task} {c} {result['errors']}")
    result["input"] = data.fingerprint(inp)
    result["code"] = data.fingerprint(tasks.FILES / "starters" / f"{task}.js")
    data.save(file, result)
    return result
