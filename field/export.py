"""Export a completed study without publishing solver code, inputs or plans.

Run with python -m field.export after both draws. The directory is separate
from the published study so a new study cannot overwrite those numbers.
"""

import argparse
from pathlib import Path

from . import audit, data, evaluate, protocol, scores
from .data import ROOT, TASKS, fingerprint, path, read, save
from .protocol import require


def grade(folder, task, load, model, build, source, selection, levels, replay):
    """Check identity before attaching numbers to any model or control."""
    row = read(path(folder / "measurements" / model / str(build), task, load))
    require(row["lock"] == fingerprint(protocol.LOCK), "Different study")
    require(row["code"] == protocol.digest(source) and row["selection"] == selection, "Different entry")
    require(row["input"] == fingerprint(path(folder, task, load)), "Different input")
    if replay:
        require(audit.verify(task, levels, row) == row["checked"], "Independent replay failed")
    return evaluate.project(row)


def export_draw(split, entries, replay=True):
    """Use the same case order for the starter, timing check, preset and all authors."""
    folder = ROOT / split
    workloads = {}
    for task in TASKS:
        rows = []
        for load in range(2):
            levels = read(path(folder, task, load))
            starter = read(path(folder / "reference", task, load))
            if replay:
                require(audit.verify(task, levels, starter) == len(levels), "Invalid starter")
            groups = {k: [] for k in [*protocol.MODELS, "control"]}
            if task in data.AREAS["speed"]:
                groups["starter"] = []
            for model, builds in groups.items():
                for build in range(protocol.BUILDS if model in protocol.MODELS else 1):
                    source, selection = entries[task, build, model]
                    builds.append(grade(folder, task, load, model, build, source, selection, levels, replay))
            rows.append({"reference": evaluate.project(starter), "runs": groups})
        workloads[task] = rows
        print(split, task, "checked", flush=True)
    return {
        "split": split,
        "lock": fingerprint(protocol.LOCK),
        "entries": fingerprint(ROOT / "programs.json"),
        "workloads": workloads,
    }


def matrix(draw, model):
    """Read two gains per build, preserving the association across loads."""
    return {
        task: list(zip(*[[v["gain"] for v in row["runs"][model]] for row in loads], strict=True))
        for task, loads in draw["workloads"].items()
    }


def write_once(file, obj):
    """Allow a repeat check to confirm data, without overwriting any record."""
    if file.exists():
        require(file.read_text() == data.compact(obj) + "\n", f"Output changed at {file}")
    else:
        save(file, obj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "numbers")
    parser.add_argument(
        "--skip-replay", action="store_true", help="reuse the independent checks made during grading"
    )
    args = parser.parse_args()
    protocol.verify()
    entries = evaluate.sealed() | evaluate.baselines()
    write_once(args.output / "study-lock.json", read(protocol.LOCK))
    write_once(args.output / "entries.json", read(ROOT / "programs.json"))
    for split in ("primary", "repeat"):
        draw = export_draw(split, entries, replay=not args.skip_replay)
        write_once(args.output / (split + ".json"), draw)
        for model in [*protocol.MODELS, "control"]:
            print(model, scores.index(matrix(draw, model)))
    protocol.verify()
    evaluate.sealed()


if __name__ == "__main__":
    main()
