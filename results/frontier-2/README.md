# FieldBench 5 replay with varied payment conflicts

| Model at High | Draw | Overall points | Ledger reliability | Ledger points | Science points |
| --- | --- | ---: | ---: | ---: | ---: |
| Astra 6.3 | Primary | 1.8628 | 320/320 | 1.8354 | 1.8905 |
| Opus 5.6 | Primary | 1.7762 | 281/320 | 1.7503 | 1.8023 |
| Astra 6.3 | Repeat | 1.8800 | 320/320 | 1.8240 | 1.9371 |
| Opus 5.6 | Repeat | 1.7980 | 282/320 | 1.8095 | 1.7865 |

Astra led by 4.9% on the primary inputs and 4.6% on the repeat. We changed the generator after seeing a weakness in the [original pilot](../frontier-1/README.md). We reused the same five programs per model per task. These results show how those programs handled the new conflicts. The authors had no chance to adapt.

## Where the ledger programs failed

Each round used a different program on the same 128 worlds across both draws. A complete run requires every regular reply and the final balance audit to be correct.

| Model | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 | Wrong replies | Missed audits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 128 | 128 | 128 | 128 | 128 | 0 | 0 |
| Opus | 125 | 97 | 128 | 125 | 88 | 71 | 6 |

The two Opus programs that returned wrong answers used short payment checksums. Different payments can share a checksum. Both authors reported that risk before grading. A wrong reply ends a world immediately, so each count represents one failed run. The programs from rounds 1 and 4 missed six final audits between them. These counts describe simulated workloads. They do not estimate failure rates in production.

## What changed

The [judge](../../engineering/frontier/cluster.mjs) now varies either account, the amount, the number of transfers or their order when a payment key conflicts with its first receipt. Across the 128 worlds, 2,928 of 2,931 conflicting requests differed from the pilot. All other requests, expected replies and network faults matched. All science measurements matched as well.

The [scoring formula](../../engineering/frontier/README.md#read-the-scores) is unchanged. The judge measures reliability separately on levels 0 through 7 for every program, even when it stops earning points earlier. The pilot's reliability summary covered levels 0 through 6. Those counts have different denominators.

## Verification

We checked the archive seal and all source digests against the original pilot. Two runs produced identical [measurements](measurements.json). To check the arithmetic from the repository root, run

```sh
python3 engineering/check_frontier.py results/frontier-2/measurements.json
```

With the original private archive and Node 24.22.2, use `node engineering/bench.mjs rescore-frontier /private/archive.json /private/replay.json`. This command accepts only the sealed pilot. New studies use the [normal lock and grade commands](../../engineering/frontier/README.md#run-a-comparison).
