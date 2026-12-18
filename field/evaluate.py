"""Score local plans under the locked protocol. No network or model calls.

Run controls first. Judge completed sessions in the recorded order and rerun
untimed calls in fresh guests. A broken reference or replay stops the process.
Private artifacts contain the full programs and plans for later verification.
"""

import argparse
import fcntl
from hashlib import sha256

from . import audit, controls, data, desk, protocol, runner, tasks
from .data import ROOT, TASKS


def project(row):
    """Remove private plans, leave their hash and all numbers required for recomputation."""
    public = {k: v for k, v in row.items() if k != "plans"}
    public["plan_hash"] = sha256(data.compact(row["plans"]).encode()).hexdigest()
    return public


def same_output(first, second):
    """Require exact reproduction of all outputs, work counts, exits and scores."""
    for field in ("values", "assets", "errors", "plans", "work", "saves", "stops", "node"):
        if first[field] != second[field]:
            raise RuntimeError(f"Repeated execution changed {field}")


def programs():
    """Check every entry. A still-open session must never be graded provisionally."""
    import time

    registry = protocol.imported()
    out = {}
    for token, task, build, model in data.read(ROOT / "order.json"):
        key = task, build, model
        if key in registry:
            row = registry[key]
            out[key] = row["code"], "carried"
            continue
        folder = ROOT / "submissions" / token
        if not (folder / "start.json").exists():
            raise RuntimeError(f"Missing session {key}")
        code, selection = desk.submission(ROOT, token)
        limit = tasks.LIMIT_MINUTES * 60
        if selection != "final" and time.time() - data.read(folder / "start.json") <= limit:
            raise RuntimeError(f"Still open {key}")
        if selection == "missing":
            if not (folder / "expired.json").exists():
                raise RuntimeError(f"Confirm no program after expiry for {key}. Check the provider first.")
        else:
            artifact = data.read(folder / (selection + ".json"))
            protocol.require(0 <= artifact["seconds"] <= limit, "Late program")
            if selection == "final":
                protocol.require(protocol.digest(code) == artifact["sha256"], "Corrupt receipt")
                if artifact["verb"].startswith("keep"):
                    draft = data.read(folder / f"draft{artifact['verb'][-1]}.json")
                    protocol.require(draft["code"] == code, "Kept the wrong draft")
        out[key] = code, selection
    return out


def sealed(create=False):
    """Require the complete study before exposing either hidden set to solver code."""
    rows = programs()
    commitment = {
        "lock": data.fingerprint(protocol.LOCK),
        "programs": [[*key, protocol.digest(code), choice] for key, (code, choice) in rows.items()],
    }
    file = ROOT / "programs.json"
    if create:
        data.save(file, commitment)
    protocol.require(data.read(file) == commitment, "Entry changed after the lock")
    return rows


def baselines():
    rows = {}
    for task in TASKS:
        variant = data.read(ROOT / "calibration" / (task + ".json"))["mode"]
        rows[task, 0, "control"] = controls.source(task, variant), f"choice{variant}"
        if task in data.AREAS["speed"]:
            rows[task, 0, "starter"] = tasks.starter(task), "timer"
    return rows


def measure(split, key, code, choice):
    """Save each workload only after the independent checker accepts the measurements."""
    name, build, model = key
    source = protocol.digest(code)
    folder = ROOT / split
    target = folder / "measurements" / model / str(build)
    for c in (0, 1):
        file = data.path(target, name, c)
        case = data.path(folder, name, c)
        ref = runner.reference(folder, name, c)
        identity = {
            "code": source,
            "selection": choice,
            "input": data.fingerprint(case),
            "lock": data.fingerprint(protocol.LOCK),
        }
        if file.exists():
            saved = data.read(file)
            protocol.require(identity.items() <= saved.items(), "Stored grade mismatch")
            continue
        levels = data.read(case)
        grade = runner.grade(
            name, code, levels, ref, rounds=tasks.REPEATS, offset=build + c + int(split == "repeat")
        )
        if name not in data.AREAS["speed"]:
            same_output(grade, runner.grade(name, code, levels, ref))
        protocol.require(grade["node"] == ref["node"] and grade["meter"] == ref["meter"], "Guest changed")
        grade.update(**identity, checked=audit.verify(name, levels, grade))
        data.save(file, grade)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["controls", "seal", "models"])
    options = parser.parse_args()
    protocol.verify()
    if options.phase == "seal":
        print("Sealed", len(sealed(create=True)), "programs")
        return
    rows = baselines() if options.phase == "controls" else sealed()
    with (ROOT / "measurement.lock").open("a") as lock:
        for split in ("primary", "repeat"):
            order = list(rows)
            if split == "repeat":
                order.reverse()
            for i, key in enumerate(order, 1):
                fcntl.flock(lock, fcntl.LOCK_EX)
                try:
                    measure(split, key, *rows[key])
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
                print(split, i, "of", len(order), *key, "checked", flush=True)
    protocol.verify()
    if options.phase == "models":
        sealed()


if __name__ == "__main__":
    main()
