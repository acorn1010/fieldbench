/** Common study protocol for the two interactive challenges. No elapsed time enters a score. */
import { createHash } from "node:crypto"
import { compile } from "../judge.mjs"
import { climb } from "../ladder.mjs"
import { cluster, runCluster } from "./cluster.mjs"
import { lab, runLab } from "./lab.mjs"

/** Keep failures in one family from hiding strengths on others. */
export const suites = {
  cluster: ["stable", "partition", "churn", "storm"],
  lab: ["linear", "coupled", "switches", "cascade"],
}

// Level seven is the first level at the maximum ledger workload.
const reliabilityLevels = 8
const copies = 2

/** Count complete runs on the same ledger worlds, regardless of scoring depth. */
export function ledgerReliability(entries) {
  const counts = { complete: 0, wrong: 0, missingAudit: 0, omitted: 0, other: 0, missing: 0, total: 0 }
  for (const entry of entries) {
    if (entry.task !== "cluster") {
      continue
    }
    const worlds = suites.cluster.length * reliabilityLevels * copies
    counts.total += worlds
    if (entry.missing) {
      counts.missing += worlds
      continue
    }
    for (const name of suites.cluster) {
      const family = entry.families[name]
      for (let level = 0; level < reliabilityLevels; level++) {
        const rows = family.levels[level]?.rows ?? family.extraRows[level - family.levels.length]
        for (const row of rows) {
          if (row.error === "wrong") {
            counts.wrong++
          } else if (row.error === "missing audit") {
            counts.missingAudit++
          } else if (row.error !== null) {
            counts.other++
          } else if (row.replies.reduce((a, b) => a + b, 0) !== 5 + level) {
            counts.omitted++
          } else {
            counts.complete++
          }
        }
      }
    }
  }
  return { ...counts, rate: counts.total ? counts.complete / counts.total : null }
}

/** Generate the same paired worlds independently of prior participants and their actions. */
export function drawWorld(task, family, seed, split, level, copy) {
  const key = JSON.stringify([seed, split, task, family, level, copy])
  let block, pos = 32, index = 0
  function rand(n) {
    if (pos === 32) {
      block = createHash("sha256").update(key + index++).digest()
      pos = 0
    }
    const value = block.readUInt32LE(pos)
    pos += 4
    return Math.floor(n * value / 2 ** 32)
  }
  return (task === "cluster" ? cluster : lab)(family, level, rand)
}

/** Keep raw resource counters so an independent reader can check the arithmetic. */
export async function trial(task, world, source) {
  const row = {
    starts: 0, startupInstructions: 0, startupPeakBytes: 0, interrupts: 0, instructions: 0,
    peakBytes: 0, bytes: 0, network: 0, experiments: 0, quality: 0,
  }
  row.error = await (task === "cluster" ? runCluster : runLab)(world, source, row)
  row.cost = row.instructions / 1e6 + row.peakBytes / 65536 + row.bytes / 256 +
    row.network / 1024 + row.experiments
  row.startupCost = row.error ? 70400 : row.startupInstructions / row.starts / 1e6 + row.startupPeakBytes / 65536
  return row
}

/** Each level halves the cost allowance. Score each copy separately before taking the mean. */
export async function compete(task, files, seed, split) {
  const source = compile("interactive", files)
  const families = {}
  for (const family of suites[task]) {
    async function runLevel(level) {
      const rows = []
      for (let copy = 0; copy < copies; copy++) {
        const world = drawWorld(task, family, seed, split, level, copy)
        rows.push(await trial(task, world, source))
      }
      return rows
    }
    const result = await climb(async (level) => {
      const rows = await runLevel(level)
      const budget = (task === "cluster" ? 2048 : 512) / 2 ** level
      const mean = (f) => rows.reduce((s, r) => s + f(r), 0) / rows.length
      return {
        budget, rows, startupCost: mean((r) => r.startupCost),
        score: mean((r) => r.error ? 0 : r.quality / (1 + r.cost / budget)),
      }
    }, () => 1)
    if (task === "cluster") {
      result.extraRows = []
      for (let level = result.levels.length; level < reliabilityLevels; level++) {
        result.extraRows.push(await runLevel(level))
      }
    }
    families[family] = result
  }
  const mean = (f) => Object.values(families).reduce((s, x) => s + f(x), 0) / suites[task].length
  return { score: mean((x) => x.score), startupCost: mean((x) => x.levels[0].startupCost), families }
}
