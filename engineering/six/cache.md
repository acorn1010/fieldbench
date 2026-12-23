# Keep a remote object store fast

Choose which objects to keep in a local cache after each batch of requests. Minimize total storage I/O cost. The cache starts empty. Your synchronous CommonJS function in index.js gets one call per tick and can keep state between calls.

```js
module.exports = function decide({ tick, capacity, requests }) {
  // Keep just the first requested object if it fits.
  const [id, size] = requests[0]
  return size <= capacity ? [id] : []
}
```

Ticks start at zero. Capacity is in blocks. Each batch has distinct objects. Each request is an array `[id, size, readCost, writeCost, write, heat]`.

- The positive integer ID, size in blocks and both I/O prices stay fixed for that object.
- A read has write = 0. A partial update has write = 1. Either operation pays readCost if the object was absent at the start of the tick. Updates mark the object dirty. Reads preserve any dirty flag.
- Heat counts appearances in a recent four-tick window, or is null when telemetry is missing. The window can lag behind demand.

Return an array of distinct integer IDs from your previous cache or the current batch. Their sizes must sum to at most capacity. An invalid selection earns zero for the world. Each dirty object you omit costs writeCost, even if you never cached it. Keeping a dirty object lets you combine further writes. The judge flushes all remaining dirty objects at the end.

Quality is `1 - total I/O cost / uncached I/O cost`. The uncached policy returns [] every tick and pays for every fetch and every update. It earns zero.

Expect a mix of popular catalog items, one-time scans, shifting session traffic and repeated updates. You receive neither the traffic family nor future requests. Scored workloads can change locality faster, include more cold requests and have more delayed or missing telemetry than practice.
