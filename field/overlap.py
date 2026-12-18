"""Check for repeated inputs and common graph layouts without publishing any inputs."""

import argparse
from pathlib import Path

from . import data, protocol
from .data import ROOT, TASKS, compact, fingerprint, path, read

STRUCTURES = ("paths", "shop", "mesh", "backbone", "recover")


def structure(task, args):
    """Ignore costs. Keep site IDs, machine sequences or labeled dependencies."""
    if task == "recover":
        return tuple(tuple(sorted(parents)) for _, _, parents in args[0])
    if task == "shop":
        return tuple(tuple(machine for machine, _ in job) for job in args[0])
    if task in ("paths", "mesh", "backbone"):
        # Ignore direction as well as demand when comparing mesh layouts.
        edges = tuple(sorted((min(u, v), max(u, v)) for u, v, *_ in args[1]))
        return args[0], edges
    raise ValueError(task)


def compare(shapes):
    """Count cases with any earlier match. Each case contributes at most once per column."""
    example = set(shapes["example"])
    practice = set(shapes["practice"])
    primary = set(shapes["primary"])
    rows = {}
    for split in ("primary", "repeat"):
        values = shapes[split]
        rows[split] = {
            "cases": len(values),
            "distinct": len(set(values)),
            "match_example": sum(x in example for x in values),
            "match_practice": sum(x in practice for x in values),
        }
    rows["repeat"]["match_primary"] = sum(x in primary for x in shapes["repeat"])
    return rows


def inputs(task, load):
    examples = read(Path("examples") / (task + ".json"))
    if len(examples) != 2:
        raise ValueError("Missing public example")
    return {
        "example": [examples[load]],
        **{s: read(path(ROOT / s, task, load)) for s in protocol.SPLITS},
    }


def check(output):
    """Audit the two draws, trial and practice inputs, and all public examples."""
    protocol.verify()
    seen = set()
    trips = set()
    totals = {"example": 0, **dict.fromkeys(protocol.SPLITS, 0)}
    layouts = {}
    for task in TASKS:
        for load in (0, 1):
            batches = inputs(task, load)
            for split, batch in batches.items():
                totals[split] += len(batch)
                for args in batch:
                    identity = protocol.case_id(task, args)
                    if identity in seen:
                        raise ValueError(f"Repeated {task} input on {split}")
                    seen.add(identity)
                    if task in ("areas", "rail"):
                        # Both generators use commuter lists. Ignore starting cash, queries and order.
                        key = protocol.digest(compact(sorted(args[0 if task == "areas" else 1])))
                        if key in trips:
                            raise ValueError("Repeated commuter list")
                        trips.add(key)
            if task in STRUCTURES:
                shapes = {s: [structure(task, args) for args in batch] for s, batch in batches.items()}
                layouts.setdefault(task, []).append(compare(shapes))
    result = {
        "lock": fingerprint(protocol.LOCK),
        "examples": {t: fingerprint(Path("examples") / (t + ".json")) for t in TASKS},
        "cases": totals,
        "unique_inputs": len(seen),
        "unique_trip_lists": len(trips),
        "layouts": layouts,
    }
    file = output / "overlap.json"
    if file.exists():
        if read(file) != result:
            raise ValueError("Input overlap report changed")
    else:
        data.save(file, result)
    print(len(seen), "distinct inputs,", len(trips), "distinct commuter lists")
    print("Compared", sum(map(len, layouts.values())), "sets of graph layouts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "numbers")
    check(parser.parse_args().output)
