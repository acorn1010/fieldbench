# FieldBench 5 pilot

Two interactive tests measure how well a model writes a controller for a changing system. You submit one program per test. The judge gives each program fresh worlds, checks its actions and counts the resources it uses. You can earn more points by improving both decisions and efficiency.

See the [five-round replay of Astra 6.3 High and Opus 5.6 High](../../results/frontier-2/README.md) for both scores and reliability.

## The assignments

- In the [replicated ledger](cluster.md), each server sees only its own clients and incoming messages. It must coordinate with other servers so every accepted payment takes effect once. The judge changes the active majority, delays messages, cuts power and checks every reply against a separate ledger. A wrong answer or missing final audit loses the entire world's credit. Correct, early replies earn more. Delay uses simulated ticks.
- In the [laboratory](lab.md), each instrument has unknown equations. Your program chooses experiments in four rounds. It then predicts readings for 32 new inputs. After those answers are final, the judge asks for settings that produce 12 target readings. The judge runs those settings on the hidden instrument. Each phase contributes half of the quality score.

Both tests use the same [resource rules](rules.md). Read the starter and the assignment before looking at the judge or controls if you want to try a blind run.

## Try it

From the engineering directory with Node 24 and Python 3.12, use fresh destination paths.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
node bench.mjs checkout-frontier cluster /tmp/ledger
node bench.mjs checkout-frontier lab /tmp/instrument
node bench.mjs practice-frontier cluster /tmp/ledger
node bench.mjs practice-frontier lab /tmp/instrument
```

Edit index.js in each workspace. The starter shows the API and leaves the problem unsolved. Practice returns the family scores and measurements for every world reached. Use an external session controller to enforce the two practice calls and freeze the submission. The standalone practice command has no attempt counter.

## Run a comparison

Keep the study files and judge outside the authors' workspaces. For each model and round, give a fresh session the same starter and brief. Allow local tests, two calls to public practice and one final submission. Do not reveal the hidden scores between rounds. Use the same reasoning setting for all models that support it and record any differences. There is no authoring deadline.

For a five-round comparison of two models called alpha and beta, create a private directory and lock the study **before** opening assignments. Save the printed commitment. Collect the final JavaScript trees under `entries/MODEL/ROUND/TASK`, with rounds 1 through 5 and tasks cluster and lab. A missing attempt requires an explicit file such as `entries/alpha/3/lab.missing` and earns zero. Resolve infrastructure failures before sealing.

```sh
node bench.mjs lock-frontier /private/study.json 5 alpha beta
node bench.mjs seal /private/study.json /private/entries /private/archive.json
node bench.mjs grade /private/archive.json /private/results.json
node bench.mjs grade /private/archive.json /private/replay.json
cmp /private/results.json /private/replay.json
python3 check_frontier.py /private/results.json
```

Compare the seal and commitment in the report with the values saved at collection. The [checker](../check_frontier.py) recalculates costs, weights, stopping levels, points and ledger reliability. It uses the reported laboratory outcomes. Checking the original replies requires replaying the private archive with the same Node version and judge.

## Read the scores

Report **points and ledger reliability** together on each draw. Points measure how well the program performs as resources get scarce. Ledger reliability measures how often clients get every correct answer, including the final audit.

Each ledger program runs on the same 64 worlds per draw. These cover four fault patterns, two worlds per level and levels 0 through 7, where the workload reaches its maximum size. The judge reuses the scored runs. If a family stops early, it runs the remaining worlds for reliability alone and records them in `extraRows`. Levels above 7 still earn points. They fall outside the fixed reliability comparison.

The `ledgerReliability` field gives the fraction complete and the counts behind it. A wrong reply, missed audit, omitted regular reply or other failure costs one complete world. An absent program counts as 64 missing worlds. The rate includes those worlds in its denominator. No speed or resource savings can offset a failure in this metric.

Conflicting payments can differ in either account, amount, transfer count or order. Some keep the same net effect on balances. The judge varies only requests that conflict with the first receipt in processing order.

Each family starts at level zero. At every level the judge evaluates two new worlds and averages their credits. A world earns its quality divided by one plus its cost divided by the level allowance. The allowance halves each level. The product of the credits so far gives the points earned at that level. A family stops when this product drops below 0.001. For example, three successive mean credits of 0.8, 0.5 and 0.25 earn 0.8, 0.4 and 0.1 points.

Average the four family totals, then average independent attempts within each task. The overall score is `sqrt((1 + ledger) * (1 + lab)) - 1`. Report both task scores and individual attempts. A point has no fixed conversion to a percentage or production speed. Startup is measured separately on level zero. An error contributes a penalty of 70,400 to the startup diagnostic. The host watchdog flags an infrastructure interruption and requires a replay. It never assigns points.

The repeat uses the same programs on different worlds. It measures sensitivity to inputs. Variation in program quality needs separate authoring sessions. Compare models on the same study and inspect the per-family spread before interpreting small differences.

## Limits

The ledger supplies a leader, an operation order and a reliable communication window. It tests replication and recovery under that contract. It does not test leader election or guarantee correctness under every network fault. The laboratory measures inference and control in four synthetic families with discrete settings and no noise. The model writes a discovery algorithm before seeing the instruments.

The number of levels has no preset limit. Server count, workload size and instrument dimensions stop growing at the bounds in the briefs. Each real implementation also has a minimum cost. Watch for converging scores within individual families. Recalibrate on new tasks if scores cluster, and freeze changes before the next comparison.
