"""Generate new levels using independent programs with no test-set examples or solved seeds."""

import json
import secrets
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory

from .setup import CACHE

TURNS = {"rail": 800, "apple": 500}
SIZE = 15


def args(name, source):
    """Parse and check the external generator output."""
    data = [list(map(int, r.split())) for r in source.read_text().splitlines()]
    if name == "same":
        if len(data) != SIZE or any(len(r) != SIZE or min(r) < 0 or max(r) > 4 for r in data):
            raise ValueError("SameGame dimensions or colors differ")
        return [data]
    if name == "rail":
        n, m, k, t = data[0]
        if (
            [n, t] != [50, TURNS[name]]
            or not (50 <= m <= 1600)
            or not (11000 <= k <= 20000)
            or len(data) != 1 + m
        ):
            raise ValueError("Unexpected Railway input")
        for row in data[1:]:
            a, b, x, y = row
            if min(row) < 0 or max(row) >= n or abs(a - x) + abs(b - y) <= 4:
                raise ValueError("Unexpected commuter")
        return [k, data[1:]]
    if name != "apple" or data[0] != [10, 4, TURNS[name], 1] or len(data) != 6:
        raise ValueError("Unexpected production input")
    if data[1][0] != 1 or data[2][0] != 1 or any(len(r) != 10 or min(r) < 1 for r in data[1:]):
        raise ValueError("Unexpected machine parameters")
    return [data[1], data[2:]]


def generate(game, count, folder):
    """Archive every draw before use, including the external generator seeds."""
    folder.mkdir(parents=True, exist_ok=False)
    seeds = [secrets.randbits(62) + 2**62 for _ in range(count)]
    (folder / "seeds.json").write_text(json.dumps(seeds))
    levels = []
    with TemporaryDirectory(prefix="fieldbench-") as tmp:
        parent = Path(tmp)
        (parent / "seeds").write_text("".join(str(s) + "\n" for s in seeds))
        if game != "same":
            run([CACHE / (game + "-gen"), parent / "seeds", "-d", parent], check=True)
        for i, seed in enumerate(seeds):
            if game == "same":
                generator = CACHE / "sgt/usr/games/sgt-samegame"
                # Random mode makes no guarantee that the board can be cleared.
                line = check_output([generator, "--generate", "1", f"15x15c5s2r#{seed}"], text=True)
                grid = [str(int(n) - 1) for n in line.split(":")[1].split(",")]
                level = "".join(" ".join(grid[r : r + SIZE]) + "\n" for r in range(0, len(grid), SIZE))
            else:
                level = (parent / f"{i:04d}.txt").read_text()
            file = folder / f"{i:04d}.txt"
            file.write_text(level)
            levels.append(args(game, file))
    if len(set(map(str, levels))) != count:
        raise ValueError("Repeated input from the game generator")
    return levels
