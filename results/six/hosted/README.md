# FieldBench 6 · Five hosted models at High

**Astra 6.3 ranked first on both draws after the pagination fix. Astra 6.3 and Sol completed every ledger case.** The original judge bypassed two public exports and put Opus 5.6 first. We [replayed pagination](#pagination-correction) for all 25 programs on the same cases. The corrected scores combine that replay with the six unchanged tasks. The original measurements remain available below.

| Model | Primary / 8 | Fresh cases / 8 | Complete ledger cases, primary | Complete ledger cases, fresh |
| --- | ---: | ---: | ---: | ---: |
| Astra 6.3 | 4.8549 | 4.8653 | 320/320 | 320/320 |
| Opus 5.6 | 4.7701 | 4.7740 | 316/320 | 313/320 |
| Opus 5.5 | 4.4410 | 4.4538 | 294/320 | 299/320 |
| Sol | 3.5052 | 3.5157 | 320/320 | 320/320 |
| Opus 4.8 | 2.7927 | 2.8049 | 306/320 | 315/320 |

## Where the points came from

Each cell gives the primary score followed by the fresh score. The maximum is 8. Every model submitted five programs per task.

| Task | Opus 5.6 | Astra 6.3 | Opus 5.5 | Sol | Opus 4.8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ledger | **3.772 / 3.737** | 3.529 / 3.525 | 3.198 / 3.265 | 2.207 / 2.210 | 2.135 / 2.174 |
| Instrument | 3.107 / 3.091 | **3.387 / 3.366** | 3.069 / 3.047 | 0.435 / 0.436 | 0.725 / 0.720 |
| Cache | 3.126 / 3.174 | **3.195 / 3.257** | 2.856 / 2.879 | 2.976 / 3.023 | 2.927 / 2.955 |
| Join | **6.847 / 6.881** | 6.816 / 6.856 | 6.374 / 6.399 | 5.190 / 5.238 | 3.728 / 3.770 |
| Pagination | 7.481 / 7.482 | **7.549 / 7.549** | 6.668 / 6.668 | 5.371 / 5.350 | 2.043 / 2.032 |
| Billing | **4.524 / 4.525** | 4.493 / 4.494 | 4.346 / 4.347 | 4.133 / 4.133 | 3.796 / 3.796 |
| History | 4.533 / 4.528 | **5.015 / 5.010** | 4.577 / 4.571 | 4.225 / 4.219 | 4.194 / 4.188 |

Astra led on history recovery, instrument learning, caching and pagination. Its largest advantage over Opus 5.6 was in recovering history after restarts. Opus 5.6 led on the ledger, joins and billing. The same models led each task on both draws.

Every billing case and history case passed. On joins, Opus 4.8 exceeded the execution budget in 33 cases across both draws. On the instrument task, Sol exceeded the budget in 31 cases. For instruments and caches, a valid response can still earn little credit if the predictions are poor or the cache saves little I/O.

## Ledger reliability

A complete case requires correct replies for every epoch and a successful final audit. Each model faced 160 familiar cases and 160 changed cases per draw. The score also rewards early replies and lower cost. An error loses the case. Skipping a regular reply can earn partial credit, though no case here ended with just that omission.

| Model | Familiar completed, primary / fresh | Changed completed, primary / fresh | Missed audits, primary / fresh | Wrong replies, primary / fresh |
| --- | ---: | ---: | ---: | ---: |
| Opus 5.6 | 156 / 157 | 160 / 156 | 4 / 6 | 0 / 1 |
| Astra 6.3 | 160 / 160 | 160 / 160 | 0 / 0 | 0 / 0 |
| Opus 5.5 | 149 / 148 | 145 / 151 | 11 / 9 | 15 / 12 |
| Sol | 160 / 160 | 160 / 160 | 0 / 0 | 0 / 0 |
| Opus 4.8 | 155 / 159 | 151 / 156 | 0 / 0 | 14 / 5 |

Opus 5.6 spent an average of 160 and 159 cost units per completed case on the two draws. Astra spent 243 and 244, and Sol spent 1,299 and 1,323. These averages cover different sets of completed cases. All ten missed Opus 5.6 audits came from one program. A different program returned the wrong answer. All models' ledger failures occurred in the two families with restarts. Some authors reported using short fingerprints for payment records. The measurements do not establish the cause of individual failures.

## Pagination correction

The [original brief](https://github.com/acorn1010/fieldbench/blob/11331c9d6daab51eb925bf9ac4221f9fe7c7a4e4/engineering/briefs/ladder/pages.md) required both `Query` and `Aggregator`. The [rules](../../../engineering/six/rules.md) named `index.js` as the entry point. The [original judge](https://github.com/acorn1010/fieldbench/blob/11331c9d6daab51eb925bf9ac4221f9fe7c7a4e4/engineering/judge.mjs#L129-L151) loaded the classes directly from the `query` and `aggregator` modules for two calls. That bypassed implementations attached only to the public exports. The [current brief](../../../engineering/briefs/ladder/pages.md) and [judge](../../../engineering/judge.mjs#L129-L151) use the public exports for all four clients.

In a diagnostic on a public practice case, several drafts failed with an unregistered `$page` operator when the judge imported the classes directly. They passed that case through the public exports. After 50 submissions and before any hidden grading, we recorded a separate check for all 25 pagination programs. In a copy of the judge we changed only `load("aggregator").Aggregator` to `api.Aggregator` and `load("query").Query` to `api.Query` in the pagination task. The resulting judge matches the current judge byte for byte. The original plan commitment and seal still refer to the original study.

**Astra moves to first on both draws.** Using the public exports removed all 512 exceptions across both draws. One Astra program and three Opus 5.5 programs went from zero to 64 complete cases each per draw. Opus 4.8 still ran out of budget in 46 cases per draw. The other three places in the ranking stayed the same.

| Model | Pages completed per draw, original → corrected | Original overall, primary / fresh | Corrected overall, primary / fresh | Without pages, primary / fresh |
| --- | ---: | ---: | ---: | ---: |
| Astra 6.3 | 256 → 320 | 4.5871 / 4.5976 | 4.8549 / 4.8653 | 4.4058 / 4.4179 |
| Opus 5.6 | 320 → 320 | 4.7700 / 4.7739 | 4.7701 / 4.7740 | 4.3183 / 4.3226 |
| Opus 5.5 | 128 → 320 | 3.8685 / 3.8815 | 4.4410 / 4.4538 | 4.0699 / 4.0848 |
| Sol | 320 → 320 | 3.5052 / 3.5156 | 3.5052 / 3.5157 | 3.1943 / 3.2099 |
| Opus 4.8 | 274 → 274 | 2.7927 / 2.8050 | 2.7927 / 2.8049 | 2.9175 / 2.9338 |

The replay measures what changes when the judge uses the public entry point for those calls. It cannot give authors back the practice checks they used to investigate exceptions. One Opus 4.8 author replaced an implementation after such a failure. Omitting pagination is a separate, exploratory check.

## How much could the lead vary?

| Comparison | Primary gap | Primary range | Fresh gap | Fresh range |
| --- | ---: | ---: | ---: | ---: |
| Original judge | +0.183 | −0.102 to +0.606 | +0.176 | −0.108 to +0.598 |
| Corrected judge | −0.085 | −0.144 to −0.025 | −0.091 | −0.150 to −0.032 |
| Without pagination | −0.088 | −0.153 to −0.023 | −0.095 | −0.160 to −0.032 |

These are descriptive 95% percentile ranges for **Opus 5.6 minus Astra**, in points. For each comparison we resampled five programs with replacement within each model and task, independently across those groups, 20,000 times with seed `20261223`. We kept all cases for a program together and used the same resampling sequence for both draws. Only five programs per group inform these ranges. They hold the task list and inputs fixed and do not account for other tasks, harnesses or judge designs.

## How the comparison worked

Each model wrote five programs for each of seven tasks. Each session started with a new workspace, the same prompt apart from its path, local testing, up to two public practice checks and one submission. The sessions had no writing deadline. The controller verified the executed model, effort setting and submission receipt for all 175 sessions. There were 344 practice reports. No entry was excluded or replaced. Practice scores do not count.

| Name | Model | Harness | Setting |
| --- | --- | --- | --- |
| Astra 6.3 | `gpt-6.3-astra` | Codex | High |
| Sol | `gpt-6-sol` | Codex | High |
| Opus 5.6 | `claude-opus-5-6` | Claude Agent | High |
| Opus 5.5 | `claude-opus-5-5` | Claude Agent | High |
| Opus 4.8 | `claude-opus-4-8` | Claude Agent | High |

High is a provider setting. The models had different harnesses and no common token budget. The results describe these setups on these tasks.

We locked the plan before authoring and sealed every program before hidden grading. Each draw gave each program 64 cases, two per family across four families and eight levels. One case per family and level changes the rules or inputs beyond practice in the ledger, instrument and cache tasks. The second draw uses the same programs with fresh cases. It tests how sensitive the scores are to inputs. It supplies no new author attempts.

A case earns `quality / (1 + cost / allowance)`. The judge counts instructions, memory, stored bytes, network traffic and experiments as applicable. Wall time earns no points. Errors earn zero for that case. We added the eight level means for each program, averaged all five attempts per task, then weighted the seven tasks equally. See the [rules](../../../engineering/six/rules.md) and [task descriptions](../../../engineering/six/README.md).

### Session notes

- The workspaces had random names on a shared host. Instructions prohibited outside access, network use and judge inspection. The host did not enforce the [recommended machine separation](../../../engineering/six/README.md#compare-agents). The receipt audit cannot prove isolation.
- In the first Opus 5.6 join session, the author reported printing the two-line practice wrapper while listing files. It reported no inspection of the underlying program. A crash guard blocked its second check before grading. The author submitted that draft without a retry. Four instrument sessions paused and resumed in place with their original practice counts after the operator cleared the stop.
- An Opus 5.5 billing author reported briefly saving its own draft outside the workspace and creating an empty folder there. It reported no outside inputs.
- Several instrument authors used practice to test assumptions or estimate costs. Two Opus 5.6 authors deliberately threw errors containing readings. Practice returned generic error labels and scores, without the readings. They also used success or failure to test hypotheses. These checks counted toward the same two-check limit. Authors had no hidden feedback.

## Check the results

The [original judge](https://github.com/acorn1010/fieldbench/tree/11331c9d6daab51eb925bf9ac4221f9fe7c7a4e4/engineering/six) ran with Node 24.22.2. Six workers ran independent program grids with the pinned launcher path and the original `runGrid` function. A second pass reversed the order within each task. Both original reports matched byte for byte across all 22,400 cases. A Python checker independently rebuilt the scores from the measurements. The separate pagination check adds 3,200 cases.

From the repository root, run these commands with Python 3.12. The first checks the original study. The second reports both versions.

```sh
python3 engineering/six/report.py results/six/hosted/measurements.json
python3 results/six/hosted/compare.py
```

[Measurements](measurements.json) include the source digests and case counters. [Pagination](pagination.json) contains only the corrected pagination runs. The [comparison script](compare.py) checks the source digests and case coordinates before substituting those rows. [Session records](sessions.json) list the model, round, task, effort, practice count and receipt. Receipts are short hashes of file paths and contents. The judge hashes the source tree as JSON, so its digests differ. The programs and seed stay private. These files let readers check the arithmetic and coverage. They cannot independently reproduce the private inputs or confirm how each program was written.

| Record | SHA-256 |
| --- | --- |
| Plan commitment | `58a44cde965ca20ec97a566beb37eebb84c90c44e555deb93ec0634446e04c33` |
| Archive seal | `0c2db814401f856be4950680463e2de0ce27f21ff5417c8fbe11d9d33992406b` |
| Original measurements | `2bde021ebf8c62fd875377b6f088f40f2c26f8c62abd0c975d30b44cc132e594` |
| Corrected pagination | `6c6c9faf70dec75cb66b8e43e064a902a85962ff95cc76e15bb2812294364e13` |
