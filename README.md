# FieldBench

**How much can a coding model improve a program that already works?** Give it the starter code, the rules and 20 minutes. Let it test two drafts on four practice cases. Score the final program on unseen inputs. A program that halves the cost earns **2×**. A program that halves the cost again earns **4×**.

FieldBench 2 has 12 JavaScript tasks. Every model gets three independent attempts per task. A host program checks the answers and measures performance. No model awards points.

[Results and uncertainty](RESULTS.md) · [Offline scorecard](scorecard.html) · [Study plan](PROTOCOL.md) · [Run your own study](RUNNING.md)

## Four coding systems on the High setting

| System | Primary | Fresh cases | Speed | Planning | Services | Games |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 4.941× | 5.108× | 15.981× | 2.594× | 2.128× | 6.756× |
| Opus 5.5 | 3.668× | 3.780× | 7.936× | 2.384× | 2.005× | 4.775× |
| Sol | 3.047× | 3.129× | 8.015× | 2.278× | 1.861× | 2.538× |
| Opus 4.8 | 2.305× | 2.331× | 6.233× | 2.025× | 1.678× | 1.334× |
| Control | 1.977× | 1.980× | 4.073× | 1.577× | 1.669× | 1.425× |

The four area columns use the primary cases. All values are multiples of the working starter.

**Astra 6.3 led all 12 tasks on both sets.** Its primary index was 34.7% above Opus 5.5. The gap varied by task. On delivery routes Astra led by 1.2%. On network capacity its gain over the starter was 47.16×, compared with 21.31× for Opus 5.5. Every task kept its own ranking of the four models on fresh inputs.

We chose two comparisons before collecting the new programs. On the primary cases Astra scored **62.2% above Sol** and Opus 5.5 scored **59.1% above Opus 4.8**. Both cleared the study’s 5% threshold after accounting for variation across tasks and attempts. The [intervals](RESULTS.md#paired-comparisons) have no finite upper limit because some resamples gave the lower-scoring model a zero. The other comparisons are descriptive.

The Opus comparison was sensitive to the authoring rules. Removing matched attempts where either session used extra commands reduced the lead to 13.4%. That also removed four whole tasks. The smaller comparison cannot isolate the effect of those commands.

Each model had 36 attempts and 1,224 scheduled case checks per set. The control used one preset per task, selected on practice cases. We generated both sets before collecting new programs. For the repeat we kept every program fixed, switched to the other 408 cases and reversed the execution order. To use the interactive scorecard, download [scorecard.html](scorecard.html) and open it locally.

## Try it

Check the arithmetic with Python 3.12 alone. A full Git clone also lets you check the source files used by the study.

```sh
git clone https://github.com/acorn1010/fieldbench.git
cd fieldbench
python3 -I -S verify.py --source ef94a3d
```

Try a solver on Linux or WSL with Node 24 and npm. These commands use two public examples. They make no calls to a model.

```sh
npm ci --prefix jscheck --ignore-scripts --no-audit --no-fund
python3 bench.py brief mesh
python3 bench.py starter mesh > solver.js
python3 bench.py run mesh solver.js
python3 bench.py run mesh --control 1
```

In the mesh task, `solve(side, flows)` returns one cell number per component. The starter puts connected components next to each other in a list and fills the grid in row order. The judge checks the placement and charges more for links that carry heavy traffic. On the first example, the preset above reduces the cost from 731,190 to 356,093, a gain of 2.053×. Try changing the order in `solver.js` to bring the cost down.

Run `python3 bench.py list` to see all tasks. Run `python3 bench.py smoke` to check all 24 examples. See [the setup guide](RUNNING.md) for fresh workloads, practice feedback, timing and grading.

## What goes into the index?

| Area | Tasks | Higher scores mean |
| --- | --- | --- |
| Speed | Reuse distance, network capacity, spatial reports | Fewer CPU cycles for exact answers |
| Planning | Delivery routes, machine scheduling, mesh layout | Shorter routes, earlier finishes, less congestion |
| Services | Resilient network, workflow recovery, durable pages | Lower cost while surviving failures or preserving data |
| Games | Railway Company, SameGame, Apple Incremental | More cash, points or production under a fixed turn limit |

A single program handles **both workloads** for its task. For example, Railway Company rewards final cash over 800 turns on one workload. On the other, it ends at 480 turns and also rewards cash at turn 160. Every game starts with a complete input and has deterministic rules.

- Each author can request feedback twice. The judge runs each case in a fresh QuickJS guest with 48 MiB and a budget of 4,096 engine interrupts. On plan tasks, `submit(plan)` can save a legal answer before further search. The judge uses the last save only if the program runs out of work. A good first step is to save the starter’s answer before searching for a better one.
- Each workload has 12 hidden cases, or 32 for games. One wrong answer, invalid plan or missing submission scores zero for that attempt on that workload.
- For costs, divide starter cost by candidate cost. For rewards, divide candidate points by starter points. SameGame and Apple add one to both scores. Apple uses logarithmic points. The [results](RESULTS.md) also show raw harvests. Speed uses the median of seven paired timing ratios.
- Average the three attempts on each workload, including zeroes. Take the geometric mean of the six workload averages in each area, then the geometric mean of the four areas. Each area gets 25% weight. The starter scores **1×**.

## How to read the result

The index has **no preset ceiling**. Every fixed task still has a limit. A large multiple can also reflect a weak starter. Compare models on matching tasks, inputs, timers and rules. Check the [upper bounds and observed gains](RESULTS.md#how-much-room-remains) when deciding whether to keep a task.

**Keep the three attempts.** With the same programs, changing cases moved each overall score by less than 4%. For three of the four models, the median gap per workload was larger between different attempts than between runs of the same program on new cases. Using only one attempt per task would have given Sol an overall zero in two thirds of the combinations we could form from its entries. Two Railway programs ran out of work on a single busy case. See [attempt variation](RESULTS.md#what-varied-more-the-program-or-the-test-cases) and [the fallback check](RESULTS.md#what-if-the-judge-supplied-a-fallback).

Watch for tasks that get too easy. On the primary cases, even an ideal solution could improve on the best model by at most 14.2% on durable pages and 17.4% on machine scheduling. On SameGame, one program achieved 10.54×. The leading model’s score across all three attempts was 9.20×.

Edition 2 replaces conflict packing and replica placement with mesh layout and resilient network design. It retains all 60 earlier submissions from Astra 6.3 and Opus 5.5 on the ten unchanged tasks. The other 84 attempts were new. One Opus 4.8 session missed the deadline with no saved draft. That attempt scored zero. We graded all 143 submitted programs on both sets. Changes to the task mix and inputs make scores across editions hard to compare.

This study measures **coding and optimization under these conditions**. The coordinator used the Astra family and chose the tasks. Tool access relied on cooperation. The [audit](RESULTS.md#authoring-conditions) reports extra commands, timing differences and a comparison that excludes affected pairs. The authoring shells, token budgets and actual time used could differ. Four models and twelve problems cannot establish a scale for general intelligence.

## What you can reproduce

The repository includes [task rules](field/tasks.py), [starters](field/starters), [public examples](examples), [generators](field/data.py), [the judge](field/judge.py), [independent checks](field/audit.py) and [numerical records](results). The [study commit](https://github.com/acorn1010/fieldbench/tree/ef94a3d12e78e4c4050283e357bf98500f628123) preserves the original measurement code. The current runner also supports a Linux thread clock. To build an offline scorecard for another study, follow [the report steps](RUNNING.md#check-the-numbers).

You can verify how the measurements produce each score and run a new comparison. The hidden cases, solver source, submitted plans and provider transcripts stay private. Public hashes let an auditor with the archive check that it matches the records. They cannot independently establish what a private program did. Run untrusted authors and programs on an isolated host without credentials.
