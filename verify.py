"""Recompute both score tables with just Python's standard library.

This verifies the public arithmetic and the links between entries, case sets
and measurements. A replay of private plans or model calls requires the
original private archive. This file imports no code from the judge.
"""

import argparse
import json
import re
import subprocess
from decimal import Decimal, localcontext
from hashlib import sha256
from math import floor, isclose, isfinite, log2, prod
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
AREAS = {
    "speed": ("reuse", "paths", "areas"),
    "planning": ("route", "shop", "mesh"),
    "services": ("backbone", "recover", "log"),
    "games": ("rail", "same", "apple"),
}
TASKS = tuple(t for group in AREAS.values() for t in group)
DRAWS = ("primary", "repeat")


def require(ok, label):
    """Fail on any missing measurement, even with Python optimization enabled."""
    if not ok:
        raise ValueError(label)


def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def valid_hash(text):
    return isinstance(text, str) and re.fullmatch("[a-f0-9]{64}", text) is not None


def geometric(values):
    """Multiply at high precision so the check is independent of log averaging."""
    values = list(values)
    require(values and all(v >= 0 for v in values), "Invalid ratio")
    return prod(values, start=Decimal(1)) ** (Decimal(1) / len(values))


def gain(task, row, reference):
    """One failing case scores zero for its entire load and build."""
    if any(row["errors"]):
        require(not row["trials"], "A failed program was timed")
        return Decimal(0)
    if task in AREAS["speed"]:
        pairs = row["trials"]
        require(
            len(pairs) == 7 and all(len(p) == 2 and all(type(x) is int and x > 0 for x in p) for p in pairs),
            "Bad timing pairs",
        )
        require(row["plan_hash"] == reference["plan_hash"], "Exact answer changed")
        return median(Decimal(a) / b for a, b in pairs)
    require(not row["trials"], "Unexpected timing pairs")
    pairs = zip(reference["values"], row["values"], strict=True)
    if task in AREAS["games"]:
        offset = int(task in ("same", "apple"))
        return geometric(Decimal(score + offset) / (base + offset) for base, score in pairs)
    return geometric(Decimal(base) / score for base, score in pairs)


def check_cases(task, row, count, budget):
    """Check case status, successful replay counts and raw harvest conversion."""
    keys = ("values", "errors", "stops", "saves", "work")
    require(
        not ({"plans", "cases", "ticket", "prompt"} & row.keys()) and valid_hash(row["plan_hash"]),
        "Unexpected public record",
    )
    require(all(len(row[k]) == count for k in keys), "Missing cases")
    successes = []
    for value, error, stop, saves, work in zip(*(row[k] for k in keys), strict=True):
        require(
            type(saves) is int and 0 <= saves <= 8 and (not saves or task not in AREAS["speed"]),
            "Bad save count",
        )
        require(
            type(stop) is bool and type(work) is int and work >= 0 and stop == (work > budget),
            "Bad work counter",
        )
        if error is not None:
            require(isinstance(error, str) and error and value is None, "A failure has a score")
        else:
            require(type(value) is int and value >= int(task not in AREAS["games"]), "Invalid score")
            require(not stop or saves > 0, "Budget exceeded without a saved plan")
            successes.append(value)
    require(row.get("checked", count) == len(successes), "Missing replay checks")
    if row.get("selection") == "missing":
        require(not successes and row["code"] == sha256(b"").hexdigest(), "Score for absent entry")
    if task == "apple":
        require(all(type(x) is int and x >= 0 for x in row["assets"]), "Invalid apple count")
        require(
            successes == [floor(100000 * log2(max(1, x)) + 0.5) for x in row["assets"]],
            "Apple points disagree with harvest",
        )
    else:
        require(row["assets"] == [], "Unexpected harvest")


def check_entries(folder, lock, lock_hash):
    """Bind every result to the planned model, build, source and selection rule."""
    file = folder / "entries.json"
    saved = read(file)
    require(saved["lock"] == lock_hash, "Programs belong to another study")
    require([r[:3] for r in saved["programs"]] == lock["order"], "Different order")
    entries = {(t, b, m): (code, method) for t, b, m, code, method in saved["programs"]}
    expected = {(t, b, m) for t in TASKS for b in range(3) for m in lock["models"]}
    require(set(entries) == expected and len(saved["programs"]) == len(expected), "Unbalanced study")
    prior = {(t, b, m): code for t, b, m, code in lock["prior"]}
    require(len(prior) == len(lock["prior"]) and prior.keys() <= entries.keys(), "Bad prior list")
    for key, (code, choice) in entries.items():
        require(valid_hash(code), "Invalid program hash")
        if key in prior:
            require(choice == "carried" and prior[key] == code, "Substituted program")
        else:
            require(choice in {"final", "draft1", "draft2", "missing"}, "Invalid selection")
            require((choice == "missing") == (code == sha256(b"").hexdigest()), "Absent entry mismatch")
    sessions = folder / "sessions.json"
    if sessions.exists():
        for record, expected_row in zip(read(sessions), saved["programs"], strict=True):
            require(
                [record[k] for k in ("task", "build", "model", "program", "selection")] == expected_row,
                "Session mismatch",
            )
            spec = lock["models"][record["model"]]
            require(
                record["executed_model"] == spec["model"] and record["effort"] in spec["options"].values(),
                "Different model setting",
            )
            require(
                0 <= record["practice_seconds"] <= record["seconds"] <= 1200 and len(record["practice"]) <= 2,
                "Session exceeded limits",
            )
            method = record["method"]
            if record["selection"] in ("final", "carried"):
                require(method in ("save", "keep1", "keep2"), "Invalid final method")
            if record["selection"] == "missing":
                require(
                    method == "missing" and record["seconds"] == 1200 and not record["practice"],
                    "Misclassified missing entry",
                )
            if method in ("keep1", "keep2"):
                require(len(record["practice"]) >= int(method[-1]), "Missing practice draft")
                require(
                    record["practice"][int(method[-1]) - 1]["sha256"] == record["program"], "Draft mismatch"
                )
            for attempt in record["practice"]:
                require(
                    valid_hash(attempt["sha256"]) and len(attempt["gains"]) == 2
                    and all(isfinite(g) and g >= 0 for g in attempt["gains"])
                    and all(type(attempt[k]) is int and 0 <= attempt[k] <= 4 for k in ("failed", "stops")),
                    "Invalid practice record",
                )
            rejected = record.get("practice_stdin_errors", 0)
            recovered = record.get("practice_reply_recovered", False)
            require(
                type(rejected) is int and rejected >= 0 and type(recovered) is bool
                and (not recovered or record["practice"]),
                "Invalid practice incident",
            )
            require(bool(record["extras"]) == bool(record["extra_commands"]), "Missing audit labels")
    return entries, digest(file)


def check_load(task, load, spec, lock, lock_hash, entries, stats):
    """Return the arithmetic mean of all build gains for each model, including zeroes."""
    ref = load["reference"]
    speed = task in AREAS["speed"]
    count = 32 if task in AREAS["games"] else 12
    config = lock["tasks"][task]
    require(count == spec["count"] and ref["input"] == spec["input"], "Workload mismatch")
    require(ref["code"] == lock["files"][f"field/starters/{task}.js"], "Starter changed")
    require(ref["gain"] == 1 and not any(ref["errors"]) and not ref["trials"], "Broken starter")
    if speed:
        require(ref["meter"] == lock["meter"], "Timer mismatch")
    exe = "node.exe" if speed and lock["meter"] == "cycles" else "node"
    require(ref["node"] == lock["node"][exe], "Runtime mismatch")
    check_cases(task, ref, count, config["work"])
    runs = load["runs"]
    special = {"control": (config["control_source"], f"choice{config['control']['mode']}")}
    if speed:
        # The reference binds the file. The measured program strips outer whitespace.
        starter = ROOT / "field" / "starters" / f"{task}.js"
        require(digest(starter) == ref["code"], "Wrong timing starter")
        source = starter.read_text(encoding="utf8").strip().encode()
        special["starter"] = (sha256(source).hexdigest(), "timer")
    require(set(runs) == set(lock["models"]) | set(special), "Missing model or control")
    means = {}
    for tag, builds in runs.items():
        require(len(builds) == (1 if tag in special else 3), "Missing builds")
        gains = []
        for b, row in enumerate(builds):
            key = (task, b, tag)
            origin = special[tag] if tag in special else entries[key]
            require((row["code"], row["selection"]) == origin, f"Different program for {key}")
            require(row["lock"] == lock_hash and row["input"] == spec["input"], "Wrong cases or lock")
            require(row["meter"] == ref["meter"] and row["node"] == ref["node"], "Incompatible runtime")
            require(
                type(row["checked"]) is int and stats.setdefault(row["code"], row["stats"]) == row["stats"],
                "Inconsistent program metadata",
            )
            check_cases(task, row, count, config["work"])
            value = gain(task, row, ref)
            require(
                isfinite(row["gain"]) and isclose(float(value), row["gain"], rel_tol=1e-12),
                f"Wrong gain for {key}",
            )
            gains.append(value)
        means[tag] = mean(gains)
    return means


def check_draw(draw, split, lock, lock_hash, entries, entries_hash, stats):
    """Each load contributes equally to its area. Each area contributes one quarter."""
    require(
        draw["split"] == split and draw["lock"] == lock_hash and draw["entries"] == entries_hash,
        "Mix of different draws",
    )
    require(set(draw["workloads"]) == set(TASKS), "Different task list")
    means = {}
    for task in TASKS:
        require(len(draw["workloads"][task]) == 2, "A workload is missing")
        means[task] = [
            check_load(task, load, spec, lock, lock_hash, entries, stats)
            for load, spec in zip(draw["workloads"][task], lock["tasks"][task][split], strict=True)
        ]
    table = {}
    for name in [*lock["models"], "control"]:
        areas = {
            area: geometric(row[name] for task in group for row in means[task])
            for area, group in AREAS.items()
        }
        table[name] = {**areas, "all": geometric(areas.values())}
    return table


def check_source(lock, rev):
    """Optionally verify the committed source blob hashes from a local Git clone."""
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", rev + "^{commit}"], cwd=ROOT, text=True
    ).strip()
    files = {k: v for k, v in lock["files"].items() if not k.startswith("runs/")}
    for name, want in files.items():
        obj = subprocess.check_output(["git", "cat-file", "blob", f"{revision}:{name}"], cwd=ROOT)
        require(sha256(obj).hexdigest() == want, f"Source mismatch at {name}")
    print(f"Matched {len(files)} source files at {revision}")


def supplement(folder, tag, files, lock, lock_hash, draws, stats):
    """Check one later entry using the original references and new paired timer checks."""
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,31}", tag), "Invalid entry name")
    require(tag not in {*lock["models"], "starter", "reference", "control"}, "Duplicate model")
    require(set(files) == {"registration", "entries", "sessions", *DRAWS}, "Incomplete file list")
    base = folder / tag
    for name, expected in files.items():
        require(digest(base / f"{name}.json") == expected, f"Changed {tag} {name}")
    registration = read(base / "registration.json")
    require(registration["parent"] == lock_hash, "Entry registered for a different study")
    require(
        registration["builds"] == 3 and registration["seconds"] == 1200 and registration["practice_checks"] == 2,
        "Different authoring limits",
    )
    spec = registration["model"]
    require(spec["options"] in ({"effort": "high"}, {"reasoningEffort": "high"}), "Different effort")
    study = {**lock, "models": {tag: spec}, "order": registration["order"], "prior": []}
    entries, entries_hash = check_entries(base, study, lock_hash)
    results = {}
    for split in DRAWS:
        added = read(base / f"{split}.json")
        require(set(added["workloads"]) == set(TASKS), "Different task list")
        for task, loads in added["workloads"].items():
            require(len(loads) == 2, "A workload is missing")
            for index, runs in enumerate(loads):
                original = draws[split]["workloads"][task][index]
                keys = {tag, "starter"} if task in AREAS["speed"] else {tag}
                require(set(runs) == keys, "Missing or extra measurements")
                loads[index] = {
                    "reference": original["reference"],
                    "runs": {**runs, "control": original["runs"]["control"]},
                }
        scores = check_draw(added, split, study, lock_hash, entries, entries_hash, stats)
        results[split] = scores[tag]
        draws[split].setdefault("additional_timers", {})[tag] = [
            block["runs"]["starter"][0]["gain"]
            for task in AREAS["speed"] for block in added["workloads"][task]
        ]
        for task, loads in added["workloads"].items():
            for original, checked in zip(draws[split]["workloads"][task], loads, strict=True):
                original["runs"][tag] = checked["runs"][tag]
    return spec, read(base / "sessions.json"), results


def verified_study(folder, source=None):
    """Check the registered comparison first, then attach later measurements in memory."""
    lock_file = folder / "study-lock.json"
    lock, lock_hash = read(lock_file), digest(lock_file)
    require(lock["edition"] == 2 and lock["builds"] == 3 and lock["timing_pairs"] == 7, "Unknown design")
    require(lock["models"] and set(lock["tasks"]) == set(TASKS), "Incomplete design")
    hashes = [
        v["input"] for t in TASKS for split in ("practice", "trial", *DRAWS) for v in lock["tasks"][t][split]
    ]
    require(
        len(hashes) == len(set(hashes)) == 96 and all(map(valid_hash, hashes)), "Duplicate or missing batch"
    )
    if source:
        check_source(lock, source)
    entries, entries_hash = check_entries(folder, lock, lock_hash)
    stats = {}
    with localcontext() as ctx:
        ctx.prec = 48
        draws = {split: read(folder / f"{split}.json") for split in DRAWS}
        tables = {
            split: check_draw(draws[split], split, lock, lock_hash, entries, entries_hash, stats)
            for split in DRAWS
        }
        sessions = read(folder / "sessions.json") if (folder / "sessions.json").exists() else []
        manifest = folder / "additions.json"
        if manifest.exists():
            require(sessions, "Missing original session records")
            for tag, files in read(manifest).items():
                model, receipts, scores = supplement(folder, tag, files, lock, lock_hash, draws, stats)
                lock["models"][tag] = model
                sessions.extend(receipts)
                for split in DRAWS:
                    tables[split][tag] = scores[split]
    return lock["models"], sessions, draws, tables


def verify(folder, source=None):
    """Return the two verified score tables, including any later models."""
    return verified_study(folder, source)[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=ROOT / "results")
    parser.add_argument("--source", help="also compare the source files at this Git revision")
    args = parser.parse_args()
    results = verify(args.directory, args.source)
    for split, rows in results.items():
        print(f"{split:<16}" + "".join(f"{field:>12}" for field in [*AREAS, "all"]))
        for tag, row in sorted(rows.items(), key=lambda pair: -pair[1]["all"]):
            print(f"{tag:<16}" + "".join(f"{v:11.4f}x" for v in row.values()))
    print("Verified both tables against the published measurements.")


if __name__ == "__main__":
    main()
