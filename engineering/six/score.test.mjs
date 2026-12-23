/** Regression checks for independent credit and fixed coverage. */
import { test } from "node:test"
import assert from "node:assert/strict"
import { summarize, points } from "./score.mjs"

const perfect = { quality: 1, error: null, instructions: 16000000, peakBytes: 0, bytes: 0, network: 0, experiments: 0 }
const rows = Array.from({length: 8}, (_, level) => ({ ...perfect, replies: [5 + level, 0, 0, 0, 0], level, family: "stable", copy: 0 }))

test("a missed early level cannot erase later progress or improve the average", () => {
  const total = summarize("cluster", rows)
  const failure = summarize("cluster", [{...rows[0], error: "wrong"}, ...rows.slice(1)])
  assert.ok(Math.abs(total.score - failure.score - points("cluster", rows[0])) < 1e-12)
  assert.equal(failure.complete, 7)
  assert.ok(Math.abs(total.score - 2 * summarize("cluster", rows.slice(0, 4)).score) < 1e-12)
  assert.ok(points("cluster", rows[0]) > points("cluster", {...rows[0], instructions: 64000000}))
})

test("omitting a reply loses reliability even if the audit succeeds", () => {
  const pair = [{ ...rows[0], replies: [0, 5, 0, 0, 0] }, { ...rows[0], copy: 1, replies: [0, 4, 0, 0, 0], quality: 0.64 }]
  assert.equal(summarize("cluster", pair).complete, 1)
  assert.throws(() => summarize("cluster", [pair[0], pair[0]]))
})

test("work pressure keeps increasing after input size stops growing", () => {
  const sample = rows[7]
  for (const level of [8, 9, 20]) {
    assert.equal(points("lab", { ...sample, level }),
      points("lab", { ...sample, instructions: sample.instructions * (level - 6) }))
  }
})
