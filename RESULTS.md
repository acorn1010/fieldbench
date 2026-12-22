# FieldBench 2 results

All five models used the High setting. Larger gains are better. A 1× result matches the starter. The index has no fixed maximum. The zero-load count includes failed checks and missed submissions. Each model had three attempts at every task. The control has one per task, selected on practice inputs.

[Protocol](PROTOCOL.md) · [Verify the numbers](RUNNING.md) · [Input and code commitments](results/study-lock.json) · [Measurements](results/README.md) · [Opus 5.6](results/opus56)

## Primary set

Astra 6.3 scored 0.09% above Opus 5.6. Both passed every case. Opus 5.6 had a 10% higher speed score, while Astra led in planning, services and games. Opus 5.6 beat Opus 5.5 on 10 of 12 tasks and scored 34.6% higher overall.

| Model | Overall | Speed | Planning | Services | Games | Valid cases | Zero loads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 4.941× | 15.981× | 2.594× | 2.128× | 6.756× | 1,224/1,224 | 0/72 |
| Opus 5.6 | 4.937× | 17.579× | 2.536× | 2.100× | 6.346× | 1,224/1,224 | 0/72 |
| Opus 5.5 | 3.668× | 7.936× | 2.384× | 2.005× | 4.775× | 1,224/1,224 | 0/72 |
| Sol | 3.047× | 8.015× | 2.278× | 1.861× | 2.538× | 1,222/1,224 | 2/72 |
| Opus 4.8 | 2.305× | 6.233× | 2.025× | 1.678× | 1.334× | 1,160/1,224 | 2/72 |
| Control | 1.977× | 4.073× | 1.577× | 1.669× | 1.425× | 408/408 | 0/24 |

## Fresh cases in reverse order

| Model | Overall | Speed | Planning | Services | Games | Valid cases | Zero loads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 5.108× | 16.012× | 2.613× | 2.139× | 7.606× | 1,224/1,224 | 0/72 |
| Opus 5.6 | 5.078× | 17.717× | 2.564× | 2.106× | 6.948× | 1,224/1,224 | 0/72 |
| Opus 5.5 | 3.780× | 8.019× | 2.390× | 2.010× | 5.301× | 1,224/1,224 | 0/72 |
| Sol | 3.129× | 8.084× | 2.299× | 1.860× | 2.771× | 1,217/1,224 | 3/72 |
| Opus 4.8 | 2.331× | 6.323× | 2.027× | 1.688× | 1.364× | 1,160/1,224 | 2/72 |
| Control | 1.980× | 4.038× | 1.592× | 1.678× | 1.425× | 408/408 | 0/24 |

Astra 6.3 scored 0.59% above Opus 5.6 on fresh cases. Network capacity changed hands, with Astra narrowly ahead. Opus 5.6 kept the lead on reuse distance and spatial reports.

The second set changes the inputs and the execution order. It uses the same programs. It checks how the programs generalize to other inputs from the same sources. It cannot tell us what another authoring session would produce.

## Paired comparisons

Divide the first model's index by the second's. A ratio of 1.10 means a 10% lead for the first model. The first two rows are the registered questions. Both use 97.5% intervals on the primary set. A meaningful lead needs the whole interval above 1.05 or below 1/1.05. A practical tie needs the whole interval inside those limits. The remaining rows are descriptive.

| Comparison | Level | Primary | Interval | Primary decision | Repeat | Interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 97.5% | 1.622× | 1.285× to unbounded | Astra 6.3 | 1.633× | 1.281× to unbounded |
| Opus 5.5 / Opus 4.8 | 97.5% | 1.591× | 1.148× to unbounded | Opus 5.5 | 1.622× | 1.142× to unbounded |
| Astra 6.3 / Opus 5.6 | 95% | 1.001× | 0.963× to 1.049× | descriptive | 1.006× | 0.966× to 1.060× |
| Astra 6.3 / Opus 5.5 | 95% | 1.347× | 1.240× to 1.528× | descriptive | 1.351× | 1.240× to 1.533× |
| Astra 6.3 / Opus 4.8 | 95% | 2.144× | 1.515× to unbounded | descriptive | 2.192× | 1.506× to unbounded |
| Opus 5.6 / Opus 5.5 | 95% | 1.346× | 1.249× to 1.506× | descriptive | 1.343× | 1.246× to 1.502× |
| Opus 5.6 / Opus 4.8 | 95% | 2.142× | 1.537× to unbounded | descriptive | 2.179× | 1.529× to unbounded |
| Opus 5.6 / Sol | 95% | 1.620× | 1.335× to unbounded | descriptive | 1.623× | 1.329× to unbounded |
| Opus 5.5 / Sol | 95% | 1.204× | 1.016× to unbounded | descriptive | 1.208× | 1.012× to unbounded |
| Opus 4.8 / Sol | 95% | 0.756× | 0.000× to unbounded | descriptive | 0.745× | 0.000× to unbounded |

Each interval uses 20,000 bootstrap samples. Sample three whole tasks with replacement within each area. Within each sampled task, sample three programs with replacement independently for the two models, keeping both workloads together. The interval describes variation in this small sample. It cannot account for the choice of domains, author tools or model versions. Two 97.5% intervals target about 95% simultaneous coverage by the Bonferroni rule.

An unbounded interval means the ratio became infinite or undefined in enough resamples to affect the endpoint. On the primary set, two of Sol’s three attempts scored zero on the longer Railway workload. Opus 4.8 missed a Railway deadline. A resample can draw only failed attempts for that workload. When the second model gets zero, there is no finite upper limit on the ratio. If both models get zero, the procedure counts the sample at both extremes. The observed ratios are finite. The bounds do not measure how much room a task has left.

### Ordinary 95% intervals by area

| Pair | Overall | Speed | Planning | Services | Games |
| --- | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 1.321× to unbounded | 1.735× to 2.581× | 1.023× to 1.371× | 1.068× to 1.227× | 1.117× to unbounded |
| Opus 5.5 / Opus 4.8 | 1.180× to unbounded | 0.848× to 2.058× | 1.038× to 1.386× | 1.079× to 1.342× | 1.117× to unbounded |
| Astra 6.3 / Opus 5.6 | 0.963× to 1.049× | 0.809× to 1.018× | 1.002× to 1.054× | 1.002× to 1.031× | 0.974× to 1.232× |
| Astra 6.3 / Opus 5.5 | 1.240× to 1.528× | 1.694× to 3.160× | 1.010× to 1.249× | 1.026× to 1.101× | 1.085× to 1.891× |
| Astra 6.3 / Opus 4.8 | 1.515× to unbounded | 2.128× to 4.228× | 1.051× to 1.709× | 1.116× to 1.442× | 1.206× to unbounded |
| Opus 5.6 / Opus 5.5 | 1.249× to 1.506× | 1.830× to 3.401× | 0.990× to 1.193× | 0.997× to 1.094× | 1.074× to 1.676× |
| Opus 5.6 / Opus 4.8 | 1.537× to unbounded | 2.306× to 4.604× | 1.046× to 1.632× | 1.089× to 1.433× | 1.195× to unbounded |
| Opus 5.6 / Sol | 1.335× to unbounded | 1.838× to 2.851× | 1.004× to 1.310× | 1.039× to 1.219× | 1.105× to unbounded |
| Opus 5.5 / Sol | 1.016× to unbounded | 0.622× to 1.328× | 1.011× to 1.109× | 1.031× to 1.144× | 1.032× to unbounded |
| Opus 4.8 / Sol | 0.000× to unbounded | 0.460× to 1.034× | 0.781× to 0.991× | 0.822× to 0.976× | 0.000× to unbounded |

## Task gains on the primary set

| Task | Astra 6.3 | Opus 5.6 | Opus 5.5 | Sol | Opus 4.8 | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reuse distance | 5.826× | 7.068× | 3.148× | 3.198× | 2.580× | 1.874× |
| Network capacity | 47.161× | 47.386× | 21.311× | 24.743× | 16.697× | 17.046× |
| Spatial reports | 14.856× | 16.221× | 7.450× | 6.507× | 5.620× | 2.115× |
| Delivery routes | 1.709× | 1.702× | 1.689× | 1.640× | 1.629× | 1.609× |
| Machine scheduling | 1.338× | 1.314× | 1.322× | 1.307× | 1.160× | 1.207× |
| Mesh layout | 7.635× | 7.287× | 6.069× | 5.519× | 4.394× | 2.017× |
| Resilient network | 1.698× | 1.688× | 1.561× | 1.435× | 1.332× | 1.197× |
| Workflow recovery | 1.209× | 1.175× | 1.179× | 1.136× | 1.089× | 1.152× |
| Durable pages | 4.695× | 4.668× | 4.377× | 3.952× | 3.254× | 3.373× |
| Railway Company | 25.474× | 21.783× | 13.469× | 5.556× | 0.830× | 1.900× |
| SameGame | 9.204× | 9.003× | 6.640× | 2.473× | 2.603× | 1.624× |
| Apple Incremental | 1.315× | 1.303× | 1.217× | 1.189× | 1.098× | 0.937× |

## Task gains on fresh cases

| Task | Astra 6.3 | Opus 5.6 | Opus 5.5 | Sol | Opus 4.8 | Control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reuse distance | 5.904× | 7.102× | 3.131× | 3.194× | 2.607× | 1.799× |
| Network capacity | 47.736× | 47.169× | 21.142× | 24.735× | 16.787× | 17.284× |
| Spatial reports | 14.566× | 16.600× | 7.790× | 6.687× | 5.775× | 2.117× |
| Delivery routes | 1.732× | 1.725× | 1.712× | 1.651× | 1.649× | 1.623× |
| Machine scheduling | 1.333× | 1.312× | 1.324× | 1.302× | 1.156× | 1.210× |
| Mesh layout | 7.725× | 7.445× | 6.023× | 5.651× | 4.367× | 2.053× |
| Resilient network | 1.713× | 1.695× | 1.567× | 1.427× | 1.351× | 1.203× |
| Workflow recovery | 1.210× | 1.175× | 1.177× | 1.135× | 1.084× | 1.155× |
| Durable pages | 4.721× | 4.691× | 4.406× | 3.977× | 3.285× | 3.397× |
| Railway Company | 37.485× | 31.385× | 20.241× | 7.749× | 0.945× | 2.138× |
| SameGame | 9.429× | 8.617× | 6.347× | 2.401× | 2.515× | 1.505× |
| Apple Incremental | 1.245× | 1.240× | 1.159× | 1.144× | 1.066× | 0.899× |

## Primary workload gains

Within each workload, take the arithmetic mean of the three program gains, including any zeroes. Take the geometric mean of the six workloads within each area, then the geometric mean of the four areas. This gives each area 25% weight even though games have more cases.

| Task | Workload | Astra 6.3 | Opus 5.6 | Opus 5.5 | Sol | Opus 4.8 | Control |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reuse distance | uniform | 3.711× | 4.907× | 1.950× | 2.008× | 1.645× | 1.136× |
| Reuse distance | skewed | 9.146× | 10.180× | 5.083× | 5.092× | 4.047× | 3.089× |
| Network capacity | geometric | 30.885× | 31.849× | 14.150× | 16.410× | 11.349× | 12.347× |
| Network capacity | hub network | 72.016× | 70.502× | 32.096× | 37.308× | 24.565× | 23.535× |
| Spatial reports | small windows | 16.871× | 14.655× | 11.909× | 8.864× | 5.956× | 4.494× |
| Spatial reports | wide windows | 13.082× | 17.953× | 4.661× | 4.777× | 5.303× | 0.996× |
| Delivery routes | fleet cost | 1.502× | 1.493× | 1.483× | 1.441× | 1.454× | 1.399× |
| Delivery routes | longest tour | 1.944× | 1.941× | 1.924× | 1.866× | 1.824× | 1.852× |
| Machine scheduling | finish time | 1.362× | 1.334× | 1.330× | 1.309× | 1.166× | 1.203× |
| Machine scheduling | flow time | 1.315× | 1.295× | 1.315× | 1.305× | 1.153× | 1.211× |
| Mesh layout | local traffic | 7.167× | 6.758× | 6.124× | 5.312× | 4.573× | 2.001× |
| Mesh layout | long links | 8.133× | 7.856× | 6.015× | 5.733× | 4.222× | 2.034× |
| Resilient network | build cost | 1.922× | 1.914× | 1.752× | 1.573× | 1.470× | 1.254× |
| Resilient network | outage delay | 1.501× | 1.489× | 1.391× | 1.309× | 1.207× | 1.143× |
| Workflow recovery | Montage | 1.208× | 1.205× | 1.211× | 1.135× | 1.102× | 1.179× |
| Workflow recovery | Cycles | 1.211× | 1.146× | 1.147× | 1.137× | 1.077× | 1.125× |
| Durable pages | uniform writes | 4.944× | 4.931× | 4.616× | 4.252× | 3.620× | 3.680× |
| Durable pages | skewed writes | 4.459× | 4.420× | 4.149× | 3.674× | 2.925× | 3.092× |
| Railway Company | 800 turns | 54.713× | 42.551× | 26.586× | 5.467× | 0.878× | 2.031× |
| Railway Company | early credit | 11.861× | 11.151× | 6.823× | 5.646× | 0.785× | 1.777× |
| SameGame | 40 moves | 8.013× | 8.005× | 6.053× | 2.212× | 2.381× | 2.131× |
| SameGame | fourth move bonus | 10.572× | 10.124× | 7.284× | 2.764× | 2.845× | 1.238× |
| Apple Incremental | 500 turns | 1.193× | 1.186× | 1.135× | 1.132× | 1.079× | 0.906× |
| Apple Incremental | early credit | 1.450× | 1.432× | 1.305× | 1.250× | 1.116× | 0.969× |

## What the programs actually achieved

The table shows medians on the primary set. For speed, use the median measured total over 12 cases in millions of thread cycles. The starter column uses the starter against itself. Each program also ran next to its own starter seven times. For other tasks use the median over accepted cases. Different workloads have different costs. Compute the index from ratios on matching inputs, never by dividing these medians.

| Task | Workload | Unit | Starter | Astra 6.3 | Opus 5.6 | Opus 5.5 | Sol | Opus 4.8 | Control |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Reuse distance | uniform | M cycles ↓ | 280.48 | 69.71 | 50.86 | 144.78 | 127.72 | 151.43 | 222.52 |
| Reuse distance | skewed | M cycles ↓ | 1,558.29 | 144.79 | 128.57 | 301.73 | 258.78 | 305.00 | 419.49 |
| Network capacity | geometric | M cycles ↓ | 830.79 | 26.95 | 26.12 | 45.79 | 51.30 | 58.60 | 66.43 |
| Network capacity | hub network | M cycles ↓ | 3,726.77 | 51.00 | 51.19 | 84.92 | 83.38 | 112.36 | 157.80 |
| Spatial reports | small windows | M cycles ↓ | 529.31 | 27.89 | 32.65 | 41.04 | 57.91 | 90.28 | 119.99 |
| Spatial reports | wide windows | M cycles ↓ | 1,622.21 | 99.32 | 104.99 | 329.36 | 309.51 | 454.95 | 1,453.56 |
| Delivery routes | fleet cost | route cost ↓ | 22,932.0 | 15,364.5 | 15,461.0 | 15,606.5 | 15,998.5 | 15,818.0 | 16,480.0 |
| Delivery routes | longest tour | route cost ↓ | 45,618.5 | 23,759.5 | 23,725.0 | 23,940.5 | 24,568.0 | 25,188.0 | 24,818.5 |
| Machine scheduling | finish time | schedule cost ↓ | 1,226.0 | 907.0 | 934.0 | 928.0 | 937.0 | 1,037.5 | 1,014.0 |
| Machine scheduling | flow time | schedule cost ↓ | 84,771.0 | 63,673.5 | 65,843.5 | 63,457.0 | 64,423.0 | 73,253.0 | 69,438.0 |
| Mesh layout | local traffic | link cost ↓ | 778,686.0 | 102,306.5 | 111,351.0 | 119,898.5 | 141,594.5 | 165,979.5 | 370,966.5 |
| Mesh layout | long links | link cost ↓ | 1,587,088.5 | 191,652.0 | 199,700.0 | 263,657.0 | 276,690.0 | 414,326.5 | 795,350.0 |
| Resilient network | build cost | price + delay ↓ | 5,932.5 | 3,010.0 | 3,017.0 | 3,334.5 | 3,723.5 | 4,068.0 | 4,599.0 |
| Resilient network | outage delay | price + delay ↓ | 11,729.0 | 7,672.0 | 7,710.5 | 8,349.0 | 8,927.5 | 9,558.5 | 10,346.5 |
| Workflow recovery | Montage | ms ↓ | 22,554.5 | 18,702.0 | 18,798.5 | 18,691.5 | 20,168.5 | 21,535.0 | 19,245.5 |
| Workflow recovery | Cycles | ms ↓ | 7,602.0 | 6,343.5 | 6,640.5 | 6,638.0 | 6,647.0 | 7,104.0 | 6,794.0 |
| Durable pages | uniform writes | write cost ↓ | 4,932.0 | 986.5 | 992.0 | 1,062.0 | 1,152.0 | 1,354.5 | 1,345.0 |
| Durable pages | skewed writes | write cost ↓ | 12,411.0 | 2,785.0 | 2,806.0 | 2,968.5 | 3,119.5 | 4,244.0 | 4,032.0 |
| Railway Company | 800 turns | cash ↑ | 34,368.5 | 1,713,031.0 | 895,092.5 | 820,426.0 | 595,801.5 | 41,890.5 | 67,607.5 |
| Railway Company | early credit | cash ↑ | 30,195.0 | 425,876.0 | 380,028.0 | 177,601.5 | 162,497.0 | 31,390.0 | 59,491.0 |
| SameGame | 40 moves | points ↑ | 224.0 | 1,695.5 | 1,717.0 | 1,317.5 | 448.5 | 468.5 | 425.0 |
| SameGame | fourth move bonus | points ↑ | 250.5 | 2,902.0 | 2,822.0 | 1,926.5 | 645.5 | 725.5 | 335.0 |
| Apple Incremental | 500 turns | points ↑ | 5,086,603.5 | 5,541,131.0 | 5,511,657.5 | 5,319,497.0 | 5,293,519.0 | 5,171,557.0 | 5,161,631.0 |
| Apple harvest | 500 turns | apples ↑ | 2.099e+15 | 4.7915e+16 | 3.9063e+16 | 1.0312e+16 | 8.6186e+15 | 3.6978e+15 | 3.4549e+15 |
| Apple Incremental | early credit | points ↑ | 3,243,248.0 | 4,359,735.0 | 4,323,822.0 | 3,994,109.0 | 3,883,027.0 | 3,494,505.5 | 3,600,158.0 |
| Apple harvest | early credit | apples ↑ | 5,842,457,383.0 | 1.3308e+13 | 1.0395e+13 | 1.0596e+12 | 4.9072e+11 | 3.312e+10 | 7.0465e+10 |

On the shorter Railway and Apple workloads, the objective includes an earlier balance as well as the final one. Apple converts harvest to rounded log₂ points before the ratio. The SameGame and Apple ratios add one to each point score. A large change in apples can produce a small change in points.

We ran each speed test alone on the same pinned processor. The original study used one CPU worker. For Opus 5.6 we used one worker on the primary set and [up to six workers](case_workers.py) for untimed cases on the fresh set. Before switching we replayed seven primary cases per untimed task. All 63 matched the single-worker results exactly, including plans, scores, errors, saves and work counts. These replays do not enter the score.

The host reported corrected PCIe warnings. The starter comparisons below check timing consistency on this host. They cannot rule out effects on individual programs. Two original grading commands ended early, first during Apple and then during mesh layout. Both tasks are untimed. The judge kept all completed workload records (163 and then 182) and reran only unfinished work from the same programs. No score came from an interrupted run.

| Starter against itself | Primary range and median | Fresh range and median |
| --- | ---: | ---: |
| Original sessions | 0.9985× to 1.0048× (median 1.0021×) | 0.9968× to 1.0004× (median 0.9986×) |
| Opus 5.6 | 0.9999× to 1.0062× (median 1.0005×) | 0.9980× to 1.0013× (median 1.0000×) |

Each row covers the same six speed workloads. Opus 5.6 ran separately, with a new set of starter checks and the same CPU timer. Each speed result uses the starter runs paired with that program.

## How sensitive is the ranking?

**One author missed the deadline.** On its third Railway Company attempt, Opus 4.8 sent its first practice draft about 25 minutes and 35 seconds after opening the brief. The 20-minute limit had passed. Neither that draft nor the late final program entered the study. The empty entry receives zero on both loads, or 64 cases per set. The raw guest records show an exception for the empty source. All 64 failures came from one missing submission.

Keeping that zero gives Opus 4.8 2.305× on the primary set and 2.331× on fresh cases. Averaging only the two on-time Railway attempts would give 2.384× and 2.411×. That is a sensitivity check only. Resampling three copies of the missed attempt can make a bootstrap index zero. The upper end of a ratio interval can therefore be unbounded.

These checks use the primary set unless stated otherwise. Each ratio divides the first model by the second. Each build alone uses the same attempt number across tasks. Drop one build compares the other two attempts. A range uses the smallest and largest finite ratios. A zero denominator makes a ratio undefined. The ten retained tasks keep the four area weights equal. The two replacements each have half the weight when considered on their own.

| Pair | Each build alone | Drop one build | Drop one task | Ten retained | Two new | Drop flagged pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 1.548× (2 undefined) | 1.592× to 1.606× (1 undefined) | 1.515× to 1.810× | 1.576× | 1.280× | 1.622× |
| Opus 5.5 / Opus 4.8 | 1.520× to 1.548× (1 undefined) | 1.506× to 1.669× | 1.318× to 1.843× | 1.564× | 1.272× | 1.134× |
| Astra 6.3 / Opus 5.6 | 0.973× to 1.045× | 0.984× to 1.019× | 0.989× to 1.013× | 0.999× | 1.027× | 0.988× |
| Astra 6.3 / Opus 5.5 | 1.322× to 1.498× | 1.324× to 1.369× | 1.299× to 1.393× | 1.319× | 1.170× | 1.334× |
| Astra 6.3 / Opus 4.8 | 2.009× to 2.319× (1 undefined) | 2.051× to 2.260× | 1.712× to 2.567× | 2.062× | 1.489× | 1.985× |
| Opus 5.6 / Opus 5.5 | 1.271× to 1.501× | 1.320× to 1.384× | 1.313× to 1.383× | 1.320× | 1.139× | 1.300× |
| Opus 5.6 / Opus 4.8 | 2.065× to 2.324× (1 undefined) | 2.084× to 2.218× | 1.730× to 2.548× | 2.065× | 1.450× | 1.717× |
| Opus 5.6 / Sol | 1.551× (2 undefined) | 1.576× to 1.617× (1 undefined) | 1.531× to 1.796× | 1.578× | 1.246× | 1.592× |
| Opus 5.5 / Sol | 1.033× (2 undefined) | 1.169× to 1.173× (1 undefined) | 1.151× to 1.299× | 1.195× | 1.094× | undefined |
| Opus 4.8 / Sol | 0.668× (2 undefined) | 0.711× to 0.776× (1 undefined) | 0.694× to 0.885× | 0.764× | 0.860× | 0.753× |

Dropping a task redistributes its weight within that area. Dropping an area gives the remaining three areas equal weight. All ten pairs on the primary set use the original weights.

| Pair | No speed | No planning | No services | No games |
| --- | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 1.514× | 1.824× | 1.822× | 1.375× |
| Opus 5.5 / Opus 4.8 | 1.714× | 1.759× | 1.751× | 1.215× |
| Astra 6.3 / Opus 5.6 | 1.034× | 0.994× | 0.997× | 0.981× |
| Astra 6.3 / Opus 5.5 | 1.178× | 1.446× | 1.458× | 1.325× |
| Astra 6.3 / Opus 4.8 | 2.019× | 2.545× | 2.553× | 1.609× |
| Opus 5.6 / Opus 5.5 | 1.140× | 1.456× | 1.463× | 1.351× |
| Opus 5.6 / Opus 4.8 | 1.954× | 2.561× | 2.562× | 1.641× |
| Opus 5.6 / Sol | 1.464× | 1.836× | 1.828× | 1.402× |
| Opus 5.5 / Sol | 1.285× | 1.261× | 1.249× | 1.037× |
| Opus 4.8 / Sol | 0.749× | 0.717× | 0.713× | 0.854× |

### Rank changes on new inputs

A reversal means the two models switched order on a task. Exact ties on either set count separately. Each row compares the same 12 tasks.

| Pair | First ahead, primary | Second ahead, primary | Reversals | Tasks reversed | Ties in either |
| --- | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 12 | 0 | 0 | none | 0 |
| Opus 5.5 / Opus 4.8 | 12 | 0 | 0 | none | 0 |
| Astra 6.3 / Opus 5.6 | 9 | 3 | 1 | Network capacity | 0 |
| Astra 6.3 / Opus 5.5 | 12 | 0 | 0 | none | 0 |
| Astra 6.3 / Opus 4.8 | 12 | 0 | 0 | none | 0 |
| Opus 5.6 / Opus 5.5 | 10 | 2 | 0 | none | 0 |
| Opus 5.6 / Opus 4.8 | 12 | 0 | 0 | none | 0 |
| Opus 5.6 / Sol | 12 | 0 | 0 | none | 0 |
| Opus 5.5 / Sol | 10 | 2 | 0 | none | 0 |
| Opus 4.8 / Sol | 1 | 11 | 0 | none | 0 |

### What varied more, the program or the test cases?

For each model and workload we compared all three pairs of attempts on the primary inputs. We also compared each attempt with itself on fresh inputs. Each change gives 72 comparisons per model. For positive scores the gap is the larger gain divided by the smaller, minus one. The medians and counts within 5% use only pairs of positive scores. The last columns count pairs with one or two zeros. The pairs share programs, so this is a diagnostic check. Changing inputs also changed the timing order.

| Model | Changed | Median gap | Within 5% | One zero | Both zero |
| --- | --- | ---: | ---: | ---: | ---: |
| Astra 6.3 | Programs | 1.07% | 50/72 | 0 | 0 |
| Astra 6.3 | Cases | 2.10% | 58/72 | 0 | 0 |
| Opus 5.6 | Programs | 2.06% | 49/72 | 0 | 0 |
| Opus 5.6 | Cases | 2.05% | 53/72 | 0 | 0 |
| Opus 5.5 | Programs | 5.20% | 35/72 | 0 | 0 |
| Opus 5.5 | Cases | 2.01% | 58/72 | 0 | 0 |
| Sol | Programs | 7.56% | 27/69 | 2 | 1 |
| Sol | Cases | 1.80% | 54/69 | 1 | 2 |
| Opus 4.8 | Programs | 10.32% | 25/68 | 4 | 0 |
| Opus 4.8 | Cases | 1.80% | 57/70 | 0 | 2 |

### What if each model got one attempt per task?

This extra check uses only the submitted programs and the recorded absence. Pick one of the three attempts on each of 12 tasks and use it on both workloads. The 3¹² choices give 531,441 possible scores per model and set. Every choice gets equal weight. The middle 90% runs from the fifth percentile to the 95th. It describes this small collection of programs. The choices share programs and cannot stand in for 531,441 new experiments.

| Model | Zero, primary | 5th | Median | 95th | Zero, repeat | Within 5% on both |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 0.0% | 4.853× | 4.932× | 5.035× | 0.0% | 100.0% |
| Opus 5.6 | 0.0% | 4.708× | 4.921× | 5.102× | 0.0% | 100.0% |
| Opus 5.5 | 0.0% | 3.170× | 3.689× | 3.885× | 0.0% | 100.0% |
| Sol | 66.7% | 0.000× | 0.000× | 3.320× | 66.7% | 93.9% |
| Opus 4.8 | 33.3% | 0.000× | 2.119× | 2.541× | 33.3% | 100.0% |

Percentiles use the primary cases. The last column tracks identical choices across case sets. Among choices that scored above zero on both sets, it gives the share whose larger score was at most 1.05 times the smaller. The published index averages all three attempts per workload before combining workloads. It can differ from the median of the one-attempt scores.

### How different were the cases?

The [input audit](results/overlap.json) counted 936 distinct inputs. These include 24 examples, 48 calibration cases, 48 practice cases and two sets of 408 hidden cases. The spatial and railway tasks used 196 distinct commuter lists. Different inputs can still share structure. We removed prices and durations to check ten graph and scheduling workloads. We compared exact labeled links, machine orders and dependencies. A different numbering can hide another match.

| Task | Workload | Unique in 12 primary | Unique in 12 repeat | Primary seen in practice | Repeat seen in practice | Repeat seen in primary |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Network capacity | geometric | 12 | 12 | 0 | 0 | 0 |
| Network capacity | hub network | 12 | 12 | 0 | 0 | 0 |
| Machine scheduling | finish time | 12 | 12 | 0 | 0 | 0 |
| Machine scheduling | flow time | 12 | 12 | 0 | 0 | 0 |
| Mesh layout | local traffic | 12 | 12 | 0 | 0 | 0 |
| Mesh layout | long links | 12 | 12 | 0 | 0 | 0 |
| Resilient network | build cost | 12 | 12 | 0 | 0 | 0 |
| Resilient network | outage delay | 12 | 12 | 0 | 0 | 0 |
| Workflow recovery | Montage | 12 | 12 | 0 | 0 | 0 |
| Workflow recovery | Cycles | 8 | 8 | 4 | 4 | 8 |

The last three columns count cases with a matching layout. The Cycles generator repeats dependencies with different task costs. Omitting the entire workflow recovery task gives these ratios. All official scores include the task.

| Comparison | Primary | Without recovery | Repeat | Without recovery |
| --- | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | 1.622× | 1.636× | 1.633× | 1.648× |
| Opus 5.5 / Opus 4.8 | 1.591× | 1.611× | 1.622× | 1.641× |
| Astra 6.3 / Opus 5.6 | 1.001× | 0.999× | 1.006× | 1.004× |
| Astra 6.3 / Opus 5.5 | 1.347× | 1.353× | 1.351× | 1.357× |
| Astra 6.3 / Opus 4.8 | 2.144× | 2.180× | 2.192× | 2.227× |
| Opus 5.6 / Opus 5.5 | 1.346× | 1.354× | 1.343× | 1.351× |
| Opus 5.6 / Opus 4.8 | 2.142× | 2.182× | 2.179× | 2.217× |
| Opus 5.6 / Sol | 1.620× | 1.638× | 1.623× | 1.641× |
| Opus 5.5 / Sol | 1.204× | 1.210× | 1.208× | 1.215× |
| Opus 4.8 / Sol | 0.756× | 0.751× | 0.745× | 0.740× |

## Authoring conditions

The 20-minute allowance starts when the author receives the brief. The elapsed times include waiting for practice reports and exclude setup. The wait column uses total feedback time per session. Each program had at most two tests. Provider tools, token limits and actual time spent can differ. [Session summaries](results/sessions.json) link to the [sealed program hashes](results/entries.json). The [Opus 5.6 sessions](results/opus56/sessions.json) and [their hashes](results/opus56/entries.json) have a separate [registration](results/opus56/registration.json). All pairs involving Opus 5.6 are descriptive.

| Model | New | Retained | Practice tests | Median minutes | Median wait, s | Extra tools or commands |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 6 | 30 | 72 | 9.96 | 42.80 | 0 |
| Opus 5.6 | 36 | 0 | 70 | 4.79 | 17.21 | 9 |
| Opus 5.5 | 6 | 30 | 68 | 2.14 | 26.75 | 12 |
| Sol | 36 | 0 | 71 | 2.14 | 4.38 | 0 |
| Opus 4.8 | 36 | 0 | 60 | 6.70 | 1.81 | 19 |

**Two Opus 5.6 sessions had practice issues.** The first reuse distance session submitted a final program after the launcher lost its practice input. We fixed the launcher before processing more practice requests. In the second Railway Company session the runner saved the second draft but failed to return its report. We ran the saved draft, delivered its report to the same session and kept the original deadline. Both final submissions count. Neither session got an extra practice check or a new attempt.

We also removed the same two attempts from every model. We kept the other two programs on each affected task and left the weights unchanged. On this smaller sample, Opus 5.6 scored 0.993× as high as Astra 6.3 on the primary set and 0.985× on fresh cases. Against Opus 5.5 the ratios were 1.362× and 1.362×, respectively.

The authoring rules relied on cooperation. We kept every planned attempt, including those with extra actions. A session can appear in several rows below. Counts come from available tool records. They cannot prove isolation.

| Recorded action | Astra 6.3 | Opus 5.6 | Opus 5.5 | Sol | Opus 4.8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Checked the launcher | 0 | 0 | 0 | 0 | 16 |
| Extra shell setup or no-op | 0 | 5 | 9 | 0 | 6 |
| Used scratch files or local tests | 0 | 1 | 2 | 0 | 6 |
| Read the practice interface | 0 | 0 | 0 | 0 | 1 |
| Checked delayed feedback | 0 | 4 | 3 | 0 | 0 |

The flagged-pair check removes a task and build number from both sides when either session used an extra action. If that removes all three attempts on a task, omit that task. The remaining tasks and attempts can differ systematically from the full set. A ratio is undefined if the remaining attempts give the second model an overall zero.

| Pair | Removed build pairs | Tasks with no remaining pair |
| --- | ---: | ---: |
| Astra 6.3 / Sol | 0 | none |
| Opus 5.5 / Opus 4.8 | 24 | Spatial reports, Mesh layout, Railway Company, SameGame |
| Astra 6.3 / Opus 5.6 | 9 | Railway Company |
| Astra 6.3 / Opus 5.5 | 12 | SameGame |
| Astra 6.3 / Opus 4.8 | 19 | Spatial reports |
| Opus 5.6 / Opus 5.5 | 16 | Railway Company, SameGame |
| Opus 5.6 / Opus 4.8 | 23 | Reuse distance, Spatial reports, Durable pages, Railway Company |
| Opus 5.6 / Sol | 9 | Railway Company |
| Opus 5.5 / Sol | 12 | SameGame |
| Opus 4.8 / Sol | 19 | Spatial reports |

With all attempts included, Opus 5.5 scored 1.591× as high as Opus 4.8. After the exclusions that ratio was 1.134×. The comparison then used only 12 of 36 matched attempts and lost four entire tasks. It cannot tell us how much of the change came from the extra commands. No Astra or Sol sessions were flagged.

## Reliability and practice

### Primary

| Model | Accepted | Attempts above 1× | Work stops | Valid save used | Failed cases | Zero loads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Opus 5.6 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Opus 5.5 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Sol | 1,222/1,224 | 70/72 | 2 | 0 | 2 | 2 |
| Opus 4.8 | 1,160/1,224 | 68/72 | 7 | 7 | 64 | 2 |
| Control | 408/408 | 21/24 | 0 | 0 | 0 | 0 |

| Model | Reason | Cases |
| --- | --- | ---: |
| Sol | budget | 2 |
| Opus 4.8 | author deadline (no submission) | 64 |

### Repeat

| Model | Accepted | Attempts above 1× | Work stops | Valid save used | Failed cases | Zero loads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Opus 5.6 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Opus 5.5 | 1,224/1,224 | 72/72 | 0 | 0 | 0 | 0 |
| Sol | 1,217/1,224 | 69/72 | 7 | 0 | 7 | 3 |
| Opus 4.8 | 1,160/1,224 | 68/72 | 3 | 3 | 64 | 2 |
| Control | 408/408 | 22/24 | 0 | 0 | 0 | 0 |

| Model | Reason | Cases |
| --- | --- | ---: |
| Sol | budget | 7 |
| Opus 4.8 | author deadline (no submission) | 64 |

Each attempt above 1× is one program on one workload. Multiple failed cases can belong to a single zero load. A valid saved result after work exhaustion can still earn points.

### What if the judge supplied a fallback?

This extra check changes one rule after the fact. For an untimed case where the program ran out of work without a usable save, substitute the starter for that case. This gives it a case gain of 1×. Keep every other case unchanged. The calculation uses the recorded scores. Missed submissions, illegal moves and exceptions still count as failures. The official results use only plans that the program supplied.

| Set | Model | Task | Workload | Attempt | Cases replaced | Load with fallback | Official index | Index with fallbacks |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Primary | Sol | Railway Company | 800 turns | 2 | 1 | 12.108× | 3.047× | 3.174× |
| Primary | Sol | Railway Company | 800 turns | 3 | 1 | 15.144× | 3.047× | 3.174× |
| Repeat | Sol | Railway Company | 800 turns | 2 | 2 | 18.967× | 3.129× | 3.278× |
| Repeat | Sol | Railway Company | 800 turns | 3 | 2 | 26.634× | 3.129× | 3.278× |
| Repeat | Sol | Railway Company | early credit | 3 | 3 | 4.980× | 3.129× | 3.278× |

The load with fallback replaces a zero. The last column applies all such replacements together for that model and draw. Sol’s second and third Railway programs failed on the same primary case, the largest commuter list in the 800-turn workload. The second program kept its first practice draft. The third used a new final submission. All the practice tests for those attempts finished within the work limit. Neither program saved a plan.

We replayed all nine Sol budget failures with the same inputs, guest programs and work limit. The host counted calls to `workLeft()`. Every replay stopped at interrupt 4,097 with no saved plan and **zero calls**. Sol’s second Railway program has no budget check. The third checks only after it has searched for the first two stations and built the initial line. On a passing case the same counter saw 80 calls. For a new study, test a busy case early and save a legal plan before starting a large search.

### Which program did each author submit?

| Model | Kept first draft | Kept second draft | New final submission | No submission |
| --- | ---: | ---: | ---: | ---: |
| Astra 6.3 | 0 | 14 | 22 | 0 |
| Opus 5.6 | 8 | 15 | 13 | 0 |
| Opus 5.5 | 18 | 15 | 3 | 0 |
| Sol | 4 | 25 | 7 | 0 |
| Opus 4.8 | 16 | 17 | 2 | 1 |

## Control flow at similar scores

Only primary task scores within a factor of 1.05 qualify. Each cell shows first model / second model. The counts are medians over submitted programs. An absent program has no structure to measure. Decisions include loops, if statements, conditional expressions, catches and switch cases. Nesting sums the number of enclosing decisions at each decision. Maximum depth counts levels. These are [structural measurements](jscheck/structure.mjs). They carry no weight and cannot establish maintainability.

| Pair | Task | Ratio | Decisions | Nesting | Max depth |
| --- | --- | ---: | ---: | ---: | ---: |
| Astra 6.3 / Sol | Delivery routes | 1.042× | 171 / 82 | 234 / 267 | 6 / 8 |
| Astra 6.3 / Sol | Machine scheduling | 1.024× | 105 / 35 | 90 / 47 | 5 / 4 |
| Opus 5.5 / Opus 4.8 | Delivery routes | 1.037× | 63 / 107 | 67 / 202 | 5 / 8 |
| Astra 6.3 / Opus 5.6 | Network capacity | 0.995× | 15 / 9 | 19 / 8 | 4 / 3 |
| Astra 6.3 / Opus 5.6 | Delivery routes | 1.004× | 171 / 39 | 234 / 87 | 6 / 6 |
| Astra 6.3 / Opus 5.6 | Machine scheduling | 1.018× | 105 / 47 | 90 / 38 | 5 / 4 |
| Astra 6.3 / Opus 5.6 | Mesh layout | 1.048× | 90 / 43 | 97 / 34 | 5 / 3 |
| Astra 6.3 / Opus 5.6 | Resilient network | 1.006× | 142 / 68 | 188 / 81 | 6 / 5 |
| Astra 6.3 / Opus 5.6 | Workflow recovery | 1.029× | 115 / 56 | 149 / 69 | 5 / 5 |
| Astra 6.3 / Opus 5.6 | Durable pages | 1.006× | 103 / 63 | 112 / 90 | 5 / 5 |
| Astra 6.3 / Opus 5.6 | SameGame | 1.022× | 66 / 46 | 100 / 64 | 6 / 5 |
| Astra 6.3 / Opus 5.6 | Apple Incremental | 1.009× | 124 / 62 | 211 / 61 | 8 / 4 |
| Astra 6.3 / Opus 5.5 | Delivery routes | 1.012× | 171 / 63 | 234 / 67 | 6 / 5 |
| Astra 6.3 / Opus 5.5 | Machine scheduling | 1.012× | 105 / 55 | 90 / 59 | 5 / 4 |
| Astra 6.3 / Opus 5.5 | Workflow recovery | 1.026× | 115 / 60 | 149 / 66 | 5 / 5 |
| Astra 6.3 / Opus 4.8 | Delivery routes | 1.049× | 171 / 107 | 234 / 202 | 6 / 8 |
| Opus 5.6 / Opus 5.5 | Delivery routes | 1.008× | 39 / 63 | 87 / 67 | 6 / 5 |
| Opus 5.6 / Opus 5.5 | Machine scheduling | 0.994× | 47 / 55 | 38 / 59 | 4 / 4 |
| Opus 5.6 / Opus 5.5 | Workflow recovery | 0.997× | 56 / 60 | 69 / 66 | 5 / 5 |
| Opus 5.6 / Opus 4.8 | Delivery routes | 1.045× | 39 / 107 | 87 / 202 | 6 / 8 |
| Opus 5.6 / Sol | Delivery routes | 1.038× | 39 / 82 | 87 / 267 | 6 / 8 |
| Opus 5.6 / Sol | Machine scheduling | 1.006× | 47 / 35 | 38 / 47 | 4 / 4 |
| Opus 5.6 / Sol | Workflow recovery | 1.034× | 56 / 60 | 69 / 69 | 5 / 5 |
| Opus 5.5 / Sol | Reuse distance | 0.984× | 6 / 6 | 6 / 10 | 3 / 4 |
| Opus 5.5 / Sol | Delivery routes | 1.030× | 63 / 82 | 67 / 267 | 5 / 8 |
| Opus 5.5 / Sol | Machine scheduling | 1.012× | 55 / 35 | 59 / 47 | 4 / 4 |
| Opus 5.5 / Sol | Workflow recovery | 1.037× | 60 / 60 | 66 / 69 | 5 / 5 |
| Opus 5.5 / Sol | Apple Incremental | 1.023× | 82 / 23 | 103 / 49 | 6 / 5 |
| Opus 4.8 / Sol | Delivery routes | 0.993× | 107 / 82 | 202 / 267 | 8 / 8 |
| Opus 4.8 / Sol | Workflow recovery | 0.959× | 55 / 60 | 59 / 69 | 5 / 5 |

## How much room remains?

These extra checks never change the index. Each number is a multiple of the working starter. The model column uses the strongest model’s full task score. The single-program column picks one submission after seeing both workloads. The next column chooses the best valid result for each individual input across all submissions, the control and the starter. It shows what happened to be possible on these cases. A real submission must choose without that hindsight.

The last column shows an upper bound on the percentage a model could gain over the strongest current result on these inputs. A small bound can rule out large further gains. A large bound alone tells us little. Speed is machine-dependent, so the table only covers the nine untimed tasks. [Per-case limits](results/limits.json) and [derivations](field/limits.py) are separate from scoring.

### Primary

| Task | Best model | Single program | Best per case | Upper bound | At most left |
| --- | ---: | ---: | ---: | ---: | ---: |
| Delivery routes | 1.709× | 1.713× | 1.717× | 2.497× | 46.1% |
| Machine scheduling | 1.338× | 1.342× | 1.354× | 1.571× | 17.4% |
| Mesh layout | 7.635× | 7.920× | 7.979× | 24.278× | 218.0% |
| Resilient network | 1.698× | 1.705× | 1.707× | 2.761× | 62.5% |
| Workflow recovery | 1.209× | 1.242× | 1.246× | 1.494× | 23.5% |
| Durable pages | 4.695× | 4.721× | 4.735× | 5.364× | 14.2% |
| Railway Company | 25.474× | 25.573× | 27.908× | 178.099× | 599.1% |
| SameGame | 9.204× | 10.536× | 11.646× | 59.890× | 550.7% |
| Apple Incremental | 1.315× | 1.317× | 1.334× | 1.647× | 25.2% |

### Fresh cases

| Task | Best model | Single program | Best per case | Upper bound | At most left |
| --- | ---: | ---: | ---: | ---: | ---: |
| Delivery routes | 1.732× | 1.735× | 1.742× | 2.526× | 45.8% |
| Machine scheduling | 1.333× | 1.333× | 1.348× | 1.572× | 18.0% |
| Mesh layout | 7.725× | 7.985× | 8.063× | 24.232× | 213.7% |
| Resilient network | 1.713× | 1.719× | 1.723× | 2.848× | 66.2% |
| Workflow recovery | 1.210× | 1.242× | 1.245× | 1.481× | 22.4% |
| Durable pages | 4.721× | 4.748× | 4.765× | 5.396× | 14.3% |
| Railway Company | 37.485× | 37.672× | 41.197× | 229.766× | 513.0% |
| SameGame | 9.429× | 10.027× | 11.663× | 64.761× | 586.8% |
| Apple Incremental | 1.245× | 1.252× | 1.265× | 1.545× | 24.1% |

The bounds give each task an advantage. For example, the mesh can place each component's neighbors at their most favorable distances. The network can use all available cables for delay while paying only a lower bound on the cost needed for resilience. Apple gets free upgrades. Each relaxed bound must still cover every observed valid result.
