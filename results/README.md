# How to read the measurements

Run `python3 -I -S verify.py --source ef94a3d` from the repository root to check the published scores against the measurements and the original source. See [the results](../RESULTS.md) for the tables. The JSON files use zero-based indices. All hashes use SHA-256.

## Trace a score

Each draw has a `workloads` object. Choose a task, then workload 0 or 1 in the order printed by `python3 bench.py list`. In [primary.json](primary.json) and [repeat.json](repeat.json), each workload includes the correct starter result under `reference`. Its `runs` object contains three entries per model in the original study, a single `control` and, for speed tests, a single `starter` timing check.

For example, this prints the three attempts for Sol on the first routing workload. Each gain compares the program with the starter on matching cases.

```python
import json
from pathlib import Path
from statistics import mean

draw = json.loads(Path("results/primary.json").read_bytes())
load = draw["workloads"]["route"][0]
attempts = load["runs"]["sol"]
print([row["gain"] for row in attempts])
print(mean(row["gain"] for row in attempts))
```

For Opus 5.6, open [opus56/primary.json](opus56/primary.json) or [opus56/repeat.json](opus56/repeat.json). These files store just the new runs and the new speed checks. The verifier matches them to the original starter results by task, workload and input hash.

```python
draw = json.loads(Path("results/opus56/primary.json").read_bytes())
attempts = draw["workloads"]["route"][0]["opus56"]
print(mean(row["gain"] for row in attempts))
```

| Field | Meaning |
| --- | --- |
| `input` | Hash of the whole input batch in case order |
| `code` | Hash of the program. For a reference it hashes the starter file, including its final newline |
| `plan_hash` | Hash of all returned plans, in case order |
| `values` | Per-case cost, reward or timing from the first checked run. A failed case has a null value |
| `errors` | One reason per failed case, null for successes |
| `checked` | Number of accepted cases checked independently |
| `work`, `stops`, `saves` | Interrupt counts, whether the program ran out of work, and how many plans it saved |
| `assets` | Exact Apple harvests in successful-case order. Use an integer parser that preserves more than 53 bits |
| `trials` | For successful speed workloads, seven pairs of total CPU cycles, starter first and candidate second. The initial `values` do not determine speed gain |
| `gain` | One attempt's multiplier on the entire workload, including the zero for any failed case |
| `stats` | Static code counts. They do not affect the score |
| `selection` | How the submission entered this study. A missing submission has the hash of the empty string |

The speed trials alternate execution order. The stored pairs always put the starter first. For untimed tasks the runtime can still report a timer name. It has no role in the gain.

## Follow the records

| File | Contents |
| --- | --- |
| [study-lock.json](study-lock.json) | Design, model IDs and settings, schedule, tool versions, control selection, input and source hashes |
| [entries.json](entries.json) | In schedule order, each row contains task, build, model, program hash and selection |
| [sessions.json](sessions.json) | The same order with actual model, elapsed seconds, practice feedback, method and audit labels |
| [primary.json](primary.json) | First set of measurements |
| [repeat.json](repeat.json) | New cases for the same programs in reverse execution order |
| [limits.json](limits.json) | Optimistic per-case limits on untimed objectives |
| [overlap.json](overlap.json) | Input counts, public example hashes and repeated labeled layouts |
| [additions.json](additions.json) | File hashes for models tested separately on the same inputs |
| [opus56/registration.json](opus56/registration.json) | Model ID, settings, attempt order, limits and hash of the original study lock |
| [opus56/entries.json](opus56/entries.json) | Program hashes in the order fixed before the run |
| [opus56/sessions.json](opus56/sessions.json) | Submission times, practice results, extra commands and two practice incidents |

In `sessions.json`, `seconds` is the time between opening the brief and submission, capped at 1,200 for a missed deadline. `practice_seconds` estimates total time waiting on the practice runner. `method` records a new final answer or which practice draft the author chose. `selection` distinguishes a carried entry from a new one. The late Railway entry has no draft and scores zero. Its exception rows come from checking empty source.

The Opus 5.6 session records count rejected practice inputs under `practice_stdin_errors`. A true `practice_reply_recovered` means the same author received a delayed practice report after a runner error. The [audit](../RESULTS.md#authoring-conditions) shows how the comparison changes if we leave those attempts out of every model's score. Run `python report.py --json` and look for `practice_incidents` to check the numbers.

The numerical files omit the original cases and programs. They support independent checks of the arithmetic and record links. Replaying the actual program requires the private study archive.
