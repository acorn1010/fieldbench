# FieldBench 6 calibration

The [judge](../../engineering/six/README.md) now gives the hardest cases a larger role. With the same programs on the same cases, the last four levels supplied 30.5% of ledger points and 38.2% of lab points. Under the previous formula, both shares were below 3%.

This page separates three questions. Do difficult cases affect points? Can different implementations earn more? Do the results hold on new workloads? See also the [blind methods review](comparison.md).

## Scoring changes

We compared three rules on the same 2,560 [measurements](measurements.json) from 20 previously sealed programs. Each estimate divides total points earned at levels 4 through 7 by total points at all eight levels. Each program ran on both draws. The first rule multiplies credit across levels and stops below 0.001. The second gives each level independent credit but still halves the cost allowance each time. The third keeps the allowance steady for eight levels, then increases pressure gradually.

| Share of points from levels 4 through 7 | Ledger | Lab |
| --- | ---: | ---: |
| Cumulative credit and halving | 2.23% | 2.58% |
| Independent credit and halving | 14.26% | 15.93% |
| Independent credit and steady initial allowance | 30.50% | 38.18% |

We kept the third rule. The first two rules put most of the score on easier cases. This calculation applies all three formulas to the new grid, including the changed cases. It does not reproduce the previous leaderboard. The archived programs informed the design. This comparison alone cannot validate a ranking.

## Stress replay

Each entry below uses five programs. SD is the sample standard deviation across those programs in the primary draw. The last two columns count completed cases across both draws, 320 per column. Completion for the lab requires valid submissions for both phases. Predictions can still be wrong.

| Archived programs | Task | Primary | SD | Repeat | Familiar | Changed |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Astra 6.3 High | Ledger | 3.451 | 0.176 | 3.457 | 320 | 296 |
| Opus 5.6 High | Ledger | 2.625 | 1.194 | 2.617 | 279 | 123 |
| Astra 6.3 High | Lab | 2.683 | 0.501 | 2.679 | 320 | 256 |
| Opus 5.6 High | Lab | 2.065 | 0.658 | 2.065 | 318 | 192 |

The authors saw the [earlier rules](../frontier-2/README.md) only. The new cases change payment keys, bursts of lost packets, workload sizes and instrument laws. The lab can withhold the family name. A failure to handle a new contract tells us little about how the same model would do with the new brief. Use these as stress tests only.

Two executions of the new replay matched byte for byte. We matched all program digests and 1,156 overlapping familiar outcomes against the older report. Resource measurements differed between editions by up to 0.222% in total request cost. In a separate check, changing only the launch path changed the instruction counts. The public launcher now fixes the program name that Emscripten uses. We did not isolate every difference between the older runs. The scoring comparison uses only the new measurements.

## Public reference programs

The [reference study](controls.json) used one program per assignment and 64 cases per draw. Both executions matched exactly. Completion counts combine both draws. The last column shows the primary share of points from levels 4 through 7.

| Assignment | Primary | Repeat | Complete / 128 | Late share |
| --- | ---: | ---: | ---: | ---: |
| Joins | 2.759 | 2.763 | 119 | 44.7% |
| Pages | 2.472 | 2.465 | 128 | 36.6% |
| Billing | 4.111 | 4.114 | 128 | 49.8% |
| Journal | 3.827 | 3.837 | 128 | 49.5% |
| Ledger | 1.538 | 1.529 | 113 | 5.2% |
| Lab | 0.525 | 0.524 | 128 | 26.8% |
| Cache | 3.035 | 3.042 | 128 | 47.7% |

Nine joins exceeded the work limit. The ledger broadcast program exceeded the storage limit nine times and the network limit six times. It missed the target of 25% of credit coming from the last four levels.

## Can a better design recover the difficult ledger cases?

We compared the reference with two alternatives on a [public development set](ledgers.json), then checked all three on [fresh cases](confirmation.json). Every design ran on the same 128 cases per set. We kept every failure and used the same scoring rules.

| Design | Development points, two draws | Confirmation points, two draws | Complete on confirmation | Late share on confirmation |
| --- | --- | --- | ---: | --- |
| Broadcast | 1.516, 1.525 | 1.525, 1.520 | 112/128 | 5.2%, 4.8% |
| Leader handoff | 2.825, 2.830 | 2.832, 2.825 | 128/128 | 25.0%, 24.7% |
| Compact handoff | 2.907, 2.911 | 2.914, 2.907 | 128/128 | 26.3%, 26.0% |

The [handoff program](../../engineering/six/handoff.js) sends an exact snapshot at the last reliable tick. At least one member of the previous active majority must also be active in the next epoch. This lets the new leader recover every receipt. The compact variant combines two receipt fields and checks only accounts that could have gone negative. It clears the 25% target on both draws. This shows that a better algorithm can earn late credit. It does not establish that the task has unlimited room for improvement.

## Does the cache task transfer?

Six fixed policies ran on 128 generated cases and four slices of [observed demand](../../engineering/six/trace.md). The last two columns give mean credit per case after charging for resources. Both panels use the same guest and I/O cost rules. We froze the policies before comparing their rankings.

| Policy | Generated savings | Trace savings | Generated credit | Trace credit |
| --- | ---: | ---: | ---: | ---: |
| Recency | 31.09% | 31.69% | 0.2984 | 0.3000 |
| Savings per block | 39.97% | 35.00% | 0.3706 | 0.3049 |
| Decaying frequency | 32.68% | 32.92% | 0.3138 | 0.3092 |
| CLOCK | 24.76% | 29.77% | 0.2387 | 0.2850 |
| GreedyDual-Size | 33.42% | 33.17% | 0.3186 | 0.3097 |
| Segmented FIFO | 30.39% | 31.39% | 0.2932 | 0.3002 |

The [policy rankings](cache.json) agreed exactly on raw savings. Spearman rank correlation fell to 0.77 with resource charges. Savings per block ranked first on generated cases and third on observed demand after costs. The 2,048 requests span four windows from the first 26 seconds of one sampled cluster. They use simulated costs and treat all requests as reads. They cannot validate production write behavior, latency or general model ability.

## Fresh sessions

Three independent Astra 6.3 High sessions each attempted all seven tasks without execution, practice feedback or a deadline. All 1,008 results across both three-level draws had valid outputs. The two draws agreed on the order of 20 of 21 within-task pairs. Two very close join implementations traded places. This measures sensitivity to inputs for fixed programs. The comparisons share sessions and workloads. They are not independent observations.

| Task | Primary A, B, C | Repeat A, B, C | Mean primary / repeat | Largest absolute change |
| --- | --- | --- | --- | ---: |
| Billing | 1.6185, 1.6035, 1.6087 | 1.6196, 1.6053, 1.6105 | 1.6102 / 1.6118 | 0.0018 |
| Cache | 1.2156, 1.2289, 1.1830 | 1.2054, 1.2192, 1.1818 | 1.2092 / 1.2021 | 0.0102 |
| Ledger | 1.7376, 1.7775, 1.8721 | 1.7540, 1.7808, 1.8371 | 1.7957 / 1.7906 | 0.0349 |
| Journal | 1.7889, 1.7634, 1.7298 | 1.7915, 1.7661, 1.7320 | 1.7607 / 1.7632 | 0.0027 |
| Lab | 1.1645, 1.3560, 1.0970 | 1.1749, 1.2913, 1.0586 | 1.2058 / 1.1750 | 0.0647 |
| Joins | 2.4689, 2.4676, 2.3636 | 2.4163, 2.4252, 2.3206 | 2.4334 / 2.3874 | 0.0525 |
| Pages | 2.6740, 2.5898, 2.4485 | 2.6722, 2.5821, 2.4353 | 2.5708 / 2.5632 | 0.0132 |

A, B and C denote amber, blue and coral in the [measurements](sessions.json). Each session completed 24 cases per task per draw. See the [plan and limitations](calibration.md).

## Eight-level sensitivity check

We reran all 21 frozen programs with a new seed and five additional levels. The archive built from the public files reproduced the [extended measurements](extended.json) exactly. All 2,688 outputs were valid. Credit still varied because the judge measures quality and cost.

| Task | Mean primary | Mean repeat | Largest change for one program |
| --- | ---: | ---: | ---: |
| Billing | 4.2594 | 4.2562 | 0.0036 |
| Cache | 3.1377 | 2.9738 | 0.1752 |
| Ledger | 2.9940 | 3.0035 | 0.0179 |
| Journal | 4.7657 | 4.7645 | 0.0015 |
| Lab | 2.6135 | 2.5932 | 0.0265 |
| Joins | 6.2467 | 6.2538 | 0.0074 |
| Pages | 6.9146 | 6.9312 | 0.0338 |

All 21 within-task pairs kept their order across the two extended draws. Blue led the three-level study and amber led the eight-level study. Both seed and depth changed. The best page program reached 7.42 of eight possible points, so check that task for saturation in future studies. The cache showed the largest sensitivity to inputs. Keep both draws and preselect the depth.

## Reproduce the checks

From the repository root, after installing the [pinned dependencies](../../engineering/six/README.md), run the following commands.

```sh
python3 results/six/analyze.py
python3 results/six/review.py
python3 engineering/six/report.py results/six/controls.json
python3 engineering/six/report.py results/six/sessions.json
python3 engineering/six/report.py results/six/extended.json
node engineering/six/pinned.mjs validate | cmp - results/six/cache.json
node engineering/six/pinned.mjs compare-ledgers | cmp - results/six/ledgers.json
node engineering/six/pinned.mjs compare-ledgers --confirm | cmp - results/six/confirmation.json
out=$(mktemp -d)
node engineering/six/replicate.mjs > "$out/calibration.json"
node engineering/six/pinned.mjs cli grade "$out/calibration.json" "$out/short.json"
cmp "$out/short.json" results/six/sessions.json
node engineering/six/replicate.mjs extended > "$out/full.json"
node engineering/six/pinned.mjs cli grade "$out/full.json" "$out/long.json"
cmp "$out/long.json" results/six/extended.json
```

To reproduce the eight-level public study, use Node 24.22.2 and the published [control plan](control-plan.json). This seed belongs only to the controls. Never use it for model evaluation.

```sh
out=$(mktemp -d)
node engineering/six/controls.mjs "$out/entries"
node engineering/six/pinned.mjs cli seal results/six/control-plan.json "$out/entries" "$out/archive.json"
node engineering/six/pinned.mjs cli grade "$out/archive.json" "$out/report.json"
cmp "$out/report.json" results/six/controls.json
```

The [archive replay](../../engineering/six/replay.mjs) needs the sealed pilot archive. The earlier program sources and seeds remain private. Only the new calibration uses the [retired session inputs and changed files](calibration.json). Unchanged files come from the pinned starter. The Mingo code in that file uses the [MIT license](MINGO-LICENSE).
