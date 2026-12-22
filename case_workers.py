"""Split only independent untimed cases. Keep every timed run on the original path."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
import json
import subprocess

from field import data, runner
from field.protocol import require


def run_group(process, part):
    """Communicate on separate pipes so a full output pipe cannot block another guest."""
    size = len(part["cases"])
    output, error = process.communicate(data.compact(part), timeout=120 + size * 60)
    if process.returncode:
        raise RuntimeError(f"Runner failed with {process.returncode} {error[-500:]}")
    raw = json.loads(output)
    require(not raw["trials"] and len(raw["results"]) == size, "Incomplete untimed results")
    return raw


def split_cases(job, workers):
    """Preserve the original case order and terminate the entire group on a host error."""
    require(not job["speed"] and not job["answers"] and not job["rounds"], "Cannot split timing trials")
    cases = job["cases"]
    count = min(len(cases), workers)
    results = [None] * len(cases)
    metadata = None
    processes = []
    with ThreadPoolExecutor(max_workers=count) as pool:
        try:
            futures = {}
            for start in range(count):
                part = {**job, "cases": cases[start::count]}
                proc = subprocess.Popen(
                    ["node", "jscheck/field.mjs"],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                processes.append(proc)
                futures[pool.submit(run_group, proc, part)] = start
            for future in as_completed(futures):
                raw = future.result()
                results[futures[future]::count] = raw.pop("results")
                if metadata is None:
                    metadata = raw
                require(metadata == raw, "Different guest versions or program statistics")
        finally:
            # The hardware monitor raises on the main thread. Kill any other guest immediately.
            for process in processes:
                if process.poll() is None:
                    process.kill()
            for process in processes:
                process.wait()
    return {**metadata, "results": results}


@contextmanager
def case_workers(count):
    """Keep a single ordered stream of workloads and the registered double execution."""
    require(type(count) is int and 1 <= count <= 6, "Invalid CPU worker count")
    original = runner.run_guest

    def dispatch(job):
        if count == 1 or job["speed"] or len(job["cases"]) < 2:
            return original(job)
        return split_cases(job, count)

    try:
        runner.run_guest = dispatch
        yield
    finally:
        runner.run_guest = original


def main():
    """Run the existing evaluation command with a bounded number of untimed workers."""
    import argparse
    import sys
    from field import evaluate

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("controls", "models"))
    parser.add_argument("--workers", type=int, choices=range(1, 7), required=True)
    args = parser.parse_args()
    sys.argv[1:] = [args.phase]
    with case_workers(args.workers):
        evaluate.main()


if __name__ == "__main__":
    main()
