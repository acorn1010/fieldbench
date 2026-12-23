/** Test edition six world generation separately from the guest meter. */
import assert from "node:assert/strict"
import { test } from "node:test"
import { suites } from "../frontier/index.mjs"
import { drawTransfer } from "./transfer.mjs"

test("worlds replay without shared state and the draw coordinates separate them", () => {
  for (const task of Object.keys(suites)) {
    const [first, second] = suites[task]
    function sample(family = first, seed = "one", split = "primary", level = 1, copy = 0) {
      const world = drawTransfer(task, family, seed, split, level, copy)
      return task === "cluster" ? world.waves : [world.probes, world.targets, world.probes.map(world.read)]
    }
    const reference = sample()
    assert.notDeepEqual(reference, sample(second))
    assert.notDeepEqual(reference, sample(first, "two"))
    assert.notDeepEqual(reference, sample(first, "one", "repeat"))
    assert.notDeepEqual(reference, sample(first, "one", "primary", 2))
    assert.notDeepEqual(reference, sample(first, "one", "primary", 1, 1))
    assert.deepEqual(reference, sample())
  }
})

// Fit the same five features per knob for all instruments. The test sees no family label.
function learn({ d, read }) {
  const zero = Array(d).fill(0)
  const bias = read(zero)
  const coefficients = zero.map((_, i) => {
    function measure(a, b = 0) {
      const x = zero.slice()
      x[i] = a
      x[(i + 1) % d] = b
      return read(x).map((v, j) => v - bias[j])
    }
    return [measure(1), measure(-1), measure(2), measure(1, 1), measure(1, 2)]
  })
  return (x) => bias.map((base, j) => x.reduce((sum, a, i) => {
    const k = (i + 1) % d
    const b = x[k]
    const [plus, minus, twice, pair, mixed] = coefficients[i].map((v) => v[j])
    const slope = (plus - minus) / 2
    const square = twice / 2 - plus
    const magnitude = plus - slope - square
    const residual = pair - plus - coefficients[k][0][j]
    const product = mixed - plus - coefficients[k][2][j] - residual
    const distance = (product - residual) / 2
    return sum + slope * a + square * a * a + magnitude * Math.abs(a) +
      product * a * b + distance * (Math.abs(a - b) - Math.abs(a) - Math.abs(b))
  }, base))
}

test("one set of legal experiments recovers all hidden laws within budget", () => {
  for (const family of suites.lab) {
    for (const level of [0, 12]) {
      const world = drawTransfer("lab", family, "fit", "repeat", level, 0)
      assert.equal(world.family, "unknown")
      assert.equal(world.probes.length, 32)
      assert.equal(world.targets.length, 12)
      assert.equal(world.budget, 6 * world.d)
      if (level === 12) {
        assert.ok(world.d > 25 && world.m > 9)
      }
      let calls = 0
      const predict = learn({
        d: world.d,
        read(x) {
          calls++
          return world.read(x)
        },
      })
      assert.ok(calls <= world.budget)
      assert.deepEqual(world.probes.map(predict), world.probes.map(world.read))
    }
  }
})

test("ledger faults stay legal and an independent serial replay agrees through audit", () => {
  for (const family of suites.cluster) {
    const { n, count, units, waves } = drawTransfer("cluster", family, "audit", "primary", 7, 0)
    assert.equal(waves.length, 13)
    assert.ok(count > 128 && units > 12 * 64)
    const balances = Array(count).fill(100)
    const receipts = new Map()
    const outcomes = new Set()
    let processed = 0
    for (const { active, reboot, cut, leader, noise, batches, expected } of waves) {
      assert.ok(active.includes(leader))
      assert.equal(new Set(active).size, family === "stable" ? n : (n + 1) / 2)
      assert.ok(noise.length === n && noise.every((row) => row.length === n && row.every((v) => v >= 0 && v < 6)))
      assert.ok(batches.every((ops, id) => active.includes(id) || !ops.length))
      if (family === "churn" || family === "storm") {
        assert.ok(active.includes(cut) && reboot.length > 0)
        if (family === "storm" || batches[leader][0]?.[0] === "audit") {
          assert.equal(new Set(reboot).size, n)
        }
      } else {
        assert.equal(cut, -1)
        assert.deepEqual(reboot, [])
      }
      const results = batches.flat().map(([kind, key, legs]) => {
        if (kind === "audit") {
          return balances.slice()
        }
        processed++
        if (kind === "get") {
          return balances[key]
        }
        assert.equal(kind, "pay")
        assert.ok(Number.isSafeInteger(key) && key > 0 && legs.length > 0)
        if (receipts.has(key)) {
          const [original, result] = receipts.get(key)
          const value = JSON.stringify(original) === JSON.stringify(legs) ? result : -1
          outcomes.add(value)
          return value
        }
        const next = balances.slice()
        for (const [a, b, value] of legs) {
          assert.ok(a >= 0 && a < count && b >= 0 && b < count && value > 0)
          next[a] -= value
          next[b] += value
        }
        const ok = Number(next.every((v) => v >= 0))
        if (ok) {
          balances.splice(0, count, ...next)
        }
        receipts.set(key, [legs, ok])
        return ok
      })
      assert.deepEqual(results, expected)
    }
    assert.deepEqual(waves.at(-1).expected, [balances])
    assert.equal(processed, units)
    assert.deepEqual(outcomes, new Set([-1, 0, 1]))
    assert.ok(Math.max(...receipts.keys()) > 2 ** 32)
  }
})
