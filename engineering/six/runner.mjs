/** Run one fixed grid. Keep the guest, oracle, trace generation and host counters separate. */
import { createHash } from "node:crypto"
import { compile, measure } from "../judge.mjs"
import { families, incident } from "../ladder.mjs"
import { drawWorld, suites, trial } from "../frontier/index.mjs"
import { drawTransfer } from "./transfer.mjs"
import { runCache, cache, cacheFamilies } from "./cache.mjs"
import { summarize } from "./score.mjs"

/** All tasks have four families. A scored draw contains two worlds per family and level. */
export const tracks = { ...suites, cache: cacheFamilies, ...families }

/** Give a cache policy only its current tick and bill work on the same meter as the other tasks. */
export async function evaluateCache(world, source) {
  const row = {
    starts: 0, startupInstructions: 0, startupPeakBytes: 0, interrupts: 0,
    instructions: 0, peakBytes: 0, bytes: 0, quality: 0,
  }
  row.error = await runCache(world, source, row)
  return row
}

function cacheInput(family, seed, split, level, copy, shifted) {
  let state = createHash("sha256").update(JSON.stringify([seed, split, "cache", family, level, copy])).digest().readUInt32LE()
  return cache(family, level, (n) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return Math.floor(n * state / 2 ** 32)
  }, shifted)
}

/** Never stop a track early. A missing attempt loses all its assigned worlds. */
export async function runGrid(task, files, seed, split, depth) {
  const service = Object.hasOwn(families, task)
  const source = files && compile(service ? task : "interactive", files)
  const rows = []
  for (let level = 0; level < depth; level++) {
    for (const family of tracks[task]) {
      const traces = service && files && incident(task, family, seed, split, level)
      for (const copy of [0, 1]) {
        const shifted = split !== "practice" && copy === 1
        let row
        if (!files) {
          row = { quality: 0, error: "missing" }
        } else if (service) {
          row = await measure(task, files, traces[copy], source)
          row.quality = Number(row.error === null)
        } else if (task === "cache") {
          row = await evaluateCache(cacheInput(family, seed, split, level, copy, shifted), source)
        } else {
          const draw = shifted ? drawTransfer : drawWorld
          row = await trial(task, draw(task, family, seed, split, level, copy), source)
        }
        rows.push({ level, family, copy, ...row })
      }
    }
  }
  return { ...summarize(task, rows), rows }
}
