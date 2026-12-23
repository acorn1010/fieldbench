/** Stress-test archived programs under new rules without opening the normal study lock. */
import { createHash } from "node:crypto"
import { readFileSync, writeFileSync } from "node:fs"
import { runGrid } from "./runner.mjs"

const [file, output] = process.argv.slice(2)
const { seal, ...archive } = JSON.parse(readFileSync(file, "utf8"))
const hash = (data) => createHash("sha256").update(JSON.stringify(data)).digest("hex")
if (seal !== "a044d2f5bc7b5015031e1f2cbbd1750b52ad80bbcb606aec912cbef79133ee18" || seal !== hash(archive)) {
  throw Error("Expected the original sealed pilot")
}
const results = []
for (const split of ["primary", "repeat"]) {
  for (const [slot, files] of Object.entries(archive.entries)) {
    const [model, round, task] = slot.split("/")
    const data = await runGrid(task, files, archive.study.seed, split, 8)
    results.push({ split, model, round: Number(round), task, source: hash(files), ...data })
    console.log(split, slot, data.complete, data.score.toFixed(4))
  }
}
writeFileSync(output, JSON.stringify({ seal, depth: 8, results }) + "\n", { flag: "wx" })
