# FieldBench Engineering replay

Astra 6.3 High scored **36.8% above Opus 5.6 High** on the primary set and **37.1% above** on the repeat. Both models answered all 960 hidden traces correctly. These scores measure how efficiently the submitted programs handled those traces. Correctness alone gave us no way to separate the models.

| Assignment | Astra primary | Opus primary | Astra repeat | Opus repeat |
| --- | ---: | ---: | ---: | ---: |
| Missing offers | 6.04 | 4.64 | 6.05 | 4.63 |
| Report pages | 7.74 | 7.91 | 7.75 | 7.92 |
| Usage billing | 11.68 | 8.01 | 11.72 | 8.01 |
| Replica journal | 6.81 | 3.52 | 6.80 | 3.52 |
| **Overall** | **7.84** | **5.73** | **7.85** | **5.72** |
| Only rounds 4 and 5, untimed from the start | 7.92 | 5.59 | 7.93 | 5.59 |

Each model wrote five programs per assignment for the [original pilot](../engineering-1/README.md#run-conditions). We replayed those 40 programs on the same two sets of hidden inputs. The agents received no new feedback or attempts. They optimized for the original rules. A fresh comparison under the new rules could give different results.

## Why the ranking changed

The [original score](../engineering-1/README.md) put Opus ahead by 22.9% on the primary set. It used the number of times QuickJS checked whether to stop as a proxy for work. Those checks miss much of the work inside built-in functions. On Missing offers and Report pages every Opus trace reached just one check. All ten programs tied at 256.74.

These [scoring rules](check.py) charge for WebAssembly instructions, peak extra heap and saved bytes, including module initialization. A [later replay](../engineering-3/README.md) separates startup costs. The new meter separates all five Opus submissions on each of those assignments. The biggest gap came from Replica journal. On the primary set, Astra averaged 4.89 checks and 87 million instructions per trace. Opus averaged 4.27 checks and 190 million instructions. The old counter rewarded the programs that did more interpreter work on this task.

| Change to the scoring formula | Astra lead on primary | Astra lead on repeat |
| --- | ---: | ---: |
| Replace checks with instructions, keep the original setup and storage charges | 38.2% | 38.4% |
| Instructions alone | 39.1% | 39.4% |
| Instructions, heap and storage | 36.8% | 37.1% |
| Double the heap charge | 35.0% | 35.3% |
| Double the storage charge | 36.6% | 36.9% |

The weights reflect benchmark design choices. Instruction counts describe this build of QuickJS. They cannot predict a percentage change in production latency. The two scoring methods have different scales.

## How stable is the lead?

Removing Replica journal left Astra ahead by 22.8% on the primary set and 23.2% on the repeat. Omitting any other single assignment also left Astra ahead. Opus led narrowly on Report pages, where the five attempts for each model varied considerably.

Resampling attempts 20,000 times within each model and assignment gave 95% percentile intervals of 22.4% to 52.7% and 22.6% to 53.0% for Astra's lead. These intervals hold the four tasks fixed. Five attempts per task give limited evidence about variation between sessions. The repeat changes the inputs and uses the same programs. Neither draw measures maintainability or success on unrelated codebases.

The [public stress check](stress.json) used 4,096 units per trace. All 160 traces were correct. Each model had five distinct scores on each assignment. The stress check contributes no points.

## Verification

We ran the sealed archive twice with Node 24.22.2. The two reports matched byte for byte. The [measurements](measurements.json) retain the study commitment, archive seal and program digests. The new protocol has its own digest. Program source and the private seed stay outside the report.

Run `python3 results/engineering-2/check.py` from the repository root with Python 3.10 or later. The [checker](check.py) matches the program digests, trace families, sizes, errors, interrupt counts and saved bytes to the original records. It rebuilds the scores, intervals and variations above from the raw counts. Repeating the execution itself requires the [private archive](../../engineering/README.md#rescore-the-sealed-pilot).
