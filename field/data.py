"""Take fresh offline draws from external generators. Keep exact inputs for paired replay.

The sampler has no reference to any solver or its outputs. A separate draw is used
for calibration, practice and grading. Some upstream tools use an internal RNG.
The private archive of their outputs, rather than a seed alone, defines a level.
"""

import json
import math
import random
import secrets
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
from tempfile import NamedTemporaryFile

from arcade import cases
from arcade.setup import SOURCE

ROOT = Path("runs/field-2")
AREAS = {
    "speed": ("reuse", "paths", "areas"),
    "planning": ("route", "shop", "mesh"),
    "services": ("backbone", "recover", "log"),
    "games": ("rail", "same", "apple"),
}
TASKS = tuple(t for group in AREAS.values() for t in group)
NAMES = {
    "reuse": ("Reuse distance", "uniform", "skewed"),
    "paths": ("Network capacity", "geometric", "hub network"),
    "areas": ("Spatial reports", "small windows", "wide windows"),
    "route": ("Delivery routes", "fleet cost", "longest tour"),
    "shop": ("Machine scheduling", "finish time", "flow time"),
    "mesh": ("Mesh layout", "local traffic", "long links"),
    "backbone": ("Resilient network", "build cost", "outage delay"),
    "recover": ("Workflow recovery", "Montage", "Cycles"),
    "log": ("Durable pages", "uniform writes", "skewed writes"),
    "rail": ("Railway Company", "800 turns", "early credit"),
    "same": ("SameGame", "40 moves", "fourth move bonus"),
    "apple": ("Apple Incremental", "500 turns", "early credit"),
}
PRACTICE = 2
HIDDEN = {t: (32 if t in AREAS["games"] else 12) for t in TASKS}


def compact(value):
    """Use one encoding for private files and their public commitments."""
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def save(path, value):
    """Never silently replace a draw or receipt."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as file:
        file.write(compact(value) + "\n")


def read(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def path(root, task, condition):
    return root / f"{task}-{condition}.json"


def _seed(master, tag):
    return int(sha256(f"{master}:{tag}".encode()).hexdigest()[:8], 16)


def _sample(n, d, seed):
    from scipy.stats import qmc

    return qmc.LatinHypercube(d, seed=seed).random(n).tolist()


def _traffic(count, keys, requests, distribution, workload):
    """Stream enough separate YCSB operations for every case of this load."""
    with NamedTemporaryFile(mode="w") as config:
        config.write((SOURCE / f"workload{workload}").read_text())
        config.write(f"\nrequestdistribution={distribution}\n")
        config.flush()
        lines = check_output(
            [
                "java",
                "-Xmx96m",
                "-XX:ActiveProcessorCount=1",
                "-classpath",
                f"{SOURCE}/ycsb-bin:{SOURCE}/ycsb-core.jar",
                "Trace",
                config.name,
                str(keys),
                str(requests * count),
            ],
            text=True,
        ).splitlines()
    ids = {line.split()[1]: i for i, line in enumerate(lines[:keys])}
    if len(ids) != keys or len(lines) != keys + count * requests:
        raise ValueError("Unexpected YCSB row count")
    for offset in range(keys, len(lines), requests):
        rows = []
        for line in lines[offset : offset + requests]:
            action, key, _ = line.split()
            if action not in ("R", "W"):
                raise ValueError("Unexpected YCSB request")
            rows.append((ids[key], int(action == "W")))
        yield rows


def _traces(task, c, count):
    distribution = ("uniform", "zipfian")[c]
    if task == "reuse":
        for rows in _traffic(count, (336, 1536)[c], (4096, 8192)[c], distribution, "c"):
            yield [[k for k, _ in rows]]
    else:
        keys, steps, length = (80, 48, 8) if c == 0 else (112, 72, 16)
        for rows in _traffic(count, keys, steps * length, distribution, "a"):
            yield [
                keys,
                8,
                keys // 8 + 4,
                [[k for k, _ in rows[i : i + length]] for i in range(0, len(rows), length)],
            ]


def _workflow(c, seed):
    import networkx as nx
    import numpy as np
    from wfcommons.wfchef.recipes import CyclesRecipe, MontageRecipe

    random.seed(seed)
    np.random.seed(seed)
    graph = (MontageRecipe, CyclesRecipe)[c].from_num_tasks((150, 210)[c]).build_workflow()
    order = list(nx.lexicographical_topological_sort(graph))
    number = {v: i for i, v in enumerate(order)}
    tasks = []
    for v in order:
        task = graph.nodes[v]["task"]
        # Use an offline simulator clock. Preserve the recipe's cost variation
        # with a square root so the most expensive operation does not dominate.
        cost = 1 + round(math.sqrt(task.runtime * 1000))
        write = 4 + round(math.sqrt(sum(f.size for f in task.output_files) / 640))
        tasks.append([cost, write, sorted(number[u] for u in graph.predecessors(v))])
    if not tasks or not any(t[2] for t in tasks):
        raise ValueError("Empty generated DAG")
    return [tasks, (8, 12)[c], [25, 65, 87]]


def _graph(task, c, seed):
    import networkx as nx

    if task == "paths":
        n = (160, 288)[c]
        graph = (
            nx.barabasi_albert_graph(n, 5, seed=seed) if c else nx.random_geometric_graph(n, 0.15, seed=seed)
        )
        weights = _sample(len(graph.edges), 1, _seed(seed, "capacity"))
        edges = [[i, j, 1 + int(w[0] * 10000)] for (i, j), w in zip(graph.edges, weights, strict=True)]
        pairs = []
        for a, b in _sample((480, 1152)[c], 2, _seed(seed, "pairs")):
            i, j = int(a * n), int(b * (n - 1))
            pairs.append([i, j + int(j >= i)])
        return [n, edges, pairs]
    if task == "route":
        n = (84, 144)[c]
        graph = nx.random_geometric_graph(n, 0.14, seed=seed)
        demands = _sample(n, 1, _seed(seed, "demand"))
        points = [[0, 0, 0]]
        for i, (d,) in enumerate(demands):
            x, y = graph.nodes[i]["pos"]
            points.append([int(1001 * x) - 500, int(1001 * y) - 500, 1 + int(d * 9)])
        return [points, (42, 55)[c], (240, 95)[c], (0, 4)[c]]
    if task == "mesh":
        side = (12, 15)[c]
        size = side**2
        graph = (
            nx.connected_watts_strogatz_graph(size, 6, 0.16, seed=seed)
            if c
            else nx.random_geometric_graph(size, 0.13, seed=seed)
        )
        # Keep the construction order and the original coordinates out of the task.
        labels = _permutation(size, _seed(seed, "labels"))
        traffic = _sample(len(graph.edges), 2, _seed(seed, "traffic"))
        edges = []
        for (u, v), (direction, demand) in zip(graph.edges, traffic, strict=True):
            if direction < 0.5:
                u, v = v, u
            edges.append([labels[u], labels[v], 1 + int(8 * demand)])
        return [side, sorted(edges)]
    if task == "backbone":
        from scipy.spatial import Delaunay

        size = (84, 128)[c]
        if c:
            # The full link set must survive a failure. No candidate score enters this test.
            for attempt in range(100):
                graph = nx.connected_watts_strogatz_graph(size, 8, 0.24, seed=_seed(seed, attempt))
                if not nx.has_bridges(graph):
                    break
            else:
                raise ValueError("Could not generate a resilient graph")
        else:
            triangles = Delaunay(_sample(size, 2, seed)).simplices.tolist()
            graph = nx.Graph()
            for face in triangles:
                nx.add_cycle(graph, face)
        if len(graph) != size or not nx.is_connected(graph) or nx.has_bridges(graph):
            raise ValueError("Bad service topology")
        labels = _permutation(size, _seed(seed, "labels"))
        weights = _sample(len(graph.edges), 2, _seed(seed, "weights"))
        links = [
            [min(labels[u], labels[v]), max(labels[u], labels[v]), 12 + int(109 * a), 1 + int(21 * b)]
            for (u, v), (a, b) in zip(graph.edges, weights, strict=True)
        ]
        clients = _permutation(size - 1, _seed(seed, "sites"))[: (16, 32)[c]]
        return [size, sorted(links), sorted(i + 1 for i in clients), (1, 4)[c]]
    raise ValueError(f"Unknown graph task {task}")


def _permutation(size, seed):
    """A one-dimensional Latin hypercube has one sample per equal interval."""
    return [int(x * size) for (x,) in _sample(size, 1, seed)]


def _level(task, c, seed, rail_people=None):
    if task == "areas":
        limit = (9, 35)[c]
        rects = []
        for x, y, a, b in _sample((256, 512)[c], 4, seed):
            h, w = (int(a * limit) + c * 9, int(b * limit) + c * 9)
            r, s = int(x * (50 - h)), int(y * (50 - w))
            rects.append([r, s, r + h, s + w])
        return [rail_people, rects]
    if task == "shop":
        from job_shop_lib.generation import GeneralInstanceGenerator

        shop = GeneralInstanceGenerator(
            num_jobs=(14, 22)[c], num_machines=(9, 13)[c], allow_recirculation=bool(c), seed=seed
        ).generate()
        return [[[[int(op.machine_id), int(op.duration)] for op in j] for j in shop.jobs], c]
    if task == "recover":
        return _workflow(c, seed)
    return _graph(task, c, seed)


def draw(root, counts):
    """Write a new split once, using unrelated worlds even for the spatial report task."""
    root.mkdir(parents=True, exist_ok=False)
    master = secrets.token_hex(32)
    save(root / "random.json", {"master": master})
    archive = root / "sources"
    sizes = {
        "rail": 2 * (counts["rail"] + counts["areas"]),
        "same": 2 * counts["same"],
        "apple": 2 * counts["apple"],
    }
    levels = {game: cases.generate(game, num, archive / game) for game, num in sizes.items()}
    rounds = {"rail": ((800, 0), (480, 160)), "same": ((40, 0), (32, 4)), "apple": ((500, 0), (320, 120))}
    for task in TASKS:
        for c in (0, 1):
            n = counts[task]
            if task in rounds:
                batch = [levels[task][c * n + i] + list(rounds[task][c]) for i in range(n)]
            elif task in ("reuse", "log"):
                batch = list(_traces(task, c, n))
            else:
                batch = []
                for i in range(n):
                    people = levels["rail"][2 * counts["rail"] + c * n + i][1] if task == "areas" else None
                    batch.append(_level(task, c, _seed(master, (task, c, i)), people))
            if len(set(map(compact, batch))) != n:
                raise ValueError(f"Duplicate generated level {task} {c}")
            save(path(root, task, c), batch)
        print(task, "complete", flush=True)
    save(root / "complete.json", counts)
