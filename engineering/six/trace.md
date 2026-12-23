# Twitter cache replay

Use `traceWorld(index)` with `runCache` after freezing the policies. Keep this check
separate from calibration, tuning and scoring. All four slices are public. They
can test transfer to a different source of demand if the policies did not use
them during development. They cannot serve as secret test cases.

## Source and reuse

[Twitter's anonymized production cache traces](https://github.com/pelikan-io/cache-trace)
were collected in March 2020. See Juncheng Yang, Yao Yue and K. V. Rashmi,
[A large scale analysis of hundreds of in-memory cache clusters at Twitter](https://www.usenix.org/conference/osdi20/presentation/yang),
OSDI 2020. The authors recommend cluster 52 for admission and eviction studies.
We used [CacheMon's conversion](https://github.com/cacheMon/cache_dataset)
of that cluster, the `oracleGeneral.sample10` file from its public S3 bucket.
The authors and CacheMon publish the data under
[Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/).
The same license applies to the adapted `trace.json`. The changes are listed below.

## What the check measures

- Take 512 consecutive requests at each zero-based record offset 0, 16384,
  32768 and 49152. Restart empty each time. All four windows come from the
  first 26 seconds of one sampled cluster and may share hot objects.
- Preserve order and repeated access. Replace each 64-bit key with a local
  integer in order of first appearance. Round object sizes up to 128-byte
  blocks. Discard timestamps and future access information.
- End a batch after eight requests or before a repeated key. Heat counts the
  previous four batches containing the key. The simulated cache holds 48
  blocks and a miss costs five units plus one per block.
- The source format omits operation type. Treat every access as a read.
  This checks admission and eviction under observed reuse. It cannot validate
  dirty writes, expiry, production latency or performance across clusters.
  The short cold starts also limit comparisons with long-running caches.

## Rebuild the offline fixture

From this directory with Node 24.2 or later, download only the first 512 KiB.
The adapter checks the compressed prefix against the SHA-256 in `trace.mjs`
before decoding any records. No credentials or network access are needed
for normal replay.

```sh
curl -fsS --max-filesize 524288 --range 0-524287 \
  'https://cache-datasets.s3.amazonaws.com/cache_dataset_oracleGeneral/2020_twitter/cluster52.oracleGeneral.sample10.zst' \
  | node trace.mjs | cmp - trace.json
```

The expected SHA-256 of the resulting 9,000-byte JSON is
`3506e9b070ded124e9a11a6bdea4a01a73310480e8302663ba7f74624ed613d0`.
The file contains only local request IDs and sizes in blocks.
