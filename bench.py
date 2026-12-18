"""Try a solver on two public examples. No model access, private archive or Python packages needed."""

import argparse
import sys
from pathlib import Path

from field import controls, data, runner, tasks


def example(task, source):
    """Return one host-checked result per example, with independent baseline measurements."""
    inputs = data.read(Path("examples") / (task + ".json"))
    for c, args in enumerate(inputs):
        base = runner.grade(task, tasks.starter(task), [args])
        if any(base["errors"]):
            raise RuntimeError(f"Broken public starter for {task}")
        result = runner.grade(task, source, [args], base, rounds=3)
        yield data.NAMES[task][c + 1], base, result


def show(task, source):
    """Display raw objective values next to the ratio to aid debugging."""
    print(data.NAMES[task][0])
    valid = True
    for label, base, trial in example(task, source):
        error = trial["errors"][0]
        cost = f"{trial['work'][0]:,} interrupts"
        if trial["stops"][0]:
            cost += ", stopped"
        if error:
            print(f"  {label}   failed ({error})   {cost}")
            valid = False
            continue
        if task in data.AREAS["speed"]:
            detail = f"{trial['meter']}  {trial['trials']} [starter, yours]"
        else:
            detail = f"starter {base['values'][0]:,}   yours {trial['values'][0]:,}"
            if task == "apple":
                detail += f"   harvest {trial['assets'][0]:,}"
        print(f"  {label}   {trial['gain']:.3f}×   {detail}   {cost}")
    return valid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("list", help="show tasks and conditions")
    commands.add_parser("smoke", help="check every starter on the public examples")
    for action in ("brief", "starter", "run"):
        sub = commands.add_parser(action)
        sub.add_argument("task", choices=data.TASKS)
        if action == "run":
            group = sub.add_mutually_exclusive_group()
            group.add_argument("file", nargs="?", type=Path, help="JavaScript solver file, or - for stdin")
            group.add_argument("--control", type=int, choices=(1, 2), help="try a preset variant")
    args = parser.parse_args()
    if args.action == "list":
        for area, group in data.AREAS.items():
            for task in group:
                title, a, b = data.NAMES[task]
                print(f"{area:10} {task:10} {title:22} {a} / {b}")
        return 0
    if args.action == "brief":
        prefix = tasks.public(args.task, runner.meter()).split(" Practice uses two separate inputs", 1)[0]
        print(
            prefix
            + "\n\nPublic demo only. Use python bench.py run "
            + args.task
            + " solver.js to try a solution."
        )
        return 0
    if args.action == "starter":
        print(tasks.starter(args.task))
        return 0
    print("Public examples only. One case per load. Results are for debugging.")
    if args.action == "smoke":
        outcomes = [show(t, tasks.starter(t)) for t in data.TASKS]
        return 0 if all(outcomes) else 1
    if args.file is None:
        code = controls.source(args.task, args.control or 0)
    else:
        code = sys.stdin.read() if str(args.file) == "-" else args.file.read_text(encoding="utf8")
    if not 0 < len(code.encode()) <= tasks.MAX_BYTES:
        parser.error("Supply between 1 and 65536 bytes of JavaScript.")
    return 0 if show(args.task, code) else 1


if __name__ == "__main__":
    raise SystemExit(main())
