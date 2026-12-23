# FieldBench 5 pilot results

Astra 6.3 High led by 1.7% overall on the primary inputs and 2.2% on fresh inputs. **The overall comparison is inconclusive.** Opus 5.6 High earned more ledger points and Astra earned more science points on both draws. Five independently written programs per model per task leave substantial uncertainty.

| Score | Astra primary | Opus primary | Astra repeat | Opus repeat |
| --- | ---: | ---: | ---: | ---: |
| Distributed ledger | 1.8354 | 1.8613 | 1.8240 | 1.8947 |
| Scientific discovery | 1.8905 | 1.8023 | 1.9371 | 1.7865 |
| **Overall** | **1.8628** | **1.8317** | **1.8800** | **1.8401** |

Higher scores mean the programs kept earning credit as difficulty rose and the cost allowance fell. These are [pilot points](../../engineering/frontier/README.md#read-the-scores). Each suite averages four families, then five attempts. The overall score is the geometric mean of the two suite scores after adding one to each, minus one. Keep these numbers separate from earlier benchmark results.

## Where the difference came from

| Family | Astra primary | Opus primary | Astra repeat | Opus repeat |
| --- | ---: | ---: | ---: | ---: |
| Stable | 1.810 | 1.799 | 1.758 | 1.809 |
| Partition | 1.875 | 1.931 | 1.821 | 1.884 |
| Churn | 1.721 | 1.811 | 1.844 | 1.922 |
| Storm | 1.936 | 1.905 | 1.873 | 1.964 |
| Linear | 3.811 | 3.514 | 3.813 | 3.520 |
| Coupled | 1.959 | 1.972 | 2.181 | 1.948 |
| Switches | 1.128 | 1.016 | 1.172 | 1.039 |
| Cascade | 0.663 | 0.708 | 0.583 | 0.639 |

**Ledger efficiency.** Every entry answered all requests correctly through level 4 on both draws. Across these 400 matched program runs per model, Opus sent about 6.7 kB per run and saved 1.4 kB. Astra sent 25.6 kB and saved 4.3 kB. The judge charged for traffic, storage, instructions and memory. Opus averaged about 49 cost units and Astra averaged 94.

**Ledger reliability.** Across levels 0 through 6, which every entry reached, Astra completed all 560 program runs. Opus completed 554. Its third attempt gave two wrong replies at level 5 on the primary draw. Its first and fourth attempts missed four final audits at level 6 on the repeat. All six failures involved restarts. Opus reached 56 additional runs at level 7 and missed one more audit. Some Opus programs used shorter payment records and skipped writes to reduce costs. The measurements alone cannot establish the cause of each failure.

**Science.** Both models were perfect on linear prediction and design at level zero. The ladder still separated them at higher loads. Most of Astra's primary science lead came from the linear family. Opus led on the hardest family, cascade, in both draws. No program has to identify an equation explicitly. The judge measures predictions and the effects of chosen settings. The first Opus science program threw exceptions on both level 7 linear worlds on each draw.

## How sensitive is the result?

The following exploratory 95% intervals estimate the difference in points, Astra minus Opus. We resampled the five programs with replacement independently within each model and task 20,000 times. The worlds stayed fixed. The repeat used the same programs on new worlds. Neither check establishes a ranking across other tasks or model versions.

| Score | Primary interval | Repeat interval |
| --- | ---: | ---: |
| Ledger | −0.053 to −0.007 | −0.085 to −0.056 |
| Science | −0.043 to +0.213 | +0.051 to +0.263 |
| Overall | −0.036 to +0.094 | −0.011 to +0.098 |

One Opus science session reported using its own scratch folder for test scripts and drafts outside the assigned directory. This broke the workspace rule. We kept the entry in the full comparison. Excluding science round five for both models leaves the primary overall scores at 1.8599 and 1.8534 and the repeat at 1.8829 and 1.8657, Astra first in each pair.

## Individual scores

| Draw | Task | Model | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Primary | Ledger | Astra | 1.8428 | 1.8386 | 1.8382 | 1.8239 | 1.8335 |
| Primary | Ledger | Opus | 1.8397 | 1.9119 | 1.8437 | 1.8600 | 1.8514 |
| Primary | Science | Astra | 1.9861 | 1.6964 | 1.8722 | 1.9838 | 1.9139 |
| Primary | Science | Opus | 1.8111 | 1.8546 | 1.9344 | 1.7816 | 1.6300 |
| Repeat | Ledger | Astra | 1.8331 | 1.8267 | 1.8264 | 1.8115 | 1.8222 |
| Repeat | Ledger | Opus | 1.8866 | 1.9125 | 1.8700 | 1.9060 | 1.8987 |
| Repeat | Science | Astra | 1.9754 | 1.9187 | 1.8789 | 1.9993 | 1.9134 |
| Repeat | Science | Opus | 1.8037 | 1.8494 | 1.9294 | 1.7651 | 1.5848 |

## Separate check for conflicting payments

The frozen generator changes the first transfer amount by one whenever it creates a conflicting retry. Some programs used short payment records that can confuse distinct requests. We added a [separate test](../../engineering/frontier/retries.mjs) after an author disclosed this risk. It does not change the official scores.

We ran each of the ten ledger programs on the same 16 public worlds at levels 2 and 3. We then varied 171 rejected payments across those worlds. Changes affected the amount, sender, recipient or number of transfers. Every expected reply, balance and network fault stayed the same. The reference program passed both versions.

| Model | Original runs completed | Varied runs completed |
| --- | ---: | ---: |
| Astra 6.3 High | 80 of 80 | 80 of 80 |
| Opus 5.6 High | 80 of 80 | 77 of 80 |

Opus round two gave one wrong answer and round five gave two. These are [matched checks](retries.json) of a specific weakness. They cannot estimate a real service's failure rate. A future study should vary the conflicts in the frozen generator and report reliability alongside efficiency.

## Run conditions and verification

We used five fresh sessions per model per task, 20 distinct programs, two public practice runs each and no authoring deadline. The requested and executed models matched the roster, with high reasoning effort for both. The authoring environment allowed local tests. Workspace restrictions relied on instructions. The judge ran submitted code in isolated QuickJS guests.

Four Opus lab sessions reported trying to display observations through exceptions during public practice. The practice records contain generic error labels, with no exception text or readings. Some authors also used the reported costs to infer properties of the instruments. We retained these entries. Practice feedback can reveal regularities in the generator, and the two hidden draws share its rules.

The study commitment was recorded before authoring. We checked each receipt and sealed the programs before hidden grading. The judge used Node 24.22.2 at commit `1a3eca5`. Replaying the sealed archive reproduced all 2,232 world measurements byte for byte. The [measurements](measurements.json) include the study commitment, archive seal and source digests. The seed and submitted code stay private.

Run these commands from the repository root to check the arithmetic and reproduce the breakdowns. Verifying the original replies requires the private archive.

```sh
python3 engineering/check_frontier.py results/frontier-1/measurements.json
python3 results/frontier-1/analyze.py
```
