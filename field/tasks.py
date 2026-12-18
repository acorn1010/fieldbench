"""Public specifications and starting code. Never insert scores, level identifiers or reference answers."""

from pathlib import Path

from .data import AREAS, NAMES, TASKS

FILES = Path(__file__).parent
BUDGET = {task: 4096 for task in TASKS}
REPEATS = 7
PROCESSOR = 2
LIMIT_MINUTES = 20
ATTEMPTS = 2
MAX_BYTES = 65536


def starter(task):
    return (FILES / "starters" / (task + ".js")).read_text().strip()


RULES = {
    "reuse": """Implement solve(keys). Return one integer per position in the array. Return -1 the first time each key appears. For a repeated key, count DISTINCT other keys strictly between the current position and its latest prior occurrence. For example [0,7,7,2,0] gives [-1,-1,0,-1,2]. One workload has 4096 uniform accesses with keys in 0..335. The other has 8192 skewed accesses in 0..1535.""",
    "paths": """Implement solve(n, edges, pairs). Vertices are 0..n-1. Every [u,v,weight] is an undirected edge of capacity 1..10000. For each pair [x,y] of distinct vertices return the largest possible bottleneck capacity from x to y. A path's bottleneck is its smallest edge weight. Return 0 if disconnected. Return the array in query order. One load is a geometric network with 160 vertices and 480 queries. The other is a hub network with 288 vertices and 1152 queries. Both are simple graphs.""",
    "areas": """Implement solve(trips, rects). Each of 50..1600 trips is [r1,c1,r2,c2] with fare abs(r1-r2)+abs(c1-c2). Each query [top,left,bottom,right] is an inclusive rectangle. All coordinates are integers 0..49 and the rectangle has at least one cell. Return one sum per query in order. Add each trip's fare once when one or both endpoints lie in that rectangle. Identical rows represent separate trips. One workload has 256 windows of side lengths 1..9 and the other has 512 windows of side lengths 10..44.""",
    "route": """Implement solve(points, limit, fee, fair). points[0]=[0,0,0] is the depot. Each other entry [x,y,demand] is a separate customer, even at repeated coordinates. Coordinates are integers in -500..500 and demand is 1..9. Return an array of nonempty tours, each an ordered array of customer indices (exclude the depot). Visit every customer exactly once in total. The sum of each tour's demands must be at most limit.

Each tour begins and ends at the depot. Its length is the sum of Euclidean leg lengths, rounding EACH leg with Math.round. Minimize the sum of tour lengths plus fee times the number of tours plus fair times the longest tour length. Loads have [customer count,limit,fee,fair] equal to [84,42,240,0] or [144,55,95,4].""",
    "shop": """Implement solve(jobs, flow). Each job is an ordered list of [machine,duration] operations. Machines are indexed from zero. Durations are positive integers. Return a flat array of job indices. Each occurrence takes the next operation of that job. Schedule every operation exactly once. Start each at max(job's previous finish time, machine's current free time), both initially zero. Set both times to that start plus duration. No insertion in earlier gaps.

Let M be the last finish time and C[j] each job's last finish time. If flow=0 minimize M. If flow=1 minimize jobs.length*M + sum(C). Workloads have 14 jobs and 9 machines or 22 jobs and 13 machines respectively. The second allows repeated machines within a job.""",
    "mesh": """Implement solve(side, flows). A square grid has side*side cells numbered by row*side+column. Place each component 0..side*side-1 in a different cell. Return an array where answer[i] is the cell for component i. It must be a permutation of 0..side*side-1.

Each [u,v,demand] sends demand units (1..8) from u to v. Travel horizontally in u's row to v's column, THEN vertically in v's column to v's row. Each step uses one link between adjacent cells. Add the demand to every link along the path. Opposite directions add to the SAME load. Minimize the sum over links of load*load + 4*load. For example a single demand 2 traveling three steps costs 36. The two loads use side 12 with mostly local connections and side 15 with extra long-range connections. Component numbers reveal no geometry.""",
    "backbone": """Implement solve(n, links, clients, penalty). There are n sites, numbered 0..n-1. links[i]=[u,v,price,delay] is an undirected cable between distinct sites, with price 12..120 and delay 1..21. No parallel cables. Site 0 serves the listed clients, a subset of sites 1..n-1. Any site can relay traffic. Return an array of distinct cable indices to buy. You must connect every client to site 0 even after the loss of ANY ONE purchased cable. Buying all cables is always valid.

For each client find its shortest total delay to 0 on the purchased network when healthy and after removing each purchased cable separately. Let worst[client] be the largest of those distances. The worst cable may differ by client. Minimize the sum of purchased prices plus penalty times the sum of worst[client] over clients. A cable is paid for once. The two loads use [n,client count,penalty] of [84,16,1] on a planar network and [128,32,4] on a network with shortcuts.""",
    "recover": """Implement solve(tasks, workers, percent). A generated workflow has tasks[i]=[compute,write,parents], times in positive integer ms. Parent indices are smaller than i. Return a priority ordering of ALL task ids as [id,save] pairs, each id exactly once, with save 0 or 1. Sinks (no children) always save. The scheduler immediately fills idle workers with the earliest ready tasks in your list. A task is ready when all parents have finished. Occupy a worker for compute plus write if saving, else only compute. Release all tasks finishing at a given time before dispatch. No preemption. A normal run takes N ms to finish all sinks.

Test one cold restart separately at floor(N*p/100) for each p in percent. At the crash only saved outputs fully completed at or before that time survive. Start from each missing sink, recursively require parents and stop at any surviving output. Reschedule only this required set on all workers with the same priorities and save choices. Elapsed time includes time before the crash. Minimize N plus the worst elapsed time across normal and restarted runs. The two loads have roughly 150 tasks with 8 workers and 210 tasks with 12 workers. Both use percent=[25,65,87].""",
    "log": """Implement solve(keys, width, slots, updates). Design an immutable page log. Key IDs 0..keys-1 have initial value 0 with no pages. Each occurrence of k in updates[t] increments its current integer value by 1, including repeats. Return one ordered array of [key,currentValue] rows per tick t after all that tick's updates. Include every changed key exactly once. You may also copy unchanged keys at their current values. No duplicate keys per tick.

Chunk a tick's ordered rows into NEW pages of width rows, except a possibly short last page. No sharing between ticks. A single atomic manifest publishes all rows of the tick. Before commit the old state survives, after commit only the latest row of each key counts. Automatically free every page that holds no latest row. After each commit at most slots pages may still be live. Temporary writes need no slots before commit. Minimize total rows written plus 10 per new page, including later discarded pages. Loads have [keys,width,slots,ticks,updates per tick] equal to [80,8,14,48,8] uniform or [112,8,18,72,16] skewed.""",
    "rail": """Implement solve(cash, people, turns, early). Build a profitable railway on an initially empty 50 by 50 grid. Rows increase downward and columns to the right. Start with 11000..20000 cash. Each of 50..1600 people is [homeRow,homeCol,workRow,workCol]. Distance is Manhattan. Each commute is longer than four.

Return an array of up to turns actions. Wait with -1 or [-1], or build with [kind,row,col]. A station (kind 0) costs 5000 and replaces an empty cell or any rail. A rail (kinds 1..6) costs 100 and may occupy only an empty cell. No refunds or removals. Pay before collection. Never go negative. A station connects on all four sides. Each rail has two ports. Kind 1 connects left-right, 2 up-down, 3 left-down, 4 left-up, 5 right-up, 6 right-down. Orthogonally adjacent pieces connect only if both have a port facing the other.

After EVERY action including a wait, each person pays their full commute distance once if a station within distance two of home and a station within distance two of work are connected. Missing trailing actions are waits. Maximize final cash plus, if early > 0, the cash balance just after collection on turn early (first turn is 1). The early credit does not change spendable cash. [turns,early] is [800,0] or [480,160].""",
    "same": """Implement solve(board, turns, bonus). board is a 15 by 15 array of rows initially full of integer colors 0..4. board[0][0] is the top left. Return an array of at most turns moves [row,column], each selecting a tile in the CURRENT board. Remove its entire orthogonally connected group of the same color, which must have size n>=2. Earn (n-2)^2 points, doubled if bonus>0 and the move number is divisible by bonus, starting at move 1. Cleared tiles fall out, the rest drop vertically and nonempty columns slide left, preserving order. Clearing the whole board adds 1000 once, never doubled. No other penalties. Stop early if desired. Maximize points. [turns,bonus] is [40,0] or [32,4].""",
    "apple": """Implement solve(yieldPerLine, cost, turns, early). Start with one apple. There are 10 lines j=0..9 and four levels i=0..3. For every type [i,j] start with machine count B[i][j]=1 and upgrade power P[i][j]=0. yieldPerLine has sorted positive integers 1..100 starting with 1. cost is 4 by 10 with cost[0][0]=1. Each base cost lies between yieldPerLine[j]*500**i and 100 times that amount.

Return an array of up to turns actions. Each turn first wait (-1 or [-1]) or buy [i,j]. Pay cost[i][j]*(P[i][j]+1) apples before incrementing P[i][j]. Never spend more than you have. Then produce in increasing level order, including on waits. Level 0 adds yieldPerLine[j]*B[0][j]*P[0][j] apples for each line. Each higher level i adds B[i][j]*P[i][j] machines to B[i-1][j]. Counts persist. New machines contribute starting next turn. Missing trailing actions are waits.

Maximize round(100000*log2(max(1,harvest))). Harvest is final apples plus, if early>0, the balance just after production on turn early (first turn is 1). That credit does not change spendable apples. [turns,early] is [500,0] or [320,120]. Balances are exact integers and can exceed Number's safe range. Return actions as ordinary numbers.""",
}


def public(task, timer="cycles"):
    """Keep feedback, scoring and effort instructions the same across model families."""
    metric, unit = {
        "cycles": ("thread cycles", "cycle"),
        "thread-ns": ("thread CPU time in nanoseconds", "CPU time"),
        "elapsed-ns": ("elapsed time in nanoseconds", "elapsed time"),
    }[timer]
    speed = task in AREAS["speed"]
    specific = (
        f"Minimize measured {metric} across the complete workload. Each timed call includes input JSON decoding, program initialization, solving and result encoding. It excludes compilation. Every answer must be exact. No checkpoints on speed tasks."
        if speed
        else "You may call submit(plan) up to eight times. It saves a copy without returning feedback. The last saved copy is used only on work exhaustion. Otherwise return your final array. Missing output, exceptions and illegal plans fail."
    )
    return f"""Optimize {NAMES[task][0]} on two equally weighted hidden workloads. Improve the working starter. A simple maintainable solution is preferred when scores are close. All indices are zero-based unless specified. Each call sees the complete input. There is no interaction with other levels.

{RULES[task]}

Write plain strict JavaScript ES2020, including function solve. You may replace the starter. Use a fresh QuickJS Wasm guest per level, 48 MiB memory, 1 MiB stack, no modules, I/O, network, clock, eval, Function constructor, Math.random or external state. Array inputs are mutable. Output is JSON arrays up to depth 3 containing only safe integers, at most 262144 characters. Code limit {MAX_BYTES} UTF-8 bytes. All declarations run anew on each case.

workLeft() starts near {BUDGET[task]} per input and counts down by one at each engine interrupt (roughly ten thousand loop iterations or function calls, varies by operation). It is not milliseconds. Use bounded algorithms and leave room to finish. {specific}

A single failure scores zero on that whole workload. Your gain is a geometric mean of ratios to the starter over levels, inverted for costs. Speed uses the median of paired {unit} ratios. SameGame and Apple add 1 to both scores before the ratio. Practice uses two separate inputs per workload. Your final program counts even if a practice version did better. You have {LIMIT_MINUTES} minutes from first opening this prompt, up to {ATTEMPTS} practice checks and one final submission.

Use the exact same command prefix including your ticket as for brief. Change only the last word to test to send a draft as raw JavaScript on stdin using a quoted shell heredoc. Feedback shows your scores and work on the four practice levels. You may do this twice. Then change the last word to keep1 or keep2 to submit that draft unchanged, or save with a new final program on stdin. Finish with one submission even if a draft could be improved further. Only use these commands. Do not read any other files, run other commands, look up answers, seek help or use other agents. Return only the short SAVED receipt, or report an infrastructure error if the commands are unavailable.

Working starter

{starter(task)}
"""
