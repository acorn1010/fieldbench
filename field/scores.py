"""Score equal-weight workloads on a ratio scale. Resample whole tasks, then independent builds.

The interval estimates variation in this pilot. It cannot identify systematic
bias from the task selection, agent harness or instruction style.
"""

from math import isfinite
from statistics import mean

import numpy as np

from .data import AREAS, TASKS
from .runner import geometric

SAMPLES = 20000
SEED = 20261218
MARGIN = 1.05


def index(matrix):
    """Average independent builds before mixing workloads, tasks or areas."""
    result = {}
    for name, group in AREAS.items():
        terms = []
        for t in group:
            rows = matrix[t]
            if not rows or any(len(r) != 2 or any(v < 0 or not isfinite(v) for v in r) for r in rows):
                raise ValueError("Expected all planned builds and both conditions")
            terms.extend(map(mean, zip(*rows, strict=True)))
        result[name] = geometric(terms)
    result["all"] = geometric(result.values())
    return result


def _array(matrix):
    if set(matrix) != set(TASKS) or any(len(matrix[t]) != 3 for t in TASKS):
        raise ValueError("Three independent builds per task required")
    return np.asarray([matrix[k] for k in TASKS], dtype=float)


def _sample(values, draws, builds):
    # Within a sampled task a build index is shared by its two workloads.
    gains = values[draws[..., None], builds, :].mean(axis=3)
    with np.errstate(divide="ignore"):
        logs = np.log(gains)
    areas = logs.mean(axis=(2, 3))
    return np.column_stack((areas, areas.mean(axis=1)))


def _finite(value):
    return float(value) if isfinite(value) else None


def _omit(matrix, b):
    return index({task: rows[:b] + rows[b + 1 :] for task, rows in matrix.items()})


def compare(first, second, samples=SAMPLES, confidence=0.95):
    """Compute a paired ratio with independent author draws. Bound undefined ratios conservatively."""
    if not 0 < confidence < 1:
        raise ValueError("Expected a confidence level between zero and one")
    tail = (1 - confidence) / 2
    rng = np.random.default_rng(SEED)
    each = [index(x) for x in (first, second)]
    arrays = [_array(x) for x in (first, second)]
    blocks = rng.integers(0, 3, (samples, 4, 3)) + np.arange(4)[None, :, None] * 3
    draws = [_sample(x, blocks, rng.integers(0, 3, (samples, 4, 3, 3))) for x in arrays]
    with np.errstate(invalid="ignore", over="ignore"):
        ratios = np.exp(draws[0] - draws[1])
    omissions = [(_omit(first, b), _omit(second, b)) for b in range(3)]
    results = {}
    for c, name in enumerate([*AREAS, "all"]):
        a, o = (e[name] for e in each)
        sample = ratios[:, c]
        unknown = np.isnan(sample)
        lower = np.quantile(np.where(unknown, 0, sample), tail, method="lower")
        upper = np.quantile(np.where(unknown, np.inf, sample), 1 - tail, method="higher")
        verdict = "uncertain"
        if lower > MARGIN and a > o:
            verdict = "first"
        elif upper < 1 / MARGIN and o > a:
            verdict = "second"
        elif lower >= 1 / MARGIN and upper <= MARGIN and a > 0 and o > 0:
            verdict = "tie"
        results[name] = {
            "first": a,
            "second": o,
            "ratio": a / o if o else None,
            "interval": [_finite(lower), _finite(upper)],
            "undefined_draws": int(unknown.sum()),
            "verdict": verdict,
            "omissions": [x[name] / y[name] if y[name] else None for x, y in omissions],
        }
    return results
