/** Public reference checks for the harder workload families and the scoring ladder. */
import { test } from "node:test"
import assert from "node:assert/strict"
import { incident, families, climb } from "./ladder.mjs"
import { evaluate } from "./judge.mjs"
import { reference } from "./ladder-controls.mjs"

test("rising targets give continuous credit and have no last level", async () => {
  const fixed = (rate) => async () => ({ score: rate, correct: 2, rows: [{}, {}] })
  const low = await climb(fixed(1))
  const high = await climb(fixed(2 ** 12))
  assert.ok(high.score > low.score + 10)
  assert.ok(high.levels.length > 12)
  assert.equal((await climb(fixed(0))).score, 0)
  assert.ok((await climb(fixed(1.01))).score > low.score)
})

for (const task of ["lookup", "pages", "billing", "journal"]) {
  test(task + " harder cases agree with the independent repair", async () => {
    const files = reference(task)
    assert.equal(families[task].length, 4)
    for (const family of families[task]) {
      const traces = incident(task, family, "public-test", "primary", 0)
      assert.deepEqual(traces, incident(task, family, "public-test", "primary", 0))
      assert.notDeepEqual(traces, incident(task, family, "public-test", "repeat", 0))
      assert.notDeepEqual(traces[0], traces[1])
      const result = await evaluate(task, files, traces)
      assert.equal(result.correct, 2, JSON.stringify(result.rows))
    }
  })
}

test("pagination calls all four clients through index.js alone", async () => {
  const files = {
    "index.js": `
      function cursor(name) {
        return {
          sort() { return this },
          after() { return this },
          limit() { return this },
          hasNext() { return true },
          next() { return name },
          all() { return [] },
        }
      }
      exports.find = () => cursor("find")
      exports.Query = class { find() { return cursor("Query") } }
      exports.aggregate = () => ["aggregate"]
      exports.Aggregator = class { run() { return ["Aggregator"] } }
    `,
  }
  const calls = ["cursor", "pipeline", "cursor", "pipeline"].map(channel => ({ channel }))
  const expected = [["find"], ["Aggregator"], ["Query"], ["aggregate"]]
  const trace = { family: "shifting", size: 1, steps: [{ input: { rows: [], calls }, expected }] }
  const result = await evaluate("pages", files, [trace])
  assert.equal(result.correct, 1, JSON.stringify(result.rows))
})

test("the study lock binds the task version", async () => {
  const { plan, validate } = await import("./study.mjs")
  const study = plan(["one"], 1, "ladder")
  assert.equal(study.mode, "ladder")
  assert.throws(() => validate({ ...study, mode: "pilot" }))
  assert.throws(() => plan(["one"], 1, "typo"))
})

test("the oracle catches offset shortcuts, cancellations, and lost historical revisions", async () => {
  const { repair } = await import("./controls.mjs")
  const { starter } = await import("./judge.mjs")
  const pages = incident("pages", "deleted", "audit", "public", 0)[0].steps[0].input.calls
  assert.ok(pages.some((call) => call.channel !== "legacy" && call.offset > 128))
  for (const [task, family] of [["billing", "storm"], ["journal", "rollback"]]) {
    const result = await evaluate(task, repair(task, starter(task)), incident(task, family, "audit", "public", 0))
    assert.equal(result.correct, 0)
  }
})
