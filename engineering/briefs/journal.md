# Replica journal • Recovery on small disks

Our old replica appended every write to its local journal. Full snapshots are now expensive and restarted replicas sometimes bring back deleted records. Keep the reader compatible and make recovery cheaper. You can change the internal storage and snapshot format together.

The worker calls `require("./index")(commands, saved)`. The first saved value is null. Return `[replies, snapshot]` where snapshot is a string. A new process gets only that string when the next block starts. After the final block a separate reader calls `require("./snapshot").open(snapshot)` and then `require("./store").get(store, key, now)` on every key. The reader must recover the same answers. The last step in each example has probe set to true for this reader.

- A command has now, optional write, and read. Apply the write first, then reply for the read key. Time never decreases.
- Writes have key, positive revision rev, value and until. Keep only a strictly newer revision per key. Ignore an equal or older revision even if the current record expired.
- A null value deletes the key. A non-null until expires the value at that time, including the exact second. Never fall back to an older value.
- Reply `[rev, value]` for a live key, `[rev, null]` after deletion or expiry, and `[0, null]` for an unseen key. Zero is a valid value.

The workloads cover a single session, four blocks with restarts, deletion and expiry, and stale replica writes. Each block ends with reads of all keys. Every snapshot costs its full UTF-8 byte length, including the last one.
