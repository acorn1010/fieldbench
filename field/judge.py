"""Validate outputs outside the guest. Any invalid required result fails the workload.

Service scores assume atomic publication of complete batches and a fail-stop node
model. No plan can earn credit for losing an acknowledged update. These are
simulator units, never a claim about the throughput of a deployed system.
"""

from collections import Counter
from heapq import heappop, heappush
from math import floor, hypot, log2

from arcade import replay


class Invalid(ValueError):
    """Reject a submitted answer, leaving infrastructure errors visible."""


def _require(ok, message):
    if not ok:
        raise Invalid(message)


def _rows(values, count=None):
    _require(isinstance(values, list) and (count is None or len(values) == count), "wrong array length")
    return values


def _ids(values, n, count=None):
    _require(all(type(i) is int and 0 <= i < n for i in _rows(values, count)), "bad index")
    return values


def expected(name, args):
    """Compute each exact kernel's result independently of its JavaScript starter."""
    if name == "reuse":
        keys = args[0]
        prior = {}
        out = []
        for i, k in enumerate(keys):
            out.append(len(set(keys[prior[k] + 1 : i])) if k in prior else -1)
            prior[k] = i
        return out
    if name == "paths":
        n, edges, pairs = args
        # At descending thresholds, every pair across merging sets connects for the first time.
        part = [{i} for i in range(n)]
        table = [[0] * n for _ in range(n)]
        for x, y, w in sorted(edges, key=lambda e: -e[2]):
            a, b = part[x], part[y]
            if a is b:
                continue
            for i in a:
                for j in b:
                    table[i][j] = table[j][i] = w
            a.update(b)
            for j in b:
                part[j] = a
        return [table[i][j] for i, j in pairs]
    if name == "areas":
        trips, queries = args
        rows = [(x, y, u, v, abs(x - u) + abs(y - v)) for x, y, u, v in trips]
        return [
            sum(
                fare
                for x, y, u, v, fare in rows
                if a <= x <= c and b <= y <= d or a <= u <= c and b <= v <= d
            )
            for a, b, c, d in queries
        ]
    raise KeyError(name)


def _route(args, tours):
    points, limit, fee, fair = args
    todo = set(range(1, len(points)))
    lengths = []
    for tour in tours:
        _require(tour and isinstance(tour, list), "empty route")
        _ids(tour, len(points))
        load = dist = x = y = 0
        for i in tour + [0]:
            if i:
                _require(i in todo, "duplicate customer")
                todo.remove(i)
            a, b, demand = points[i]
            load += demand
            dist += floor(hypot(a - x, b - y) + 0.5)
            x, y = a, b
        _require(0 not in tour and load <= limit, "depot or capacity")
        lengths.append(dist)
    _require(not todo, "missing customer")
    return sum(lengths) + len(tours) * fee + fair * max(lengths)


def _shop(args, order):
    jobs, flow = args
    sizes = [len(j) for j in jobs]
    n = len(jobs)
    _ids(order, n, sum(sizes))
    free = [0] * (1 + max(m for job in jobs for m, _ in job))
    end = [0] * n
    index = [0] * n
    for j in order:
        _require(index[j] < sizes[j], "job appears too often")
        m, t = jobs[j][index[j]]
        end[j] = free[m] = max(free[m], end[j]) + t
        index[j] += 1
    return max(end) if not flow else len(jobs) * max(end) + sum(end)


def _mesh(args, cells):
    side, flows = args
    size = side**2
    _ids(cells, size, size)
    _require(len(set(cells)) == size, "duplicate cell")
    loads = Counter()
    for u, v, demand in flows:
        r, c = divmod(cells[u], side)
        y, x = divmod(cells[v], side)
        for col in range(min(c, x), max(c, x)):
            loads["h", r, col] += demand
        for row in range(min(r, y), max(r, y)):
            loads["v", row, x] += demand
    return sum(load * (load + 4) for load in loads.values())


def _backbone(args, chosen):
    n, links, clients, penalty = args
    _ids(chosen, len(links))
    _require(len(set(chosen)) == len(chosen), "duplicate cable")
    graph = [[] for _ in range(n)]
    price = 0
    for index in chosen:
        a, b, cost, delay = links[index]
        graph[a].append((b, delay, index))
        graph[b].append((a, delay, index))
        price += cost

    def distances(failed):
        dist = [float("inf")] * n
        dist[0] = 0
        queue = [(0, 0)]
        while queue:
            time, u = heappop(queue)
            if dist[u] != time:
                continue
            for v, delay, i in graph[u]:
                if i != failed and time + delay < dist[v]:
                    dist[v] = time + delay
                    heappush(queue, (dist[v], v))
        return [dist[c] for c in clients]

    worst = distances(None)
    for cable in chosen:
        worst = list(map(max, worst, distances(cable)))
    _require(all(v != float("inf") for v in worst), "client unreachable in an outage")
    return price + penalty * sum(worst)


def _workflow(tasks, plan):
    n = len(tasks)
    _rows(plan, n)
    order = []
    save = [True] * n
    sinks = set(range(n))
    for row in plan:
        i, flag = _rows(row, 2)
        _ids([i], n)
        _ids([flag], 2)
        order.append(i)
        save[i] = bool(flag)
        sinks.difference_update(tasks[i][2])
    _require(len(set(order)) == n, "task must occur exactly once")
    for i in sinks:
        save[i] = True
    rank = {task: i for i, task in enumerate(order)}
    return sinks, rank, save


def _schedule(tasks, workers, context, committed):
    sinks, rank, save = context
    needed = set()
    pending = list(sinks)
    while pending:
        i = pending.pop()
        if i not in committed and i not in needed:
            pending.extend(tasks[i][2])
            needed.add(i)
    count = [0] * len(tasks)
    children = [[] for _ in tasks]
    ready = []
    for i in needed:
        for j in tasks[i][2]:
            if j in needed:
                count[i] += 1
                children[j].append(i)
        if not count[i]:
            heappush(ready, (rank[i], i))
    active = []
    time = 0
    completed = {}
    while active or ready:
        while len(active) < workers and ready:
            _, i = heappop(ready)
            cost, write, _ = tasks[i]
            heappush(active, (time + cost + write * save[i], i))
        time = active[0][0]
        # Release every task finishing now before filling idle slots.
        while active and active[0][0] == time:
            _, i = heappop(active)
            completed[i] = time
            for j in children[i]:
                count[j] -= 1
                if not count[j]:
                    heappush(ready, (rank[j], j))
    if len(completed) != len(needed):
        raise RuntimeError("Cycle in generated workflow")
    return time, completed


def recover(tasks, workers, plan, at):
    """Crash once at a fixed time. Discard incomplete writes and restart from durable outputs."""
    context = _workflow(tasks, plan)
    normal, end = _schedule(tasks, workers, context, set())
    if at >= normal:
        return normal
    keep = {i for i, t in end.items() if t <= at and context[2][i]}
    return at + _schedule(tasks, workers, context, keep)[0]


def _recover(args, plan):
    tasks, workers, percent = args
    context = _workflow(tasks, plan)
    normal, end = _schedule(tasks, workers, context, set())
    worst = normal
    for p in percent:
        at = normal * p // 100
        keep = {i for i, t in end.items() if t <= at and context[2][i]}
        worst = max(worst, at + _schedule(tasks, workers, context, keep)[0])
    return normal + worst


def _log(args, plan):
    keys, width, slots, updates = args
    _rows(plan, len(updates))
    expected_state = [0] * keys
    actual = [0] * keys
    page = [-1] * keys
    next_page = cost = 0
    for t, (changes, rows) in enumerate(zip(updates, plan, strict=True)):
        for key in changes:
            expected_state[key] += 1
        copied = set()
        _rows(rows)
        for pos, pair in enumerate(rows):
            key, value = _rows(pair, 2)
            _ids([key], keys)
            _require(
                key not in copied and type(value) is int and value == expected_state[key],
                f"duplicate or stale key in tick {t}",
            )
            copied.add(key)
            actual[key] = value
            page[key] = next_page + pos // width
        _require(actual == expected_state, f"lost update in tick {t}")
        pages = (len(rows) + width - 1) // width
        _require(len(set(page) - {-1}) <= slots, f"too many live pages in tick {t}")
        cost += len(rows) + 10 * pages
        next_page += pages
    return cost


def _game(args, plan):
    a, b, turns, early = args
    _require(len(plan) <= turns, "too many actions")
    return a, b, plan + [-1] * (turns - len(plan)), early


def _assets(args, plan, play):
    a, b, moves, early = _game(args, plan)
    try:
        history = play(a, b, moves)
    except replay.Illegal as exc:
        raise Invalid(str(exc)) from exc
    return history[-1] + (history[early - 1] if early else 0)


def apple_assets(args, plan):
    """Return the exact integer harvest after waits and the specified interim credit."""
    return _assets(args, plan, replay.apple)


def _apple(args, plan):
    return floor(100000 * log2(max(1, apple_assets(args, plan))) + 0.5)


def _rail(args, plan):
    return _assets(args, plan, replay.rail)


def _same(args, plan):
    board, turns, bonus = args
    _require(len(plan) <= turns, "too many moves")
    total = 0
    for step, pos in enumerate(plan):
        _ids(pos, 15, 2)
        group = next((g for g in replay.groups(board) if tuple(pos) in g), None)
        _require(group is not None, f"illegal group at move {step}")
        board = replay.clear(board, group)
        total += (len(group) - 2) ** 2 * (2 if bonus and (step + 1) % bonus == 0 else 1)
        if board[-1][0] < 0:
            total += 1000
    return total


OBJECTIVES = {
    "route": _route,
    "shop": _shop,
    "mesh": _mesh,
    "backbone": _backbone,
    "recover": _recover,
    "log": _log,
    "rail": _rail,
    "apple": _apple,
    "same": _same,
}


def score(name, args, plan, answer=None):
    """Return native points or cost. Reject invalid artifacts including incorrect kernels."""
    _rows(plan)
    if name in OBJECTIVES:
        return OBJECTIVES[name](args, plan)
    if answer is None:
        answer = expected(name, args)
    _require(all(type(x) is int for x in plan) and plan == answer, "incorrect output")
    return 1
