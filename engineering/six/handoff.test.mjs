/** Keep the compact reference honest on both ledger distributions. */
import { readFileSync } from "node:fs"
import assert from "node:assert/strict"
import { test } from "node:test"
import { runGrid } from "./runner.mjs"

test("the handoff control survives rotations, retries, delayed packets and loss of memory", async () => {
  const files = { "index.js": readFileSync(new URL("./handoff.js", import.meta.url), "utf8") }
  const run = await runGrid("cluster", files, "handoff-test", "primary", 3)
  assert.equal(run.complete, 24)
  assert.ok(run.rows.every(row => row.error === null && row.replies[2] === 5 + row.level))
})
