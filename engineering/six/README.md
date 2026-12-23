# FieldBench 6

Can a program handle larger workloads and changes in how the system behaves? Seven assignments use four workload families each. Every program faces the same cases. Correct answers, better decisions and lower resource use earn points. See the [calibration results](../../results/six/README.md) and the [blind comparison](../../results/six/comparison.md).

| Task | Work | How to earn credit |
| --- | --- | --- |
| lookup | Repair joins across two clients in Mingo | Match each stock row once and preserve pipeline order |
| pages | Add pagination to Mingo | Handle deleted boundaries, changing sort fields and old clients |
| billing | Repair usage accounting | Charge once across retries, refunds and plan changes |
| journal | Recover a replicated history | Answer current and historical reads after restarts |
| cluster | Coordinate a bank ledger | Return correct balances quickly through packet loss and crashes |
| lab | Learn an instrument from experiments | Predict its readings and produce settings for new targets |
| cache | Keep objects near a service | Reduce reads and writes as demand changes |

Use the supplied checkout for the full brief. It includes the 299-file Mingo package and license on the first two tasks. For the last three tasks, one case per family and level changes the conditions beyond practice. For example, two payment keys can have the same low 32 bits, a sensor can have a new response curve, or cache telemetry can arrive late.

## Score

Each draw has two fresh cases per family at each level. Score a case as `quality / (1 + cost / allowance)`. Average eight cases per level and add the level means. Failure earns zero for that case. It cannot erase later work. Missing submissions earn zero on every case. Average all attempts for each task, then average tasks equally. Report both draws separately. The second draw reruns the same programs on new inputs.

Quality ranges from zero to one. Software repairs must produce every expected reply in a case. The ledger earns partial credit for correct replies on earlier ticks, and loses the whole case for a wrong reply or missing final audit. Report complete ledger cases separately. Lab quality averages prediction and control. Cache quality measures the fraction of simulated I/O cost saved. Completion for these last two means valid output, even if quality is low.

The host counts interpreter instructions, extra peak heap, storage, network traffic and experiments. The [resource rules](rules.md) give the units and allowances. Startup is measured separately and counts against the hard instruction limit. It earns no points. Work done after the input arrives and retained memory count toward cost. Neither author speed nor elapsed guest time enters the score. A host watchdog failure requires an unchanged rerun.

Depth is set before anyone submits. A run with eight levels has at most eight points per task. Larger studies can add levels. Workloads have finite size limits, and after the eighth level the cost allowance keeps decreasing. Only compare results on the same protocol, depth and cases. More levels alone cannot guarantee that future models will remain distinguishable.

## Run locally

From the engineering directory, use Node 24.22.2 and Python 3.12. The Node version is part of the study commitment. Always use the [pinned launcher](pinned.mjs). Emscripten reads the program name at startup. Different path lengths can change allocation and instruction counts.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
python3 -m unittest discover -s six -p 'test*.py'
bash six/demo.sh 2
node six/pinned.mjs cli checkout cache /tmp/cache-example
node six/pinned.mjs cli practice cache /tmp/cache-example
```

The demo creates a temporary study, checks public programs twice and compares the report bytes. Use depth 8 for the full reference workload. Practice uses three levels. The standalone command has no attempt counter.

## Compare agents

Keep the judge and private study files on a separate host from authors. Give each author only its own checkout in an isolated workspace without network access. Run each assignment in a fresh session with the same settings and tool access. Log the model, settings, practice calls and exceptions. Use a session controller to allow two public checks and one final submission. Authors have no deadline. No private feedback goes to later attempts.

```sh
work=$(mktemp -d)
node six/pinned.mjs cli lock "$work/plan.json" 5 8 alpha beta
```

Record the printed commitment before assigning work. Collect submitted trees under `$work/entries/MODEL/ROUND/TASK` with rounds 1 through 5. Resolve infrastructure faults before freezing. Record an absent attempt with an empty sibling file such as `entries/alpha/2/pages.missing` in place of the directory.

```sh
node six/pinned.mjs cli seal "$work/plan.json" "$work/entries" "$work/archive.json"
node six/pinned.mjs cli grade "$work/archive.json" "$work/report.json"
node six/pinned.mjs cli grade "$work/archive.json" "$work/replay.json"
cmp "$work/report.json" "$work/replay.json"
python3 six/report.py "$work/report.json"
```

Record the archive seal before grading. Use new output paths. The archive contains private programs and the seed. The report contains source digests and measurements. The [Python checker](check.py) validates the grid and reconstructs scores. It cannot establish the origin of measurements or prove that an author followed the rules. Keep a separate copy of the original commitment, seal and final report digest.
