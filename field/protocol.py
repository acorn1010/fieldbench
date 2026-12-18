"""Register a paired experiment. This module does not contact any model provider."""

import argparse
import random
import re
import secrets
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from subprocess import check_output

from . import controls, data, runner, tasks
from .data import ROOT, TASKS, compact, fingerprint, path, read, save
from .prepare import SPLITS

BUILDS = 3
LOCK = ROOT / "lock.json"
MODELS = read(Path("study.json"))
START = "You are an independent benchmark contestant. Run only this shell command first and follow the printed instructions. No other tools, files, agents or network. Return only the SAVED receipt or an infrastructure error.\n"
CODE = (
    "audit",
    "controls",
    "data",
    "desk",
    "evaluate",
    "judge",
    "prepare",
    "protocol",
    "runner",
    "scores",
    "tasks",
)


def digest(text):
    return sha256(text.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def tickets():
    """Randomize task order per build. Rotate model order within each block."""
    result = []
    rng = random.SystemRandom()
    models = list(MODELS)
    require(
        models
        and all(
            re.fullmatch("[a-z0-9][a-z0-9-]{0,31}", m) and m not in ("control", "starter", "reference")
            for m in models
        ),
        "Use short model tags. The names control, starter and reference are reserved.",
    )
    for b in range(BUILDS):
        order = list(TASKS)
        rng.shuffle(order)
        rng.shuffle(models)
        for j, task in enumerate(order):
            k = j % len(models)
            for m in models[k:] + models[:k]:
                result.append([secrets.token_hex(8), task, b, m])
    require(len({t[0] for t in result}) == len(result), "Duplicate ticket")
    return result


def imported():
    """Only unchanged problems can use a signed-off program from an earlier edition."""
    file = ROOT / "carry.json"
    if not file.exists():
        return {}
    rows = read(file)["entries"]
    out = {}
    for r in rows:
        t, b, m = r["task"], r["build"], r["model"]
        require(
            t in TASKS and t not in ("mesh", "backbone") and b in range(BUILDS) and m in MODELS,
            "Invalid prior entry",
        )
        require(
            r["executed_model"] == MODELS[m]["model"] and digest(r["code"]) == r["program"],
            "Prior identity mismatch",
        )
        require((t, b, m) not in out, "Duplicate prior entry")
        out[t, b, m] = r
    return out


def sources():
    """Commit only the code and artifacts that define the task, measurement and score."""
    files = [Path(f"field/{name}.py") for name in CODE]
    for pattern in (
        "field/*/*.js",
        "arcade/*.py",
        "arcade/*.java",
        "jscheck/*.mjs",
        "jscheck/package*.json",
        "native/*.cpp",
        "native/*.java",
    ):
        files.extend(Path(".").glob(pattern))
    files.extend([Path("study.json"), Path("PROTOCOL.md")])
    pins = [
        data.SOURCE / f
        for f in (
            "ycsb-core.jar",
            "ycsb-bin/Trace.class",
            "workloada",
            "workloadc",
            "arcade/rail-gen",
            "arcade/rail-score",
            "arcade/apple-gen",
            "arcade/apple-score",
            "arcade/sgt/usr/games/sgt-samegame",
        )
    ]
    pins.extend((data.SOURCE / "arcade/java").rglob("*.class"))
    require((data.SOURCE / "arcade/java/SameReplay.class") in pins, "Missing referee")
    if runner.meter() == "cycles":
        pins.append(Path("runs/tools/cycles/cycles.node"))
    elif runner.meter() == "thread-ns":
        pins.append(Path("runs/tools/thread.node"))
    return {str(p): fingerprint(p) for p in sorted(files + pins)}


def case_id(task, args):
    """Treat the same game board under different turn limits as a duplicate."""
    if task in data.AREAS["games"]:
        args = args[:-2]
    return digest(compact(args))


def inputs():
    """Verify the private snapshots, control selection and disjoint case assignments."""
    seen = set()
    result = {}
    for t in TASKS:
        text = tasks.public(t, runner.meter())
        require(text == read(ROOT / "public" / (t + ".json")), "Changed brief")
        cal = read(ROOT / "calibration" / (t + ".json"))
        require(cal["mode"] == controls.pick(cal["gains"]), "Unexpected control")
        result[t] = {
            "prompt": digest(text),
            "work": tasks.BUDGET[t],
            "control": cal,
            "control_source": digest(controls.source(t, cal["mode"])),
        }
        for split in SPLITS:
            folder = ROOT / split
            n = data.PRACTICE if split in ("trial", "practice") else data.HIDDEN[t]
            parts = []
            for c in (0, 1):
                case = path(folder, t, c)
                ref = path(folder / "reference", t, c)
                batch, base = read(case), read(ref)
                require(
                    len(batch) == len(base["plans"]) == n and not any(base["errors"]), "Invalid reference"
                )
                require(
                    base["input"] == fingerprint(case)
                    and base["code"] == fingerprint(tasks.FILES / "starters" / (t + ".js")),
                    "Reference drift",
                )
                if t in data.AREAS["speed"]:
                    require(base["meter"] == runner.meter(), "Timer changed")
                for args in batch:
                    identity = case_id(t, args)
                    require(identity not in seen, f"Repeated input {t}")
                    seen.add(identity)
                parts.append({"count": n, "input": base["input"], "reference": fingerprint(ref)})
            result[t][split] = parts
    return result


def contents():
    """The public lock has no tickets, private command paths, prompts with secrets or test inputs."""
    prior = imported()
    order = read(ROOT / "order.json")
    expected = {(t, b, m) for t in TASKS for b in range(BUILDS) for m in MODELS}
    require(
        {tuple(row[1:]) for row in order} == expected and len(order) == len(expected), "Unbalanced schedule"
    )
    fresh = [row for row in order if tuple(row[1:]) not in prior]
    require(fresh == read(ROOT / "tickets.json"), "Assignment changed")
    spec = read(ROOT / "command.json")
    prompts = [START + spec + " " + token + " brief" for token, *_ in fresh]
    require(prompts == read(ROOT / "prompts.json"), "Wrong initial request")
    tools = ["node", "node.exe"] if runner.meter() == "cycles" else ["node"]
    return {
        "edition": 2,
        "models": MODELS,
        "builds": BUILDS,
        "order": [x[1:] for x in order],
        "prior": [[*k, v["program"]] for k, v in sorted(prior.items())],
        "prior_archive": read(ROOT / "carry.json")["archive"] if prior else None,
        "start": START + "<command> <ticket> brief",
        "prompt_list": fingerprint(ROOT / "prompts.json"),
        "tickets": fingerprint(ROOT / "tickets.json"),
        "tasks": inputs(),
        "files": sources(),
        "meter": runner.meter(),
        "timing_pairs": tasks.REPEATS,
        "processor": runner.processor(),
        "node": {exe: check_output([exe, "--version"], text=True).strip() for exe in tools},
        "packages": {p: version(p) for p in ("networkx", "numpy", "scipy", "job-shop-lib", "wfcommons")},
    }


def verify():
    require(compact(read(LOCK)) == compact(contents()), "Protocol mismatch")


def freeze(command):
    """Give every new session one prompt and an opaque, unique submission route."""
    require(not LOCK.exists() and not (ROOT / "submissions").exists(), "Already registered or started")
    for t in TASKS:
        file = ROOT / "public" / (t + ".json")
        if not file.exists():
            save(file, tasks.public(t, runner.meter()))
    if not (ROOT / "order.json").exists():
        order = tickets()
        prior = imported()
        fresh = [row for row in order if tuple(row[1:]) not in prior]
        save(ROOT / "order.json", order)
        save(ROOT / "tickets.json", fresh)
        save(ROOT / "command.json", command)
        save(ROOT / "prompts.json", [START + command + " " + row[0] + " brief" for row in fresh])
    save(LOCK, contents())
    verify()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "verify"], default="verify", nargs="?")
    parser.add_argument("--command", default="python -m field.desk")
    args = parser.parse_args()
    if args.action == "freeze":
        freeze(args.command)
    else:
        verify()
    print("Verified", LOCK, fingerprint(LOCK))
