/** A relocated checkout must yield identical work counters. */
import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { mkdtempSync, rmSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { test } from "node:test"

test("a different launch path leaves graded results unchanged", () => {
  const root = mkdtempSync(join(tmpdir(), "launcher-six-"))
  try {
    writeFileSync(join(root, "index.js"), "module.exports = ({requests}) => [requests[0][0]]")
    const launcher = new URL("./pinned.mjs", import.meta.url)
    const code = "await import(" + JSON.stringify(launcher.href) + ")"
    function practice(path) {
      return execFileSync(process.execPath,
        ["--input-type=module", "-e", code, path, "cli", "practice", "cache", root],
        { encoding: "utf8" })
    }
    const short = practice("/a")
    assert.ok(JSON.parse(short).score > 0)
    assert.equal(short, practice("/some/other/longer/path/to/the/launcher/on/a/second/machine"))
  } finally {
    rmSync(root, { recursive: true })
  }
})
