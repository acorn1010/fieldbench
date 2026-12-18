"""Independently replay accepted outputs. A discrepancy halts the comparison.

This module never calls the primary grader. For games it also compares against
the offline official Rust and Java referees. The adapters do not run solver code.
"""

import itertools
from collections import Counter, defaultdict
from math import floor, isqrt, log2
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from arcade.setup import CACHE

from .data import AREAS


class Mismatch(Exception):
    """The two implementations did not agree. Do not publish a score."""


def check(value):
    if not value:
        raise Mismatch("Verification failed")


def _reuse(args):
    recent = []
    answer = []
    for key in args[0]:
        try:
            i = recent.index(key)
            recent.pop(i)
        except ValueError:
            i = -1
        answer.append(i)
        recent.insert(0, key)
    return answer


def _paths(args):
    import networkx as nx

    n, edges, queries = args
    net = nx.Graph()
    net.add_nodes_from(range(n))
    net.add_weighted_edges_from(edges)
    forest = nx.maximum_spanning_tree(net, algorithm="prim")
    out = []
    for x, y in queries:
        try:
            path = nx.shortest_path(forest, x, y)
            out.append(min(forest[a][b]["weight"] for a, b in itertools.pairwise(path)))
        except nx.NetworkXNoPath:
            out.append(0)
    return out


def _areas(args):
    trips, rects = args
    index = defaultdict(set)
    price = []
    for i, (r, c, s, d) in enumerate(trips):
        index[r, c].add(i)
        index[s, d].add(i)
        price.append(abs(r - s) + abs(c - d))
    result = []
    for top, left, bottom, right in rects:
        seen = set()
        for r in range(top, bottom + 1):
            for c in range(left, right + 1):
                seen.update(index[r, c])
        result.append(sum(price[i] for i in seen))
    return result


def _tours(args, plan):
    points, capacity, base, penalty = args
    check(sorted(k for tour in plan for k in tour) == list(range(1, len(points))))
    distances = []
    for tour in plan:
        check(tour and sum(points[i][-1] for i in tour) <= capacity)
        dist = 0
        for i, j in zip([0] + tour, tour + [0], strict=True):
            d2 = sum((a - b) ** 2 for a, b in zip(points[i][:2], points[j][:2], strict=True))
            dist += (isqrt(4 * d2) + 1) // 2
        distances.append(dist)
    return sum(distances) + len(distances) * base + max(distances) * penalty


def _shop(args, plan):
    import networkx as nx

    jobs, flow = args
    check(Counter(plan) == Counter({i: len(job) for i, job in enumerate(jobs)}))
    # Materialize the precedence graph before finding the longest paths.
    graph = nx.DiGraph()
    previous = {}
    counters = Counter()
    for i, j in enumerate(plan):
        m, duration = jobs[j][counters[j]]
        counters[j] += 1
        graph.add_node(i, duration=duration)
        for resource in [("job", j), ("machine", m)]:
            if resource in previous:
                graph.add_edge(previous[resource], i)
            previous[resource] = i
    distance = {}
    for v in nx.topological_sort(graph):
        distance[v] = graph.nodes[v]["duration"] + max(
            (distance[p] for p in graph.predecessors(v)), default=0
        )
    total = max(distance.values())
    return total if not flow else sum(total + distance[previous["job", j]] for j in range(len(jobs)))


def _mesh(args, plan):
    """Walk from cell to cell and count both directions under the lower endpoint."""
    side, flows = args
    check(all(type(x) is int for x in plan) and sorted(plan) == list(range(side**2)))
    loads = Counter()
    for source, dest, weight in flows:
        cell, goal = plan[source], plan[dest]
        corner = cell - cell % side + goal % side
        for stop, stride in [(corner, 1), (goal, side)]:
            step = stride if cell < stop else -stride
            while cell != stop:
                next_cell = cell + step
                loads[min(cell, next_cell), stride] += weight
                cell = next_cell
    return sum(x**2 for x in loads.values()) + 4 * sum(loads.values())


def _backbone(args, plan):
    """Only a failure on a healthy shortest path can increase that client's delay."""
    import networkx as nx

    n, links, clients, penalty = args
    check(all(type(i) is int and 0 <= i < len(links) for i in plan) and len(set(plan)) == len(plan))
    graph = nx.Graph()
    graph.add_nodes_from(range(n))
    for i in plan:
        u, v, _, delay = links[i]
        graph.add_edge(u, v, weight=delay)
    costs, paths = nx.single_source_dijkstra(graph, 0)
    check(all(t in paths for t in clients))
    affected = {tuple(sorted(e)) for target in clients for e in itertools.pairwise(paths[target])}
    for u, v in affected:
        attr = graph.get_edge_data(u, v)
        graph.remove_edge(u, v)
        outage = nx.single_source_dijkstra_path_length(graph, 0)
        check(all(t in outage for t in clients))
        for t in clients:
            costs[t] = max(costs[t], outage[t])
        graph.add_edge(u, v, **attr)
    return sum(links[i][2] for i in plan) + penalty * sum(costs[t] for t in clients)


def workflow(args, plan):
    """Use a scan of the priority list and timestamps with no ready queue."""
    tasks, workers, percent = args
    check(sorted(i for i, _ in plan) == list(range(len(tasks))))
    check(all(flag in (0, 1) for _, flag in plan))
    sinks = set(range(len(tasks))) - {p for _, _, parents in tasks for p in parents}
    saved = sinks | {i for i, v in plan if v}

    def run(persisted):
        required = sinks - persisted
        for i in reversed(range(len(tasks))):
            if i in required:
                required.update(set(tasks[i][-1]) - persisted)
        when = 0
        pending = [i for i, _ in plan if i in required]
        complete = dict.fromkeys(persisted, 0)
        running = {}
        while pending or running:
            for i in list(pending):
                if len(running) == workers:
                    break
                work, write, parents = tasks[i]
                if all(p in complete for p in parents):
                    running[i] = when + work + (write if i in saved else 0)
                    pending.remove(i)
            check(running)
            when = min(running.values())
            for i, t in list(running.items()):
                if t == when:
                    complete[i] = running.pop(i)
        return when, complete

    normal, finish = run(set())
    clocks = [normal]
    for p in percent:
        crash = floor(normal * p / 100)
        remain = {i for i in saved if finish[i] <= crash}
        clocks.append(crash + run(remain)[0])
    return normal + max(clocks)


def pages(args, plan):
    """Recover each committed image by a reverse scan of immutable pages."""
    keys, width, slots, ticks = args
    image = []
    state = Counter()
    price = 0
    check(len(plan) == len(ticks))
    for rows, ops in zip(plan, ticks, strict=True):
        state.update(ops)
        check(len(dict(rows)) == len(rows))
        check(all(0 <= k < keys and v == state[k] for k, v in rows))
        for i in range(0, len(rows), width):
            page = rows[i : i + width]
            image.append(page)
            price += len(page) + 10
        live = []
        current = {}
        for page in reversed(image):
            if any(k not in current for k, _ in page):
                live.append(page)
            for k, v in page:
                current.setdefault(k, v)
        check(len(live) <= slots and all(current.get(k, 0) == state[k] for k in range(keys)))
        image = list(reversed(live))
    return price


def harvest(args, plan):
    """Replay one line at a time, using snapshots for simultaneous production."""
    yields, costs, turns, early = args
    check(len(plan) <= turns)
    funds = [1] * turns
    added = [0] * turns
    for line, y in enumerate(yields):
        number = [1] * 4
        power = [0] * 4
        for t in range(turns):
            m = plan[t] if t < len(plan) else -1
            if m not in (-1, [-1]):
                check(isinstance(m, list) and len(m) == 2 and 0 <= m[1] < 10 and 0 <= m[0] < 4)
                k, j = m
                if line == j:
                    power[k] += 1
                    funds[t] -= power[k] * costs[k][j]
            produced = [a * b for a, b in zip(number, power, strict=True)]
            added[t] += y * produced[0]
            number = [n + v for n, v in zip(number, produced[1:] + [0], strict=True)]
    total = 0
    for t in range(turns):
        funds[t] += funds[t - 1] if t else 0
        funds[t] -= int(t > 0)
        check(funds[t] >= 0)
        funds[t] += added[t]
        if t + 1 == early:
            total = funds[t]
    return total + funds[-1]


def _official(name, lines, moves):
    """Pass a legal plan to the cached unmodified upstream grade function."""
    with TemporaryDirectory() as scratch:
        sample = Path(scratch) / "level.txt"
        sample.write_text("".join(" ".join(map(str, row)) + "\n" for row in lines))
        actions = "".join(("-1" if m == -1 else " ".join(map(str, m))) + "\n" for m in moves)
        answer = check_output([CACHE / (name + "-score"), sample], text=True, input=actions, timeout=25)
    return int(answer)


def _apple(args, plan):
    y, c, t, early = args
    for horizon in [t] + ([early] if early else []):
        moves = (plan + [-1] * horizon)[:horizon]
        raw = harvest([y, c, horizon, 0], moves)
        official = _official("apple", [[10, 4, horizon, 1], y, *c], moves)
        check(official == floor(100000 * log2(max(1, raw)) + 0.5))
    return floor(100000 * log2(max(1, harvest(args, plan))) + 0.5)


def _rail(args, plan):
    import networkx as nx

    initial, people, t, early = args
    check(len(plan) <= t)
    # The official scorer requires exactly 800 actions. Pad the prefix with
    # waits and subtract the fares from those waits using a second network.
    ports = ["LRUD", "LR", "UD", "LD", "LU", "RU", "RD"]
    result = 0
    for horizon in [t] + ([early] if early else []):
        prefix = plan[:horizon]
        moves = prefix + [-1] * (800 - len(prefix))
        official = _official("rail", [[50, len(people), initial, 800], *people], moves)
        graph = nx.Graph()
        ends = {}
        for action in prefix:
            if action not in (-1, [-1]):
                k, r, c = action
                ends[r, c] = ports[k]
        graph.add_nodes_from(ends)
        for (r, c), entry in ends.items():
            if "D" in entry and "U" in ends.get((r + 1, c), ""):
                graph.add_edge((r, c), (r + 1, c))
            if "R" in entry and "L" in ends.get((r, c + 1), ""):
                graph.add_edge((r, c), (r, c + 1))
        reach = defaultdict(set)
        for idx, net in enumerate(nx.connected_components(graph)):
            for r, c in net:
                if ends[r, c] == ports[0]:
                    for x in range(r - 2, r + 3):
                        for y in range(c - 2, c + 3):
                            if abs(r - x) + abs(c - y) <= 2:
                                reach[x, y].add(idx)
        rate = sum(abs(r - x) + abs(c - y) for r, c, x, y in people if reach[r, c] & reach[x, y])
        result += official - (800 - horizon) * rate
    return result


def _boards(requests):
    """Replay each bonus move before and after, using the Java referee's native coordinates."""
    lines = []
    keys = []
    for i, ((board, turns, bonus), plan, _) in enumerate(requests):
        check(len(plan) <= turns)
        steps = {len(plan)}
        if bonus:
            for j in range(bonus, len(plan) + 1, bonus):
                steps.update([j - 1, j])
        for length in sorted(steps):
            keys.append((i, length))
            lines.append(str(length))
            lines.extend(" ".join(map(str, row)) for row in board)
            lines.extend(f"{c} {14 - r}" for r, c in plan[:length])
    if not keys:
        return
    output = check_output(
        ["java", "-XX:ActiveProcessorCount=1", "-Xmx128m", "-cp", CACHE / "java", "SameReplay"],
        input="\n".join(lines) + "\n",
        text=True,
        timeout=90,
    )
    table = {key: int(line.split()[0]) for key, line in zip(keys, output.splitlines(), strict=True)}
    for i, ((board, turns, bonus), plan, value) in enumerate(requests):
        points = table[i, len(plan)]
        if bonus:
            for j in range(bonus, len(plan) + 1, bonus):
                extra = table[i, j] - table[i, j - 1]
                # Never double the one-time clear bonus.
                if extra >= 1000 and j == len(plan) and _emptied(board, plan):
                    extra -= 1000
                points += extra
        check(value == points)


def _emptied(board, plan):
    columns = [list(reversed(col)) for col in zip(*board)]
    for row, col in plan:
        cells = {(x, y): v for x, line in enumerate(columns) for y, v in enumerate(line)}
        color = cells[col, 14 - row]
        todo = [(col, 14 - row)]
        while todo:
            x, y = todo.pop()
            if cells.get((x, y)) == color:
                del cells[x, y]
                todo.extend([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)])
        kept = defaultdict(list)
        for (x, y), v in cells.items():
            kept[x].append(v)
        columns = list(kept.values())
    return not columns


KERNELS = {"reuse": _reuse, "paths": _paths, "areas": _areas}
COSTS = {
    "route": _tours,
    "shop": _shop,
    "mesh": _mesh,
    "backbone": _backbone,
    "recover": workflow,
    "log": pages,
    "rail": _rail,
    "apple": _apple,
}


def verify(task, levels, result):
    """Return the count of accepted outputs checked by the independent implementation."""
    requests = [
        (args, plan, value)
        for args, plan, value, error in zip(
            levels, result["plans"], result["values"], result["errors"], strict=True
        )
        if not error
    ]
    if task == "same":
        _boards(requests)
    elif task in AREAS["speed"]:
        for args, plan, value in requests:
            check(value > 0 and KERNELS[task](args) == plan)
    else:
        for args, plan, value in requests:
            check(COSTS[task](args, plan) == value)
    if task == "apple":
        check([harvest(args, plan) for args, plan, _ in requests] == result["assets"])
    return len(requests)
