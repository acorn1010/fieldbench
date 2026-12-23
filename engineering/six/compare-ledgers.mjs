/** Compare two public reference designs on the same cases, keeping every failed world. */
import { readFileSync } from "node:fs"
import { control } from "../frontier/controls.mjs"
import { runGrid } from "./runner.mjs"

const files = { "index.js": readFileSync(new URL("./handoff.js", import.meta.url), "utf8") }
const tests = {
  broadcast: control("cluster"),
  handoff: { "index.js": files["index.js"].replace("const compact = true", "const compact = false") },
  compact: files,
}
const seed = process.argv.includes("--confirm") ? "ledger-confirmation-1" : "ledger-validation-1"
const reports = {}
for (const [name, entry] of Object.entries(tests)) {
  reports[name] = []
  for (const split of ["primary", "repeat"]) {
    const result = await runGrid("cluster", entry, seed, split, 8)
    reports[name].push(result)
    console.error(name, split, result.complete, result.score, result.byLevel.slice(4).reduce((a, b) => a + b) / result.score)
  }
}
console.log(JSON.stringify(reports))
