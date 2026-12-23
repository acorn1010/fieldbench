/** Check the offline Twitter replay against independently decoded request counts. */
import { test } from "node:test"
import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import assert from "node:assert/strict"
import { compile } from "../judge.mjs"
import { cacheControl, runCache } from "./cache.mjs"
import { traceCount, traceWorld } from "./trace.mjs"

const expected = [
  // distinct objects, batches, uncached cost
  [270, 83, 3744],
  [242, 109, 3710],
  [259, 102, 3574],
  [247, 98, 3563],
]

test("the offline fixture matches the verified production slices", () => {
  const data = readFileSync(new URL("./trace.json", import.meta.url))
  assert.equal(
    createHash("sha256").update(data).digest("hex"),
    "3506e9b070ded124e9a11a6bdea4a01a73310480e8302663ba7f74624ed613d0",
  )
})

test("replay preserves every access and only reports heat from prior batches", () => {
  assert.equal(traceCount, expected.length)
  assert.throws(() => traceWorld(traceCount), RangeError)
  for (const [index, [distinct, ticks, cost]] of expected.entries()) {
    const world = traceWorld(index)
    assert.deepEqual(world, traceWorld(index))
    const { capacity, batches } = world
    assert.equal(capacity, 48)
    assert.equal(batches.length, ticks)
    assert.equal(batches.flat().length, 512)
    const sizes = new Map()
    let uncached = 0
    for (const [tick, batch] of batches.entries()) {
      assert.ok(batch.length > 0 && batch.length <= 8)
      assert.equal(new Set(batch.map(([id]) => id)).size, batch.length)
      for (const [id, size, read, write, dirty, heat] of batch) {
        const recent = batches.slice(Math.max(0, tick - 4), tick).flat()
        assert.equal(heat, recent.filter(([key]) => key === id).length)
        assert.equal(dirty, 0)
        assert.equal(read, 5 + size)
        assert.equal(write, 5 + 3 * size)
        assert.equal(size, sizes.get(id) ?? size)
        sizes.set(id, size)
        uncached += read
      }
    }
    assert.equal(sizes.size, distinct)
    assert.equal(uncached, cost)
  }
})

test("both reference policies run on the observed access sequences", async () => {
  for (const tuned of [false, true]) {
    const policy = compile("interactive", cacheControl(tuned))
    for (const [index, [distinct, , cost]] of expected.entries()) {
      const row = {
        starts: 0, startupInstructions: 0, startupPeakBytes: 0,
        interrupts: 0, instructions: 0, peakBytes: 0,
      }
      assert.equal(await runCache(traceWorld(index), policy, row), null)
      assert.equal(row.uncachedCost, cost)
      assert.equal(row.requests, 512)
      assert.ok(row.hits > 0 && row.hits <= row.requests - distinct)
      assert.equal(row.writeCost, 0)
      assert.ok(row.quality > 0 && row.quality < 1)
    }
  }
})
