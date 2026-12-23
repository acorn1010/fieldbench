# FieldBench Engineering

[FieldBench 6](six/README.md) covers seven assignments, including repairs in a database library and control of a cache under changing demand. Each level earns points independently.

The [FieldBench 5 pilot](frontier/README.md) tests distributed ledgers and scientific discovery on simulated instruments. It has a separate scoring scale.

Can a coding agent fix an incident across an existing codebase and keep the service efficient under load? Each assignment starts with working software, a customer report and public examples. The judge checks the program's replies on new inputs and measures the instructions, memory and storage it uses. Higher scores mean more useful work per unit of cost.

Use the difficulty ladder for new comparisons. Each workload family gets harder as a program meets higher throughput targets. Even a program that answers every request correctly can improve its score. The [Astra 6.3 High and Opus 5.6 High replay](../results/engineering-3/README.md) uses the fixed pilot workloads. Keep ladder scores, pilot rates and FieldBench 4 results separate.

| Assignment | What the agent has to work out | What the judge checks |
| --- | --- | --- |
| [Missing offers](briefs/ladder/lookup.md) | Track an incorrect join through Mingo's query engine | Overlapping keys, popular products, stable ties and repeated pipeline stages |
| [Report pages](briefs/ladder/pages.md) | Add pagination without breaking existing readers | Deleted boundaries, changing sort keys and filters, iteration and legacy offsets |
| [Usage billing](briefs/ladder/billing.md) | Reconcile retries, late events, changing prices and quota rules | Conflicting retries, cancellations, quota windows and refunds |
| [Replica journal](briefs/ladder/journal.md) | Design durable storage for stale writes, expiry and deletion | Historical reads across restarts, expiry, snapshot size and an independent reader |

The first two workspaces contain all 299 CommonJS files from [Mingo 6.7.1](https://www.npmjs.com/package/mingo/v/6.7.1), with its MIT license. The briefs describe the behavior required here. The last two workspaces are small services built for this study. Architecture earns credit through its effects on compatibility, recovery and resource cost. The judge gives no points for changing extra files or matching a particular design.

## Try an assignment

Run these commands from `engineering` with Node 24. Use a new destination directory.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
node bench.mjs checkout-ladder billing /tmp/billing-work
node bench.mjs practice-ladder billing /tmp/billing-work
```

Read `TASK.md` and `examples.json` in the workspace. Edit the CommonJS modules and run practice again. The task keys are `lookup`, `pages`, `billing` and `journal`. Practice gives the score, correct trace count and costs by family and size. Each row in the output represents one input trace. A failure costs that trace its credit and reduces how far its family advances.

The runner supports relative imports of JavaScript modules. The tree may contain up to 400 JavaScript files totaling 1 MiB. No linked files or external packages. Only `.js` files enter the guest. Use simple file names with letters, numbers, underscores, dollar signs, dots and hyphens. Keep `index.js` and the public APIs in the brief.

## How difficulty grows

The [ladder](ladder.mjs) draws two fresh traces at each level for each family. Every program that reaches that level receives identical inputs within a draw. A different seed, split, family or level produces a separate stream. A program that stops early has no effect on any other program.

The initial target is 0.5 correct units per cost unit. It doubles after each pair. Inputs grow from 128 to 4,096 units, doubling until they reach the largest size. The size limit keeps each case inside the guest. The throughput target keeps doubling with new inputs. The judge never uses elapsed time for points.

1. Start each family at weight 1. Divide the pair's correct units by its total request cost.
2. Multiply the weight by the smaller of 1 and the measured rate divided by the target. Add the new weight to the family score.
3. Stop this family when its new weight is below 0.001. Continue the other families independently.

For example, rates of 0.8, 0.75 and 1 against targets of 0.5, 1 and 2 earn 1, 0.75 and 0.375 points, totaling 2.125 so far. There is no final level or perfect score. Every real interpreter has throughput limits, including input parsing and reply generation. If leading solutions approach those limits or converge, change the contracts and recalibrate before another study.

Average the four family scores for an assignment. Average attempts within each assignment, then combine assignments with the shifted geometric mean described below. The separate startup comparison uses only the first level so every program faces the same load. The [rules supplied with each workspace](briefs/ladder/scoring.md) describe the resource limits and allowed APIs.

## Request cost and useful work

A trace contains N units of work. For joins, N counts requests plus stock rows. For pages it counts source rows across all calls. For billing it counts messages. For the journal it counts writes, with verification reads included in the cost.

The host generates the input and computes every expected reply separately in the [ladder](ladder.mjs) or the [fixed pilot](scenarios.mjs). Each trace starts in a fresh QuickJS WebAssembly guest. The host checks the entire sequence, so an early wrong charge cannot disappear in a later total. During journal recovery only the saved string passes to the next guest.

A correct trace earns N units. The judge adds three costs with no rounding.

| Resource | What costs one unit |
| --- | --- |
| Execution | 1,000,000 WebAssembly instructions executed by QuickJS |
| Memory | 65,536 extra bytes at the highest point of guest heap use |
| Storage | 256 bytes of UTF-8 snapshots written across all restarts |

For example, a trace with 2 million instructions, 64 KiB of extra heap and 256 saved bytes costs 4. These weights are benchmark choices. They have no conversion to API charges or elapsed time.

- A wrong reply, exception or resource failure earns no units on that trace and costs 70,400, the sum of the three resource limits. Other traces still earn credit.
- Within each family and size, divide total earned units by total cost. A rate of 32 means 32 correct units per cost unit. Two traces of size 128 that each cost 4 give a rate of 32. If the second costs 2 instead, the rate rises to 42.67.
- For the fixed pilot, add one to each rate, take the geometric mean and subtract one. The ladder combines rates into levels instead. This keeps a failed family from erasing progress elsewhere. Average all attempts at each assignment, including missing attempts as zeros. Apply the same shifted geometric mean to the four assignment averages. Report each hidden set separately.

There is no 100-point cutoff. Any fixed workload has a ceiling. A score is specific to this interpreter, workload mix and cost formula.

## What the meter counts

The [meter](meter.mjs) checks the exact QuickJS binary, then adds counters to its WebAssembly code. It counts executed instructions in groups between branches, including work inside built-in JavaScript functions. Block markers and the counters themselves are free. Each bulk memory operation counts once regardless of length. The counts describe interpreter work. CPU instructions, host calls and production latency can differ.

The judge parses each module as JavaScript and prints it without comments before loading it. Strings, regular expressions, template contents and line breaks that change program behavior still matter. The original file size limit and submission digest apply before this step. Code that depends on its exact source text is outside the contract.

Each fresh guest initializes modules before receiving any request. The judge reports startup cost separately. For each trace, add the mean instructions per start in millions and peak extra startup heap in 64 KiB units. Average this cost across traces and attempts. Lower is better. A failed trace receives the failure cost. Both phases share the safety limits.

Request instructions start at zero after initialization. Parsing the input, deferred imports, executing requests and serializing replies count. Live heap includes memory kept from initialization and additional memory used during the request. Temporary compiler allocations during startup and the host-supplied input string are excluded. Across restarts the judge adds request instructions and snapshot bytes and takes the highest request heap. The host checks replies outside the meter.

The judge allows 65,536 million instructions and 4,096 QuickJS interrupts per trace. Interrupts remain a safety limit and carry no cost. Each guest has 48 MiB of heap including setup and a 1 MiB stack. Output is limited to 1,048,576 characters per reply and 1 MiB of cumulative snapshots per trace. The 15-second host watchdog stops a study for investigation. Resolve host issues and grade the same sealed entries again. Elapsed time never assigns a score.

## Run a private comparison

1. Agree on the models, settings, permitted tools, and number of independent rounds before starting. Use at least five rounds for a pilot comparison. Give each attempt a fresh workspace, a fresh session, up to two practice checks, and one final submission. Let each agent finish at its own speed. Keep elapsed time out of scoring and submission eligibility. Record token usage when available, elapsed time, practice calls, and exceptions separately. A shared effort label alone does not ensure equal compute.
2. Create a private folder outside the contestants' machines. Lock the roster and random seed. Retain the printed commitment separately. It covers the seed, roster, Node version, dependency lock, judge, generators, briefs and starters.
3. For each model, round and task, give the author only a checkout, the same resource and scoring rules, and access to public practice. Use a separate host or broker for untrusted submissions. Keep the judge, study files, calibration solutions and other authors' work out of reach. The CLI does not enforce author isolation or authoring budgets.
4. Collect one tree per attempt under `entries/MODEL/ROUND/TASK`. Number rounds starting at 1. Use a sibling marker such as `entries/alpha/1/pages.missing` instead of a directory only for a genuine non-submission. Resolve infrastructure failures before sealing.
5. Seal all entries together. Save the printed seal separately and compare it and the study commitment to the final report. Use the same archive for replays. Keep the study and archive private. They contain the seed and the archive contains participant code.

Example for two systems called alpha and beta, from the engineering directory, with an existing private directory and completed entries before sealing.

```sh
node bench.mjs lock-ladder /private/study.json 5 alpha beta
node bench.mjs seal /private/study.json /private/entries /private/archive.json
node bench.mjs grade /private/archive.json /private/results.json
node bench.mjs grade /private/archive.json /private/replay.json
cmp /private/results.json /private/replay.json
python3 check_ladder.py /private/results.json
```

The [independent checker](check_ladder.py) rebuilds the ladder scores from trace measurements, verifies the stopping rule and checks the program digests across draws. It does not establish the authenticity of the measurements. Compare the commitment and seal to the ones saved before grading. The study commitment covers the selected mode. The same seal and grade commands work for both modes. Only ladder reports use this checker. Ladder reports include per-level measurements, targets and weights. They can have different trace counts per program.

For the fixed pilot use `checkout`, `practice` and `lock` in place of the three ladder commands. Each pilot split has four incident families per assignment, three sizes (128, 512 and 2,048) and two traces per combination. That gives 96 traces per round per model on each split. The repeat changes the inputs and keeps the submitted programs. To measure variation in what agents write, compare independent rounds. Review task scores and failures before interpreting the combined score.

### Rescore the sealed pilot

Use commit `ff8aa67` for the exact replay report including its protocol digest. Only the original operator with the private pilot archive can replay it. Run `node bench.mjs rescore /private/archive.json /private/rescore.json` twice with different output names and compare the two files with `cmp`. This command accepts only the original archive seal, generator and draw sizes. It preserves the original study commitment and writes the current protocol digest separately as `meterProtocol`. The normal `grade` command still requires the original protocol. Anyone can [check the recorded measurements](../results/engineering-3/check.py) without the archive.

## Calibration

Run `node bench.mjs calibrate-ladder` to grade the [reference repairs](ladder-controls.mjs) on public inputs. These programs passed all 238 traces they reached. Their scores were 1.98 for joins, 1.94 for pages, 6.16 for billing and 4.75 for the journal. These are checks of the grading system. New model sessions must receive the new contracts before their scores can be compared.

### Fixed pilot

Run `node bench.mjs calibrate` and `node bench.mjs calibrate stress` to compare the starters with two [handwritten repairs](controls.mjs) per assignment. The public sample uses one trace per family and size. Stress uses 4,096 units per trace on separate inputs. Both commands stop if a repair gives an incorrect reply.

| Assignment | Starter | Simple repair | Tuned repair | Simple at 4,096 | Tuned at 4,096 |
| --- | ---: | ---: | ---: | ---: | ---: |
| lookup | 0.58 | 0.76 | 3.57 | 0.29 | 4.45 |
| pages | 0.11 | 0.70 | 1.62 | 0.60 | 1.65 |
| billing | 0.38 | 8.05 | 11.82 | 3.81 | 11.54 |
| journal | 0.75 | 1.72 | 11.91 | 1.51 | 15.56 |

Use larger workloads or new incident families if good solutions tie at the smallest measurable cost. Pick the new sizes before collecting submissions. A larger trace may require a different resource budget and a new study.

## Scope

Opus suggested checking recovery and resource costs against a separate reference. Gemini proposed the billing incident and separate client checks. Astra selected and implemented the assignments. The calibration programs test scoring and include solutions tailored to these contracts. This pilot does not yet establish how well the scores predict work on other repositories. The tests cover the specified behavior and cannot establish general compatibility with all upstream APIs or assess code readability.
