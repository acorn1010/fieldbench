# FieldBench

**How much can a coding model improve a program that already works?**

[FieldBench 6](engineering/six/README.md) tests seven engineering tasks, from database repairs to distributed ledgers and cache management. Authors have two practice checks and no writing deadline. The judge scores each program on correctness, decision quality and resource use. See the [five-model results](results/six/hosted/README.md), [calibration results](results/six/README.md) and [blind review](results/six/comparison.md).

## Original benchmark

The model gets 20 minutes per attempt and can test two drafts on practice cases. An automated judge runs the final JavaScript program on unseen inputs, checks its answers and measures the improvement over the starter.

**1×** matches the starter. Cut the cost in half for **2×**, then halve it again for **4×**. The score has no preset ceiling, though each task has its own limits.

[Full results](RESULTS.md) · [Offline scorecard](scorecard.html) · [Run a comparison](RUNNING.md) · [Study plan](PROTOCOL.md)

## Results

All five models used the High setting. The control is a fixed set of solvers chosen on practice cases.

| System | Primary | Fresh cases | Speed | Planning | Services | Games |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 4.941× | 5.108× | 15.981× | 2.594× | 2.128× | 6.756× |
| Opus 5.6 | 4.937× | 5.078× | 17.579× | 2.536× | 2.100× | 6.346× |
| Opus 5.5 | 3.668× | 3.780× | 7.936× | 2.384× | 2.005× | 4.775× |
| Sol | 3.047× | 3.129× | 8.015× | 2.278× | 1.861× | 2.538× |
| Opus 4.8 | 2.305× | 2.331× | 6.233× | 2.025× | 1.678× | 1.334× |
| Control | 1.977× | 1.980× | 4.073× | 1.577× | 1.669× | 1.425× |

**Astra 6.3 and Opus 5.6 finished 0.09% apart on the primary set and 0.59% apart on fresh cases.** Both passed all 2,448 checks. The [uncertainty estimates](RESULTS.md#paired-comparisons) leave room for either model to lead.

Opus 5.6 led all three speed tasks on the primary set. Astra led the other nine tasks. Opus 5.6 scored 34.6% above Opus 5.5 overall, with the largest gains in speed. See the [results by task](RESULTS.md#task-gains-on-the-primary-set).

The four area scores use the primary set. For the fresh set, we ran the same programs on 408 different inputs. The [session audit](RESULTS.md#authoring-conditions) covers time spent, extra commands and two practice issues.

## What's in the benchmark?

| Area | Tasks | Higher scores mean |
| --- | --- | --- |
| Speed | Reuse distance, network capacity, spatial reports | Fewer CPU cycles for exact answers |
| Planning | Delivery routes, machine scheduling, mesh layout | Shorter routes, earlier finishes, less congestion |
| Services | Resilient network, workflow recovery, durable pages | Lower cost while surviving failures or preserving data |
| Games | Railway Company, SameGame, Apple Incremental | More cash, points or production under a fixed turn limit |

Each program must handle two workloads. For example, one Railway Company workload rewards cash after 800 turns. The other ends after 480 turns and also rewards cash at turn 160.

Each model gets **three independent attempts per task**. A wrong answer, invalid plan or missing submission earns zero for that attempt on the affected workload. We average the three attempts, including zeros, then take the geometric mean across workloads. Each area counts for 25% of the overall score.

## Try it

Verify the published scores with Python 3.12. This checks the arithmetic and the source files used for the study.

```sh
git clone https://github.com/acorn1010/fieldbench.git
cd fieldbench
python3 -I -S verify.py --source ef94a3d
```

Try mesh layout on Linux or WSL with Node 24 and npm. The two public examples run locally without a model.

```sh
npm ci --prefix jscheck --ignore-scripts --no-audit --no-fund
python3 bench.py brief mesh
python3 bench.py starter mesh > solver.js
python3 bench.py run mesh solver.js
python3 bench.py run mesh --control 1
```

Edit `solver.js` to put components that exchange heavy traffic closer together. On the first example, the control above cuts congestion cost from 731,190 to 356,093 (**2.053×**).

Run `python3 bench.py list` to pick another task. The [setup guide](RUNNING.md) covers practice feedback, hidden inputs and grading. The [published measurements](results) let you check the scores. Hidden inputs and submitted programs stay private.
