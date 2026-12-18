# FieldBench 2 | Study plan

This study compares how well four coding systems improve working programs. It uses no customer data or live services. We measure speed, plan cost, service resilience and game scores. The four systems get equal weight and the same instructions. All run at High.

| Label | Provider model ID | Entries |
| --- | --- | ---: |
| Sol | `gpt-6-sol` | 36 new |
| Astra 6.3 | `gpt-6.3-astra` | 30 carried forward and 6 new |
| Opus 4.8 | `claude-opus-4-8` | 36 new |
| Opus 5.5 | `claude-opus-5-5` | 30 carried forward and 6 new |

The primary questions are whether Astra improves on Sol and whether Opus 5.5 improves on Opus 4.8. Treat both as two-sided comparisons. Report simultaneous screening intervals using a 97.5% interval for each pair (Bonferroni for two comparisons at 95% family coverage). This is a bootstrap approximation for these tasks. The other four pairs, area scores and sensitivity analyses are descriptive. Report ordinary 95% intervals for context.

## What changed

Edition 1 had little room left on conflict packing and replica placement. Replace only those two tasks, with mesh layout and resilient network design. Keep all three submissions per returning model on every unchanged task, including any failures. Check their hashes against the earlier record. Give new authors the identical task text, starter code, practice inputs and development limit. Never train, grade or select candidates using another model's answer. Reuse does introduce a collection-date difference. Timing and reference measurements are all new and interleaved. Do not compare absolute index values across editions.

| Area | Three programs | Native measure |
| --- | --- | --- |
| Speed | Reuse distance, network capacity, spatial reports | Thread cycles for exact answers |
| Planning | Delivery routes, machine scheduling, mesh layout | Travel and fleet cost, completion time, congestion cost |
| Services | Resilient network, workflow recovery, durable pages | Link price and outage delay, restart time, write cost |
| Games | Railway Company, SameGame, Apple Incremental | Cash, points, production score and raw apples |

Each program handles two loads. Each load has 12 new hidden cases for the first three areas and 32 for games. One build covers 408 cases. Draw two separate sets before collecting submissions. The first is primary. Replay the same programs in reverse order with reversed timing order on the second. Never choose the better set or treat the replay as another independent build. Each task has four practice inputs and four calibration inputs, separate from grading. Check for repeated inputs across sets. Only externally generated instances are eligible. The [generator](field/data.py) sets sizes, uses random seeds, adapts output formats and samples parameters. It never reads submissions. Private snapshots are authoritative because some generators have internal randomness.

## Entry and stop rule

Lock the public instructions, measurement code, inputs, references, control choices, models and order before any new session. For each model, run three independent sessions per task. Randomize task order in each build. Interleave authors within tasks. Do not stop early, replace weak attempts or select the best of three. Only the contestant sessions write submissions. The coordinator chose the tasks and rules and uses the Astra family. That can affect this comparison. No language model assigns points.

A fresh coding session gets 20 minutes starting with its first brief, up to two practice tests on the same four cases and one final program. Practice returns work use, score, errors and timing where applicable. Keep the final submission even when a draft did better. If the deadline passes without a final submission, take the last practice draft, or zero if there was no draft. Interruptions caused by a provider or the judge count as missing data. Recover the same program and retry its measurement after restoring the setup. Report any missing entries and do not declare a complete comparison without them. Record actual model, setting, receipt and any extra tool use separately. Provider tools, token budgets and time spent can differ.

Authors may use only the assigned commands. They get no hidden results, answers, other solutions, network or repository access as part of the challenge. These are cooperation rules for the authoring session. A shell with access to the host does not enforce them. For untrusted authors, run a separate host and restrict access to a broker serving just one ticket.

## Measurement

- Run each answer as strict ES2020 in a fresh QuickJS WebAssembly guest. Limit memory to 48 MiB and stack to 1 MiB. No clock, random source, imports or host I/O. Limit code to 65,536 UTF-8 bytes and output to 262,144 characters. The guest receives one input and no expected output. The host checks the returned plan.
- Allow 4,096 engine interrupts per case. This limits computation, with different cost per operation. The nine untimed tasks allow up to eight saves. Only work exhaustion uses the last save. Games can submit a legal prefix. Other tasks require a complete answer. A wrong result, exception, illegal output or exhaustion without a valid save earns zero on that entire workload for that build. Report failed cases and stops as well. A host watchdog stops measurement for investigation.
- For speed, pin the Windows Node measurement thread to processor 2. Verify once, warm up both programs, then measure seven complete paired passes, alternating which goes first across cases and rounds. Use three pairs for practice. Count input decoding, initialization, solving and encoding. Exclude guest creation and compilation. Validate every answer. Use the median ratio of total starter cycles to candidate cycles across the seven pairs. Keep local smoke timings separate.
- For every untimed test run the program twice in fresh guests. Require identical plans, work, scores and exit states. Check every accepted output using a second implementation. Check the timer with the starter against itself. Include a tuned control per task, selected from the starter and two preset variants by the geometric mean of the two practice gains. Prefer the earliest choice in a tie. Use the same choice on both loads and both draws.

## Score and interpretation

For a cost, divide starter cost by candidate cost. For a reward, divide candidate reward by starter reward. Add one to both sides for SameGame and Apple to handle zeros. Apple uses rounded logarithmic points. Also report raw harvests. For untimed tasks take the geometric mean of case gains within a workload. Average the three builds arithmetically per workload, including zeros. Take the geometric mean of the six workloads in each area, then of the four areas. Each area contributes one quarter. All three attempts failing a workload give an overall zero. Publish the breakdown even then. The starter scores 1×. The index has no fixed top score. Individual tasks still have limits.

For a pair, divide the two overall indices. Resample whole tasks within each area and independently resample three builds per model in each selected task. Keep both loads together. Use 20,000 draws and seed 20261218. Include a draw with two zero indices at both extremes when estimating limits. A meaningful lead needs the entire screening interval above 1.05 or below 1/1.05. A practical tie needs the whole interval inside that range. Otherwise report uncertainty. These choices describe observed variation among three builds and three tasks per area. They cannot bound bias from the choice of tasks or provider differences.

Report the effect of omitting one build, task or area, how the shared ten tasks compare, and how often the second draw changes task rankings. Count decisions and their nesting separately on tasks where the two means are within a factor of 1.05. Do not reward shorter names, omitted comments or code golf. These counts are clues about simplicity, not a maintenance test. A separate test on real software is needed before using the index to predict broader performance.
