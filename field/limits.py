"""Bound remaining gains on six cost tasks and three games. These diagnostics never change a score.

The limits deliberately relax some constraints. A low upper limit rules out a
large improvement. A high one does not show that an improvement is achievable.
"""

from collections import Counter
from functools import cache
from math import ceil, comb, isqrt, log2

from field import audit, data


def ceil_div(n, d):
    return (n + d - 1) // d


def route(args):
    """Use shortest rounded paths, vehicle capacity and a lower limit on the longest route."""
    points, limit, fee, fair = args
    n = len(points)
    if points[0] != [0, 0, 0] or not all(0 < d <= limit for x, y, d in points[1:]):
        raise ValueError("Unexpected depot or demand")
    # Rounding can violate the triangle inequality. Allow intermediate stops
    # anywhere on a trip to each point. Use these distances for both legs.
    dist = [None] * n
    dist[0] = 0
    todo = set(range(n))
    for _ in range(n):
        i = 0 if 0 in todo else min(todo, key=dist.__getitem__)
        todo.remove(i)
        x, y, _ = points[i]
        for j in todo:
            a, b, _ = points[j]
            leg = (isqrt(4 * ((x - a) ** 2 + (y - b) ** 2)) + 1) // 2
            alt = dist[i] + leg
            if dist[j] is None or alt < dist[j]:
                dist[j] = alt
    farthest = 2 * max(dist)
    # For each tour, its length times its capacity covers each customer's round trip.
    demand = [p[2] for p in points]
    radial = ceil_div(2 * sum(d * r for d, r in zip(demand, dist, strict=True)), limit)
    travel = max(radial, farthest)
    vehicles = ceil_div(sum(demand), limit)
    return min(travel + m * fee + fair * max(farthest, ceil_div(travel, m)) for m in range(vehicles, n))


def shop(args):
    """Work on one machine must fit between its earliest start and shortest required tail."""
    jobs, flow = args
    totals = [sum(t for _, t in job) for job in jobs]
    work = Counter()
    head = {}
    tail = {}
    for job, total in zip(jobs, totals, strict=True):
        elapsed = 0
        for m, t in job:
            work[m] += t
            head[m] = min(head.get(m, total), elapsed)
            elapsed += t
            tail[m] = min(tail.get(m, total), total - elapsed)
    time = max(max(totals), max(work[m] + head[m] + tail[m] for m in work))
    return time if not flow else len(jobs) * time + sum(totals)


def recover(args):
    """Even without a crash, every task must run and every sink must be published."""
    tasks, workers, _ = args
    parents = {p for _, _, deps in tasks for p in deps}
    work = [t + (0 if i in parents else save) for i, (t, save, _) in enumerate(tasks)]

    @cache
    def finish(i):
        return work[i] + max(map(finish, tasks[i][2]), default=0)

    # The cost adds the normal time and a worst case at least as long.
    return 2 * max(ceil_div(sum(work), workers), max(map(finish, range(len(work)))))


def pages(args):
    """Ignore the live-page limit. Every changed key still needs a fresh durable version."""
    _, width, _, updates = args
    return sum(n + 10 * ceil_div(n, width) for n in (len(set(row)) for row in updates))


def rail(args):
    """Each commuter must wait for a path of at least distance minus four edges."""
    start, people, turns, early = args
    fares = [abs(a - c) + abs(b - d) for a, b, c, d in people]
    if any(d <= 4 for d in fares):
        raise ValueError("A single station might serve both endpoints")

    def balance(t):
        # Each connected pair needs at least two stations. Give all riders
        # their own earliest possible service date and charge no rail cost.
        before_costs = sum(d * max(0, t - (d - 4)) for d in fares)
        return start + max(0, before_costs - 10000)

    return balance(turns) + (balance(early) if early else 0)


def same(args):
    """Combining all tiles of one color earns at least as much as splitting them up."""
    board, turns, bonus = args
    tiles = Counter(v for line in board for v in line)
    multiplier = 2 if 0 < bonus <= turns else 1
    return 1000 + multiplier * sum(max(0, n - 2) ** 2 for n in tiles.values())


@cache
def ideal_units(turns):
    """Upper limit on cumulative production at unit yield with free upgrades.

    A contribution of depth d on turn t chooses d-1 earlier production
    turns. Replace earlier powers with their current, larger values. The sum
    of products across lines is at most the product of the sums across lines.
    There are at most t upgrades. Their product across d levels is largest
    when their counts differ by at most one.
    """
    total = 0
    for t in range(1, turns + 1):
        for depth in range(1, 5):
            q, r = divmod(t, depth)
            total += comb(t - 1, depth - 1) * q ** (depth - r) * (q + 1) ** r
    return total


def apple(args):
    """Ignore prices and give every production line the maximum yield."""
    yields, _, turns, early = args
    maximum = 1 + max(yields) * ideal_units(turns)
    if early:
        maximum += 1 + max(yields) * ideal_units(early)
    return ceil(100000 * log2(maximum))


@cache
def distances(side):
    """List distances to the nearest other cells at each position, including ties."""
    points = [divmod(i, side) for i in range(side**2)]
    return [sorted(abs(x - u) + abs(y - v) for u, v in points if (x, y) != (u, v)) for x, y in points]


def mesh(args):
    """Relax each component's neighbors, then assign components to distinct cells.

    At a fixed cell, the heaviest flows can do no better than take the closest
    positions. Let every component choose its own neighbors independently.
    A minimum assignment of these optimistic values counts each flow twice.
    """
    import numpy as np
    from scipy.optimize import linear_sum_assignment

    side, flows = args
    if any(u == v for u, v, _ in flows) or len({tuple(sorted((u, v))) for u, v, _ in flows}) != len(flows):
        raise ValueError("Expected one flow per unordered pair")
    incident = [[] for _ in range(side**2)]
    for u, v, w in flows:
        incident[u].append(w)
        incident[v].append(w)
    degree = max(map(len, incident))
    nearest = np.array(distances(side), dtype=np.int64)[:, :degree]
    weights = np.zeros((side**2, degree), dtype=np.int64)
    for i, row in enumerate(incident):
        weights[i, : len(row)] = sorted(row, reverse=True)

    def least_total(costs):
        matrix = costs @ nearest.T
        rows, cols = linear_sum_assignment(matrix)
        return ceil_div(int(matrix[rows, cols].sum()), 2)

    # Evenly distributing the minimum traffic minimizes its quadratic cost.
    links = 2 * side * (side - 1)
    q, r = divmod(least_total(weights), links)
    balanced = links * q * (q + 4) + r * (2 * q + 5)
    # Charging each flow in isolation also gives a lower bound since loads add.
    separate = least_total(weights * (weights + 4))
    return max(balanced, separate)


def backbone(args):
    """Price the cuts needed for resilience and give clients the full network for delay.

    Grow equal-radius balls from site zero and the clients on the continuous
    graph with edge lengths equal to prices. While more than one region exists,
    each connected region must have two purchased exits. Integrating this
    requirement charges any point on a link at most once. The regions merge
    at half the edge lengths in a minimum spanning tree of terminal distances.
    Two exits per region give the tree's weight plus its largest edge.
    """
    import networkx as nx

    _, links, clients, _ = args
    terminals = {0, *clients}
    full = nx.Graph()
    for u, v, price, _ in links:
        full.add_edge(u, v, weight=price)
    metric = nx.Graph()
    degree_cost = 0
    for u in terminals:
        distances = nx.single_source_dijkstra_path_length(full, u)
        for v in terminals:
            if u < v:
                metric.add_edge(u, v, weight=distances[v])
        # Split an edge charge only if the other endpoint is also a terminal.
        costs = sorted(row["weight"] * (1 if v in terminals else 2) for v, row in full[u].items())
        degree_cost += sum(costs[:2])
    tree = [row["weight"] for _, _, row in nx.minimum_spanning_edges(metric)]
    price = max(sum(tree) + max(tree), ceil_div(degree_cost, 2))
    # Failure of a link outside a bought subset leaves that subset intact.
    all_links = audit.COSTS["backbone"](args, list(range(len(links))))
    delay = all_links - sum(x[2] for x in links)
    return price + delay


LIMITS = {
    "route": route,
    "shop": shop,
    "mesh": mesh,
    "backbone": backbone,
    "recover": recover,
    "log": pages,
    "same": same,
    "rail": rail,
    "apple": apple,
}


def calculate(folder):
    """Publish only numeric bounds linked to the same sealed cases as the scores."""
    from .protocol import LOCK, verify

    verify()
    bounds = {"lock": data.fingerprint(LOCK)}
    for split in ("primary", "repeat"):
        result = {}
        for task, fn in LIMITS.items():
            result[task] = []
            for load in (0, 1):
                path = data.path(data.ROOT / split, task, load)
                result[task].append(
                    {"input": data.fingerprint(path), "limits": [fn(x) for x in data.read(path)]}
                )
            print(split, task, "bounded", flush=True)
        bounds[split] = result
    target = folder / "limits.json"
    if target.exists():
        if data.read(target) != bounds:
            raise ValueError("Published limits differ")
    else:
        data.save(target, bounds)


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=data.ROOT / "numbers")
    calculate(parser.parse_args().output)
