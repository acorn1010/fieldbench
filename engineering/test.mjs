/** These checks use public data only. Run with npm test inside engineering. */
import assert from "node:assert/strict"
import { test } from "node:test"
import { evaluate, measure, readTree, starter, summarize } from "./judge.mjs"
import { tasks, draw } from "./scenarios.mjs"
import { repair } from "./controls.mjs"

test("two sealed draws differ and replay exactly", () => {
  for (const name of Object.keys(tasks)) {
    const sample = draw(name, "alpha", "primary", [128], 1)
    assert.deepEqual(sample, draw(name, "alpha", "primary", [128], 1))
    assert.notDeepEqual(sample, draw(name, "alpha", "repeat", [128], 1))
    assert.equal(new Set(sample.map((row) => row.family)).size, 4)
  }
})

test("useful work is continuous, partial, and has no score cap", () => {
  const row = { starts: 1, startupInstructions: 1, startupPeakBytes: 1, family: "retry", size: 128, instructions: 3_000_000, peakBytes: 65536, bytes: 0, error: null }
  const score = (...rows) => summarize(rows).score
  assert.ok(Math.abs(score(row) - 32) < 1e-9)
  assert.ok(score({ ...row, size: 4096 }) > 100)
  assert.ok(score(row) > score({ ...row, bytes: 256 }))
  assert.ok(score(row) > score({ ...row, peakBytes: 65537 }))
  assert.ok(score(row) > score({ ...row, instructions: 3_000_001 }))
  assert.equal(score(row), score({ ...row, interrupts: 100 }))
  const wrong = { ...row, error: "wrong", instructions: 0 }
  assert.equal(score(wrong), 0)
  assert.equal(summarize([wrong]).cells["retry/128"].cost, 70400)
  assert.ok(score(row, wrong) > 0 && score(row, wrong) < 16)
  assert.equal(score(row, wrong), score(row, { ...wrong, instructions: 400 }))
  assert.throws(() => score())
})

test("host owns the oracle, source tree, work and restart boundaries", async () => {
  assert.throws(() => readTree(new URL("./node_modules", import.meta.url)))
  const trace = draw("billing", "x", "primary", [64], 1)[0]
  for (const code of [
    "module.exports = () => []",
    "module.exports = () => { throw Error() }",
    "while (true) {}",
    "require('node:fs')",
    "globalThis.JSON.stringify = () => '[]'",
    "module.exports = ",
  ]) {
    const files = { ...starter("billing"), "index.js": code }
    assert.ok((await measure("billing", files, trace)).error, code)
  }
  const journal = repair("journal", starter("journal"))
  const lost = { ...journal, "snapshot.js": "exports.save = () => '{}'; exports.open = () => new Map()" }
  assert.ok(
    (await evaluate("journal", lost, draw("journal", "x", "primary", [128], 1))).score <
      (await evaluate("journal", journal, draw("journal", "x", "primary", [128], 1))).score,
  )
})

for (const name of ["lookup", "pages", "billing", "journal"]) {
  test(name + " distinguishes the original, partial changes and a full repair", async () => {
    const original = starter(name)
    const sample = draw(name, "test", "primary", [128], 1)
    const before = await evaluate(name, original, sample)
    const fixed = repair(name, original)
    const after = await evaluate(name, fixed, sample)
    assert.ok(before.correct > 0 && before.correct < sample.length, JSON.stringify(before))
    assert.equal(after.correct, sample.length, JSON.stringify(after))
    assert.ok(after.score > before.score)
    assert.deepEqual(await evaluate(name, fixed, sample), after)
  })
}

test("an unreadable final checkpoint and a cursor-only patch lose credit", async () => {
  const snapshot = repair("journal", starter("journal"))
  snapshot["snapshot.js"] += "\nexports.save = () => ''"
  const session = draw("journal", "example", "primary", [128], 1)[0]
  assert.ok((await measure("journal", snapshot, session)).error)
  const base = starter("pages")
  const half = repair("pages", base)
  half["aggregator/index.js"] = base["aggregator/index.js"]
  assert.equal((await evaluate("pages", half, draw("pages", "example", "primary", [128], 1))).correct, 2)
})

test("a fix restricted to aggregate misses direct stream clients", async () => {
  const tree = repair("lookup", starter("lookup"))
  tree["index.js"] += `
    const A = require("./aggregator").Aggregator
    const stream = A.prototype.stream
    A.prototype.stream = () => ({value: () => []})
    module.exports = {aggregate: (rows,pipeline) => stream.call(new A(pipeline),rows).value()}
  `
  const sample = draw("lookup", "api", "primary", [128], 1)
  assert.equal((await evaluate("lookup", tree, sample)).correct, 0)
})

test("the grader rejects a changed lock and invalid rosters", async () => {
  const { validate, plan } = await import("./study.mjs")
  const study = plan(["one", "two"], 3)
  assert.doesNotThrow(() => validate(study))
  assert.throws(() => validate({ ...study, seed: "wrong" }))
  assert.throws(() => plan(["duplicate", "duplicate"], 3))
  assert.throws(() => plan(["../x"], 3))
  assert.throws(() => plan(["x"], 0))
})

test("seal requires a complete roster and rejects changed programs", async () => {
  const { plan, seal, grade, rescorePilot } = await import("./study.mjs")
  const { mkdtempSync, rmSync, mkdirSync, writeFileSync } = await import("node:fs")
  const { tmpdir } = await import("node:os")
  const { join } = await import("node:path")
  const temp = mkdtempSync(join(tmpdir(), "fieldbench-study-"))
  try {
    const root = join(temp, "sample", "1")
    mkdirSync(root, { recursive: true })
    const study = plan(["sample"], 1)
    assert.throws(() => seal(study, temp), /Expected one tree/)
    for (const task of Object.keys(tasks)) {
      writeFileSync(join(root, task + ".missing"), "")
    }
    const archive = seal(study, temp)
    await assert.rejects(rescorePilot(archive), /Pilot archive/)
    await assert.rejects(rescorePilot({
      ...archive,
      seal: "7261759b73ccf442ed8db859763f619dba9ac87901f8ca2a5808731bb7d0bde1",
    }), /seal mismatch/)
    const result = await grade(archive)
    assert.equal(result.primary.sample.score, 0)
    assert.equal(result.repeat.sample.score, 0)
    archive.entries["sample/1/pages"] = {}
    await assert.rejects(() => grade(archive), /seal mismatch/)
  } finally {
    rmSync(temp, { recursive: true })
  }
})

test("generated incidents include zero values, positive revisions and unordered ids", () => {
  const logs = draw("journal", "boundaries", "public", [512], 2)
    .flatMap((t) => t.steps)
    .flatMap((s) => s.input)
    .map((x) => x.write)
    .filter(Boolean)
  assert.ok(logs.every((r) => r.rev > 0))
  assert.ok(logs.some((r) => r.value === 0))
  const [{ steps }] = draw("pages", "boundaries", "public", [512], 1)
  assert.ok(steps[0].input.rows.some((row, i) => row.id !== i))
})

test("instruction and peak heap meters separate small changes and reset per guest", async () => {
  const trace = draw("billing", "meter", "primary", [128], 1)[0]
  const repaired = repair("billing", starter("billing"))
  const probe = (extra) => measure("billing", {
    ...repaired,
    "index.js": repaired["index.js"] + "\nconst original = module.exports\nmodule.exports = x => {" +
      extra + "\nreturn original(x) }",
  }, trace)
  const base = await probe("")
  const loop = await probe("for(let i = 0; i < 50; i++) { Math.abs(i) }")
  const big = await probe("new Uint8Array(2 ** 20)")
  const builtin = await probe('JSON.stringify("x".repeat(100000))')
  for (const row of [base, loop, big, builtin]) {
    assert.equal(row.error, null)
  }
  assert.equal(builtin.interrupts, base.interrupts)
  assert.ok(builtin.instructions > base.instructions)
  assert.ok(base.instructions > 0 && loop.instructions > base.instructions)
  assert.ok(base.peakBytes > 0 && big.peakBytes > base.peakBytes + 900000)
  assert.deepEqual(await probe(""), base)
})

test("comments are free and temporary work during startup has a separate meter", async () => {
  const trace = draw("billing", "comments", "public", [128], 1)[0]
  const files = repair("billing", starter("billing"))
  const probe = (prefix) => measure("billing", { ...files, "index.js": prefix + files["index.js"] }, trace)
  const base = await probe("")
  const notes = "// Example\n".repeat(2048) + "/* heading */\n"
  assert.deepEqual(await probe(notes), base)
  const load = await probe("new Uint8Array(2 ** 20)\n")
  assert.ok(load.startupInstructions > base.startupInstructions)
  assert.ok(load.startupPeakBytes > base.startupPeakBytes + 900000)
  assert.ok(load.peakBytes < 900000)
  assert.equal(load.starts, 1)
  assert.equal(load.error, null)
  const extra = { ...base, startupInstructions: base.startupInstructions * 3 }
  assert.equal(summarize([extra]).score, summarize([base]).score)
  assert.ok(summarize([extra]).startupCost > summarize([base]).startupCost)
})
