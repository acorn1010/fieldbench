"""Create all four input splits, then check and seal one reference program per task."""

from . import audit, controls, data, runner

SPLITS = ("trial", "practice", "primary", "repeat")


def prepare():
    """Resume only previously completed draws. Preserve the input files on interruption."""
    root = data.ROOT
    if (root / "tickets.json").exists():
        raise ValueError("A study has already been registered")
    for split in SPLITS:
        folder = root / split
        counts = {t: data.PRACTICE for t in data.TASKS} if split in ("trial", "practice") else data.HIDDEN
        if not folder.exists():
            data.draw(folder, counts)
        if not (folder / "complete.json").exists() or data.read(folder / "complete.json") != counts:
            raise ValueError(f"Incomplete draw in {folder}. Keep it separate and start a fresh study.")
        for task in data.TASKS:
            for c in (0, 1):
                case = data.path(folder, task, c)
                levels = data.read(case)
                grade = runner.reference(folder, task, c)
                if len(levels) != counts[task] or audit.verify(task, levels, grade) != len(levels):
                    raise ValueError(f"Invalid starter for {task}")
            print(split, task, "verified", flush=True)
    for task in data.TASKS:
        file = root / "calibration" / (task + ".json")
        if not file.exists():
            data.save(file, controls.calibrate(task))
        if data.read(file)["mode"] != controls.pick(data.read(file)["gains"]):
            raise ValueError(f"Mismatched practice selection for {task}")


if __name__ == "__main__":
    prepare()
