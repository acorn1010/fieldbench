"""Check raw actions and score each step independently. Cross-check valid plans with upstream code."""

from collections import defaultdict

SIZE = 15


class Illegal(ValueError):
    """The proposed sequence cannot be played as written."""


def index(n, length):
    return type(n) is int and 0 <= n < length


def action(row, bounds):
    if (
        not isinstance(row, list)
        or len(row) != len(bounds)
        or any(not index(n, bound) for n, bound in zip(row, bounds))
    ):
        raise Illegal("action")
    return row


def wait(row):
    return (type(row) is int and row == -1) or (row == [-1] and type(row[0]) is int)


def apple(earn, costs, moves):
    """Count apples exactly. Apply each upgrade before production, from low levels to high."""
    balance = 1
    count = [[1] * 10 for _ in range(4)]
    power = [[0] * 10 for _ in range(4)]
    history = []
    for move in moves:
        if not wait(move):
            level, i = action(move, (4, 10))
            power[level][i] += 1
            balance -= costs[level][i] * power[level][i]
            if balance < 0:
                raise Illegal("funds")
        for i in range(10):
            balance += earn[i] * count[0][i] * power[0][i]
        for level in range(1, 4):
            for i in range(10):
                count[level - 1][i] += count[level][i] * power[level][i]
        history.append(balance)
    return history


def near(r, c):
    """All station sites within walking distance of one commuter endpoint."""
    for x in range(max(0, r - 2), min(50, r + 3)):
        span = 2 - abs(x - r)
        for y in range(max(0, c - span), min(50, c + span + 1)):
            yield (x, y)


# Direction bits in west, east, north, south order. Opposite directions differ in their low bit.
CONNECTIONS = (15, 3, 12, 9, 5, 6, 10)
STEP = ((0, -1), (0, 1), (-1, 0), (1, 0))


def rail(balance, people, moves):
    """Merge station service areas as track joins. A person pays at most once per turn."""
    homes, jobs, fares = defaultdict(int), defaultdict(int), []
    for i, (a, b, x, y) in enumerate(people):
        fares.append(abs(a - x) + abs(b - y))
        for cell in near(a, b):
            homes[cell] |= 1 << i
        for cell in near(x, y):
            jobs[cell] |= 1 << i
    parent, start, end, track = {}, defaultdict(int), defaultdict(int), {}

    def find(cell):
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]
            cell = parent[cell]
        return cell

    history = []
    served = income = 0
    for move in moves:
        if not wait(move):
            kind, r, c = action(move, (7, 50, 50))
            site = r, c
            if site in track and (track[site] == 0 or kind != 0):
                raise Illegal("occupied")
            balance -= 100 if kind else 5000
            if balance < 0:
                raise Illegal("funds")
            track[site] = kind
            parent.setdefault(site, site)
            root = find(site)
            if kind == 0:
                start[root] |= homes[site]
                end[root] |= jobs[site]
            for d, (dr, dc) in enumerate(STEP):
                adj = r + dr, c + dc
                if adj not in track or not (
                    CONNECTIONS[kind] >> d & 1 and CONNECTIONS[track[adj]] >> (d ^ 1) & 1
                ):
                    continue
                other = find(adj)
                if root != other:
                    parent[other] = root
                    start[root] |= start[other]
                    end[root] |= end[other]
            new = (start[root] & end[root]) & ~served
            served |= new
            while new:
                income += fares[(new & -new).bit_length() - 1]
                new &= new - 1
        balance += income
        history.append(balance)
    return history


def groups(board):
    """Enumerate unique legal 4-neighbor components of a bottom-aligned board."""
    seen = set()
    for r in range(SIZE):
        for c in range(SIZE):
            color = board[r][c]
            if color == -1 or (r, c) in seen:
                continue
            group = [(r, c)]
            seen.add((r, c))
            for x, y in group:
                for dx, dy in STEP:
                    i, j = x + dx, y + dy
                    if 0 <= i < SIZE and 0 <= j < SIZE and (i, j) not in seen and board[i][j] == color:
                        seen.add((i, j))
                        group.append((i, j))
            if len(group) > 1:
                yield group


def clear(board, group):
    """Apply gravity first, then slide nonempty columns left."""
    removed = set(group)
    result = [[-1] * SIZE for _ in range(SIZE)]
    column = 0
    for c in range(SIZE):
        write = SIZE - 1
        for r in reversed(range(SIZE)):
            if board[r][c] >= 0 and (r, c) not in removed:
                result[write][column] = board[r][c]
                write -= 1
        if write < SIZE - 1:
            column += 1
    return result
