# Replica recovery with historical reads

The worker calls `require("./index")(commands, saved)` and gets `[replies, snapshot]`. The first saved value is null. Each later block runs in a fresh process with only the last snapshot string. After the final block a separate reader calls `require("./snapshot").open(snapshot)` and `require("./store").get(store, key, now)` to check all current keys.

Each command contains now, optional write, read and optional through. Apply the write first, then read the requested key. The clock never decreases.

- Writes have key, positive revision rev, value and until. Accept only a revision strictly higher than the last accepted revision for that key, even after expiry or deletion. Ignored writes never enter history.
- When through is present, select the newest accepted revision at most through. Otherwise select the latest. Return `[0,null]` if none qualifies.
- Return `[rev,value]` for a live value. Return `[rev,null]` for a deletion (null value) or expiry (non-null until at or before now). Never fall back to another value. Zero is valid. Apply expiry at the time of the read, including historical reads.

Workloads vary historical queries, expiry, out-of-order replication and restart frequency. Blocks end with reads of all keys. The final probe in the examples runs through the separate reader. Setup cost is separate. Request cost includes the full UTF-8 byte count of every snapshot written.
