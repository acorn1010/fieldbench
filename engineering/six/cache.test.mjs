/** Check accounting against small hand-worked traces and replay the generated workloads. */
import { test } from "node:test"
import assert from "node:assert/strict"
import { compile } from "../judge.mjs"
import { cache, cacheFamilies, runCache, cacheControl } from "./cache.mjs"

function draw(family, heldout = false) {
  let state = 412
  function rand(n) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return Math.floor(n * state / 2 ** 32)
  }
  return cache(family, 5, rand, heldout)
}

async function evaluate(world, code) {
  const row = {
    starts: 0, startupInstructions: 0, startupPeakBytes: 0,
    interrupts: 0, instructions: 0, peakBytes: 0, quality: 0,
  }
  const files = typeof code === "string" ? { "index.js": "module.exports = " + code } : code
  row.error = await runCache(world, compile("interactive", files), row)
  return row
}

const a = [7, 2, 10, 6, 1, null]
const b = [3, 3, 12, 7, 1, 1]
const readA = [7, 2, 10, 6, 0, 2]
const world = { capacity: 4, batches: [[a], [a], [readA, b], [b]] }

test("partial writes fetch on miss, merge until eviction and flush at the end", async () => {
  const row = await evaluate(world, "({tick}) => tick < 2 ? [7] : [3]")
  assert.equal(row.error, null)
  assert.equal(row.requests, 5)
  assert.equal(row.hits, 3)
  assert.equal(row.readCost, 22)
  assert.equal(row.writeCost, 13)
  assert.equal(row.flushCost, 7)
  assert.equal(row.ioCost, 35)
  assert.equal(row.uncachedCost, 80)
  assert.equal(row.quality, 1 - 35 / 80)
})

test("an untouched object can stay dirty across batches at exact capacity", async () => {
  const input = { capacity: 2, batches: [[a], [b], [readA]] }
  const row = await evaluate(input, "() => [7]")
  assert.equal(row.error, null)
  assert.equal(row.hits, 1)
  assert.equal(row.flushCost, 6)
  assert.equal(row.ioCost, 35)
  assert.equal(row.uncachedCost, 45)
})

test("bypassed writes are billed, including a dirty miss in the final batch", async () => {
  const row = await evaluate(world, "() => []")
  assert.equal(row.error, null)
  assert.equal(row.quality, 0)
  assert.equal(row.hits, 0)
  assert.equal(row.ioCost, 80)
  assert.equal(row.flushCost, 0)
})

test("fabricated state, stale IDs, repetition and oversized caches invalidate all earlier gains", async () => {
  for (const [code, expected] of [
    ["() => ({quality: 1, hits: 9000})", "selection"],
    ["() => [3]", "unknown"],
    ["() => ['7']", "selection"],
    ["() => [7, 7]", "duplicate"],
    ["({tick}) => tick < 2 ? [7] : [7, 3]", "capacity"],
    ["({tick}) => tick === 2 ? [] : [7]", "unknown"],
  ]) {
    const row = await evaluate(world, code)
    assert.equal(row.error, expected)
    assert.equal(row.quality, 0)
  }
})

test("guest sees one tick at a time and cannot change host prices", async () => {
  const row = await evaluate(world, `input => {
    if (Object.keys(input).sort().join() !== "capacity,requests,tick") {
      throw Error("unexpected fields")
    }
    input.requests[0].fill(0)
    return []
  }`)
  assert.equal(row.error, null)
  assert.equal(row.ioCost, 80)
})

test("families replay, shift on heldout and accept both controls", async () => {
  assert.equal(new Set(cacheFamilies).size, 4)
  for (const family of cacheFamilies) {
    const input = draw(family, true)
    assert.deepEqual(input, draw(family, true))
    assert.notDeepEqual(input.batches, draw(family).batches)
    const known = new Map()
    let uncached = 0
    for (const batch of input.batches) {
      assert.equal(new Set(batch.map(([id]) => id)).size, batch.length)
      for (const [id, size, read, write, dirty] of batch) {
        if (known.has(id)) {
          assert.deepEqual(known.get(id), [size, read, write])
        }
        known.set(id, [size, read, write])
        uncached += read + dirty * write
      }
    }
    for (const tuned of [false, true]) {
      const row = await evaluate(input, cacheControl(tuned))
      assert.equal(row.error, null)
      assert.equal(row.uncachedCost, uncached)
      assert.equal(row.ioCost, row.readCost + row.writeCost)
      assert.ok(row.quality > 0 && row.quality < 1)
    }
  }
})

test("practice heat uses prior ticks, heldout reports can lag or go missing", () => {
  for (const heldout of [false, true]) {
    const { batches } = draw("catalog", heldout)
    const recent = []
    let stale = 0, missing = 0
    for (const batch of batches) {
      for (const [id, , , , , heat] of batch) {
        if (heat === null) {
          missing++
        } else {
          assert.ok(Number.isInteger(heat) && heat >= 0 && heat <= 4)
          stale += Number(heat !== recent.filter((ids) => ids.has(id)).length)
        }
      }
      recent.push(new Set(batch.map(([id]) => id)))
      if (recent.length > 4) {
        recent.shift()
      }
    }
    assert.ok(missing > 0)
    assert.equal(stale > 0, heldout)
  }
})
