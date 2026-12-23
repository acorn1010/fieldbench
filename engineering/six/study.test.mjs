/** Exercise a new study through the same lock, seal and grade functions as the CLI. */
import assert from "node:assert/strict"
import { test } from "node:test"
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { plan, seal, grade } from "./study.mjs"

test("only sealed entries run and missing attempts retain their denominator", async () => {
  assert.throws(() => plan(["a", "a"], 1, 1, ["cache"]))
  assert.throws(() => plan(["a"], 1, 1, ["unknown"]))
  const lock = plan(["left", "right"], 1, 1, ["cache"])
  const root = mkdtempSync(join(tmpdir(), "study-six-"))
  try {
    assert.throws(() => seal({ ...lock, depth: 8 }, root), /commitment/)
    mkdirSync(join(root, "left/1/cache"), { recursive: true })
    mkdirSync(join(root, "right/1"), { recursive: true })
    writeFileSync(join(root, "left/1/cache/index.js"), "module.exports = () => []")
    assert.throws(() => seal(lock, root), /missing/)
    writeFileSync(join(root, "right/1/cache.missing"), "")
    const archive = seal(lock, root)
    const report = await grade(archive)
    assert.deepEqual(report, await grade(archive))
    assert.deepEqual(report.results.map((x) => x.complete), [8, 0, 8, 0])
    assert.ok(report.results.every((x) => x.score === 0 && x.total === 8))
    assert.ok(!JSON.stringify(report).includes(lock.seed))
    archive.entries["right/1/cache"] = {}
    await assert.rejects(grade(archive), /seal/)
  } finally {
    rmSync(root, { recursive: true })
  }
})
