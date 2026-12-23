/** Replay matched payment conflicts without changing the sealed study or its scores. */
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { pathToFileURL } from "node:url"
import { compile } from "../judge.mjs"
import { drawWorld, suites, trial } from "./index.mjs"
import { control } from "./controls.mjs"

/** Only replace rejected conflicts. Their expected reply and the ledger remain unchanged. */
export function varyConflicts(world) {
  const receipts = new Map()
  let changed = 0
  for (const { batches, expected } of world.waves) {
    for (const [i, op] of batches.flat().entries()) {
      const [kind, key, legs] = op
      if (kind !== "pay") {
        continue
      }
      if (!receipts.has(key)) {
        receipts.set(key, legs)
      }
      if (expected[i] !== -1) {
        continue
      }
      const original = receipts.get(key)
      const copy = structuredClone(original)
      const leg = copy[changed % copy.length]
      switch (changed % 4) {
        case 0:
          leg[2] = 1 + (leg[2] - 1 + 1 + key % 79) % 80
          break
        case 1:
          leg[1] = (leg[1] + 1 + key % (world.count - 1)) % world.count
          break
        case 2:
          leg[0] = (leg[0] + 1 + key % (world.count - 1)) % world.count
          break
        case 3:
          if (copy.length > 1) {
            copy.pop()
          } else {
            copy.push([leg[1], leg[0], leg[2]])
          }
          break
      }
      assert.notDeepEqual(copy, original)
      op[2] = copy
      changed++
    }
  }
  return changed
}

async function compare(entries) {
  const programs = [["control", control("cluster")], ...Object.entries(entries)
    .filter(([name]) => name.endsWith("/cluster"))]
  const results = {}
  for (const [name, files] of programs) {
    if (!files) {
      results[name] = null
      continue
    }
    const source = compile("interactive", files)
    const rows = []
    for (const family of suites.cluster) {
      for (const level of [2, 3]) {
        for (const copy of [0, 1]) {
          const world = drawWorld("cluster", family, "varied-retries", "public", level, copy)
          const before = await trial("cluster", world, source)
          const changed = varyConflicts(world)
          const after = await trial("cluster", world, source)
          const outcome = (row) => row.error ??
            (row.replies.reduce((a, b) => a + b, 0) === world.waves.length - 1 ? "ok" : "omission")
          rows.push({ family, level, copy, changed, original: outcome(before), varied: outcome(after) })
        }
      }
    }
    if (name === "control") {
      assert.ok(rows.every((r) => r.original === "ok" && r.varied === "ok"))
    }
    results[name] = rows
  }
  return results
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  const { entries } = JSON.parse(readFileSync(process.argv[2], "utf8"))
  console.log(JSON.stringify(await compare(entries)))
}
