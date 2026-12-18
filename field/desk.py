"""Expose public instructions and two practice attempts. This interface never grades hidden data.

Tickets route each cooperative author's commands to their own spool. They
are not an OS security boundary. No code submitted here runs in the host.
"""

import fcntl
import sys
import time
from hashlib import sha256

from . import data, runner, tasks


class Rejected(Exception):
    """Give a short actionable response without disclosing private file locations."""


def practice(root, task, code):
    """Expose only practice results. Keep cycle measurements serial across authors."""
    lines = []
    with (root / "measurement.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for c in (0, 1):
            levels = data.read(data.path(root / "practice", task, c))
            ref = data.read(data.path(root / "practice" / "reference", task, c))
            grade = runner.grade(task, code, levels, ref, rounds=3)
            speed = task in data.AREAS["speed"]
            lines.append(
                f"{data.NAMES[task][c + 1]} gain {grade['gain']:.5f}x relative to starter, larger is better"
            )
            if grade["trials"]:
                lines.append(
                    "Paired " + grade["meter"] + " [starter, yours] " + data.compact(grade["trials"])
                )
            for idx, value in enumerate(grade["values"]):
                error = grade["errors"][idx]
                info = f"case {idx + 1} used {grade['work'][idx]}/{tasks.BUDGET[task]} work, saves {grade['saves'][idx]}"
                if grade["stops"][idx]:
                    info += " (exhausted)"
                if error:
                    info += f" failed {error}"
                elif not speed:
                    info += f", your objective {value}, starter {ref['values'][idx]}"
                    if task == "apple" and all(not e for e in grade["errors"]):
                        info += f", your exact harvest {grade['assets'][idx]}"
                else:
                    info += ", correct"
                lines.append(info)
    return "\n".join(lines)


def _attempt(root, token):
    for row in data.read(root / "tickets.json"):
        if row[0] == token:
            return row[1], root / "submissions" / token
    raise Rejected("Unknown ticket.")


def submission(root, token):
    """Take the final submission, else the last practice draft, never the better hidden score."""
    _, seat = _attempt(root, token)
    for key in ["final", "draft2", "draft1"]:
        path = seat / (key + ".json")
        if path.exists():
            return data.read(path)["code"], key
    return "", "missing"


def execute(root, token, verb, code):
    """Open once and commit a single immutable file. Measure time from the first brief."""
    task, seat = _attempt(root, token)
    seat.mkdir(parents=True, exist_ok=True)
    start = seat / "start.json"
    final = seat / "final.json"
    with (seat / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        now = time.time()
        if final.exists():
            raise Rejected("Already submitted. No further changes.")
        if verb == "brief" and not start.exists():
            data.save(start, now)
        if not start.exists():
            raise Rejected("First run brief.")
        seconds = now - data.read(start)
        if seconds > tasks.LIMIT_MINUTES * 60:
            raise Rejected("Time limit reached. The last practice submission, if present, stands.")
        if verb == "brief":
            return data.read(root / "public" / (task + ".json"))
        if verb in {"test", "save"} and (not code.strip() or len(code.encode()) > tasks.MAX_BYTES):
            raise Rejected("Supply 1..65536 bytes of raw JavaScript on stdin.")
        if verb == "test":
            for i in range(1, tasks.ATTEMPTS + 1):
                draft = seat / f"draft{i}.json"
                report = seat / f"feedback{i}.json"
                if report.exists():
                    continue
                if draft.exists():
                    if data.read(draft)["code"] != code:
                        raise Rejected("Retry the incomplete practice check with the identical draft.")
                else:
                    data.save(draft, {"seconds": seconds, "code": code})
                result = practice(root, task, code)
                data.save(report, result)
                remaining = max(0, int(tasks.LIMIT_MINUTES * 60 - (time.time() - data.read(start))))
                return f"Practice {i} of {tasks.ATTEMPTS}, keep{i} to submit this version. About {remaining} seconds left.\n{result}"
            raise Rejected("Both tests used. Choose keep1, keep2 or save.")
        if verb in ("keep1", "keep2"):
            path = seat / f"draft{verb[-1]}.json"
            if not path.exists():
                raise Rejected("That practice draft does not exist.")
            code = data.read(path)["code"]
        elif verb != "save":
            raise Rejected("Choose brief, test, save, keep1 or keep2.")
        digest = sha256(code.encode()).hexdigest()
        data.save(final, {"seconds": seconds, "verb": verb, "code": code, "sha256": digest})
        return f"SAVED {digest[:12]}"


def main():
    """Provide the solver commands. Reject invalid arguments before reading any files."""
    if len(sys.argv) != 3:
        raise Rejected("Expected a ticket and a command.")
    token, verb = sys.argv[1:]
    code = sys.stdin.buffer.read(tasks.MAX_BYTES + 1).decode("utf8") if verb in {"test", "save"} else ""
    print(execute(data.ROOT, token, verb, code))


if __name__ == "__main__":
    try:
        main()
    except Rejected as exc:
        print(str(exc))
        sys.exit(1)
    except Exception:  # noqa: BLE001 - never disclose a private traceback to a contestant
        print("Runner unavailable. Report the infrastructure error to the coordinator.")
        raise SystemExit(2) from None
