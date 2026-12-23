/** Compare six fixed cache controls on generated inputs and on observed demand. */
import { compile } from "../judge.mjs"
import { evaluateCache, runGrid } from "./runner.mjs"
import { cacheControl } from "./cache.mjs"
import { policies } from "./policies.mjs"
import { traceCount, traceWorld } from "./trace.mjs"
import { points } from "./score.mjs"

const controls = { recency: cacheControl(false), savings: cacheControl(true), ...policies }
const reports = {}
for (const [id, files] of Object.entries(controls)) {
  const synthetic = []
  for (const split of ["primary", "repeat"]) {
    const result = await runGrid("cache", files, "cache-validation-1", split, 8)
    if (result.complete !== result.total) {
      throw Error("Invalid policy " + id)
    }
    synthetic.push(result)
  }
  const observed = []
  for (let i = 0; i < traceCount; i++) {
    const row = await evaluateCache(traceWorld(i), compile("interactive", files))
    if (row.error) {
      throw Error("Invalid policy " + id)
    }
    observed.push({ ...row, points: points("cache", { ...row, level: 0 }) })
  }
  reports[id] = { synthetic, observed }
}
console.log(JSON.stringify(reports))
