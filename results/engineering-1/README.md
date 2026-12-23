# FieldBench Engineering pilot, December 22, 2026

Opus 5.6 High scored 22.9% above Astra 6.3 High on the primary set and 22.5% above it on the repeat. Both models returned all 960 expected trace results across the two sets. The difference came entirely from the work and storage the judge charged.

| Assignment | Astra primary | Opus primary | Astra repeat | Opus repeat |
| --- | ---: | ---: | ---: | ---: |
| Missing offers | 156.04 | 256.74 | 155.45 | 256.74 |
| Report pages | 234.65 | 256.74 | 236.09 | 256.74 |
| Usage billing | 197.58 | 230.64 | 197.84 | 228.04 |
| Replica journal | 79.66 | 86.47 | 79.57 | 86.42 |
| **Overall** | **155.03** | **190.54** | **155.13** | **189.98** |
| Only rounds 4 and 5, untimed from the start | 152.28 | 188.93 | 152.59 | 188.60 |

Opus led on all four assignments. Removing Missing offers, the largest gap, left Opus ahead by 11.5% on the primary set and 10.8% on the repeat. The 95% bootstrap intervals for the Opus lead were 18.1% to 28.0% and 17.6% to 27.5%. The two rounds that began without a deadline also favored Opus, by 24.1% and 23.6% across the two sets.

## Where the benchmark ran out of room

The judge recorded exactly one QuickJS interrupt for every Opus trace on Missing offers and Report pages. This explains the identical 256.74 scores. The meter cannot distinguish improvements below one interrupt. Some programs delayed module loading or reduced branches in loops. Interrupt counts can reward these choices without a proportional change in actual CPU cost. The score gap does not tell us how much faster the code would run in production.

After grading, we ran the same 40 submissions on the existing [public stress sample](stress.json), one trace per family at 4,096 units. All 160 traces were correct. Opus still used one interrupt on 17 of 20 joins and 20 of 20 pagination traces. Doubling the largest input size left most of the ties intact. These traces do not affect the scores above.

Before another comparison, use a finer work counter, calibrate it against several correct implementations, and vary the contracts and input shapes. The current tasks measure optimization on a narrow set of APIs. They give little evidence about differences in debugging success, broader compatibility, or maintainability.

## How to read the scores

Each model wrote five programs per assignment in separate sessions. Each program ran on 24 hidden traces per set, with four incident families, three input sizes, and two traces per combination. The repeat used the same programs on new inputs. It checks sensitivity to input choice. It adds no new attempts.

The [original scoring rules](check.py) charge each correct trace `1 + QuickJS interrupts + saved UTF-8 bytes / 256`. A [separate replay](../engineering-2/README.md) measures instructions and heap use on these same programs. A wrong trace earns no work and incurs the full cost. Each assignment uses the mean of all five attempts. The combined score gives each assignment the same weight using a shifted geometric mean. Compare models within the same assignment or across the complete suite. The units differ between assignments.

## Run conditions

We checked all 40 model settings and submission receipts, sealed the entries together, and graded the archive twice. The two reports matched byte for byte. The judge used Node 24.22.2 and QuickJS Emscripten 0.32.0. The [measurements](measurements.json) include the original study commitment, the archive seal, and a digest of every program. The seed and programs remain private.

Both models ran at High. Astra used Codex and Opus used Claude Agent. Each had local tools, public examples, up to two practice checks, and one final submission. Astra used 40 checks and Opus used 38. The [session records](sessions.json) include elapsed time and time spent waiting for practice results. Token counts were unavailable, so this comparison cannot establish equal inference cost.

The first three rounds showed a 20-minute deadline. We removed the limit during the run. The final two rounds started without a deadline. Nobody reached the original cutoff. The longest attempt took 10 minutes 43 seconds. Elapsed time carries no points. Seeing the original limit may still have affected how agents planned their work.

The agents shared a host. Workspace boundaries relied on instructions. In the available command records, at least 12 Opus sessions read the two-line launcher, which contains the runner path. Three used their provider's scratch folder, and one searched outside its workspace for a QuickJS executable. We found no evidence of access to hidden inputs or other submissions. We retained every entry. Future comparisons should enforce isolation with separate environments.

## Check the arithmetic

Run `python3 results/engineering-1/check.py` from the repository root with Python 3.10 or later. The [checker](check.py) rebuilds the scores from trace measurements, checks program digests across input sets, and reports what happens if you omit each assignment. It also calculates percentile intervals for the Astra to Opus score ratio by resampling five attempts with replacement within each model and assignment 20,000 times. The intervals describe variation between attempts on these four fixed tasks. Five attempts give a limited estimate of that variation.
