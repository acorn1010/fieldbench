/** Exercise protocol failures, recovery, blind interventions and independent replay. */
import { test } from "node:test"
import assert from "node:assert/strict"
import { compile } from "../judge.mjs"
import { plan, rescoreFrontier, validate } from "../study.mjs"
import { compete, drawWorld, ledgerReliability, suites, trial } from "./index.mjs"
import { control } from "./controls.mjs"

const source = (s) => compile("interactive", { "index.js": s })
const world = (task, family, split = "primary") => drawWorld(task, family, "example", split, 1, 0)

test("frontier roster and fault draws are frozen", () => {
  const study = plan(["one"], 1, "frontier")
  validate(study)
  assert.throws(() => validate({ ...study, mode: "ladder" }))
  assert.deepEqual(world("cluster", "churn"), world("cluster", "churn"))
  assert.notDeepEqual(world("cluster", "churn"), world("cluster", "churn", "repeat"))
})

test("conflicts vary even at equal net value and preserve the first receipt", () => {
  const variants = new Set()
  for (const family of suites.cluster) {
    const input = drawWorld("cluster", family, "receipts", "primary", 5, 0)
    const seen = new Map()
    for (const { batches, expected } of input.waves) {
      for (const [i, [kind, key, legs]] of batches.flat().entries()) {
        if (kind !== "pay") {
          continue
        }
        assert.ok(legs.length >= 1 && legs.length <= 6)
        for (const [a, b, amount] of legs) {
          assert.ok(a >= 0 && a < input.count && b >= 0 && b < input.count && amount > 0)
        }
        if (!seen.has(key)) {
          assert.ok([0, 1].includes(expected[i]))
          seen.set(key, { legs, result: expected[i] })
          continue
        }
        const original = seen.get(key)
        if (expected[i] !== -1) {
          assert.deepEqual(legs, original.legs)
          assert.equal(expected[i], original.result)
          variants.add("repeat")
          continue
        }
        assert.notDeepEqual(legs, original.legs)
        if (legs.length !== original.legs.length) {
          variants.add(legs.length > original.legs.length ? "added" : "removed")
          continue
        }
        const changes = legs.flatMap((leg, j) => [0, 1, 2].filter((k) => leg[k] !== original.legs[j][k]))
        if (changes.length === 1) {
          variants.add(["sender", "recipient", "amount"][changes[0]])
        } else {
          assert.deepEqual(legs.map(String).sort(), original.legs.map(String).sort())
          variants.add("order")
        }
      }
    }
  }
  assert.deepEqual(variants, new Set(["repeat", "sender", "recipient", "amount", "order", "added", "removed"]))
})

test("early stops still face the full reliability panel and never earn extra points", async () => {
  const result = await compete("cluster", { "index.js": "module.exports=()=>({reply:[]})" }, "x", "public")
  assert.equal(result.score, 0)
  for (const family of Object.values(result.families)) {
    assert.equal(family.levels.length, 1)
    assert.equal(family.extraRows.length, 7)
  }
  const entry = { task: "cluster", ...result }
  assert.equal(ledgerReliability([entry]).wrong, 64)
  const family = entry.families.storm
  family.levels[0].rows = [{ error: "missing audit" }, { error: "network" }]
  family.extraRows[6] = [11, 12].map((n) => ({ error: null, replies: [0, n, 0, 0, 0] }))
  assert.deepEqual(ledgerReliability([entry, { task: "cluster", missing: true }, { task: "lab" }]), {
    complete: 1, wrong: 60, missingAudit: 1, omitted: 1, other: 1, missing: 64, total: 128, rate: 1 / 128,
  })
  await assert.rejects(rescoreFrontier({ seal: "wrong" }), /original frontier pilot/)
})

test("separate replicas survive rotation and power loss, including the last audit", async () => {
  const tree = control("cluster")
  for (const family of suites.cluster) {
    const input = world("cluster", family)
    const result = await trial("cluster", input, compile("interactive", tree))
    assert.equal(result.error, null)
    assert.ok(Math.abs(result.quality - 2 / 3) < 1e-9)
    assert.equal(result.replies[2], input.waves.length - 1)
    assert.ok(result.network && result.bytes)
    if (family === "storm") {
      assert.ok(result.starts > input.waves.length * 2)
    }
  }
  const wrong = tree["index.js"].replace("boot && disk", "false")
  assert.equal((await trial("cluster", world("cluster", "storm"), source(wrong))).error, "wrong")
})

test("silence, fabricated replies and invalid packets earn nothing", async () => {
  for (const [body, error] of [
    ["{}", "missing audit"], ["{reply:[]}", "wrong"], ["{send:[[0,1]]}", "address"],
    ["{save:42}", "snapshot"], ["{send:Array(16).fill([0,''])}", "packets"],
  ]) {
    const row = await trial("cluster", world("cluster", "stable"), source("module.exports=()=>(" + body + ")"))
    assert.equal(row.error, error)
    assert.equal(row.quality, 0)
  }
})

test("the linear control predicts exactly, other labs resist it and replay identically", async () => {
  const code = compile("interactive", control("lab"))
  for (const family of suites.lab) {
    const input = world("lab", family)
    const result = await trial("lab", input, code)
    assert.equal(result.error, null)
    assert.equal(result.experiments, input.d)
    assert.equal(result.prediction === 1, family === "linear")
    assert.deepEqual(await trial("lab", world("lab", family), code), result)
    assert.notDeepEqual(input.targets, world("lab", family, "repeat").targets)
  }
})

test("the lab enforces an experiment budget and withholds test values", async () => {
  for (const attempt of ["Array(999).fill(Array(d).fill(0))", "[Array(d).fill(5)]"]) {
    const row = await trial("lab", world("lab", "linear"), source("module.exports=({d})=>" + attempt))
    assert.equal(row.error, "experiment")
  }
  const inspect = control("lab")["index.js"].replace("return probes.map(predict)", "return targets")
  assert.equal((await trial("lab", world("lab", "linear"), source(inspect))).error, "exception")
})
