/** Replay a CC BY 4.0 adaptation of Twitter cluster 52. See trace.md for credit and provenance. */
import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { constants, zstdDecompressSync } from "node:zlib"

const starts = [0, 16384, 32768, 49152]
const requestsPerSlice = 512
const blockBytes = 128
const width = 8

/** Number of disjoint slices available for the external check. */
export const traceCount = starts.length

/** Start cold on one slice. Split before repeated keys so no request is lost or reordered. */
export function traceWorld(index = 0) {
  if (!Number.isInteger(index) || index < 0 || index >= traceCount) {
    throw new RangeError("Unknown Twitter slice " + index)
  }
  const slices = JSON.parse(readFileSync(new URL("./trace.json", import.meta.url), "utf8"))
  const { keys, blocks } = slices[index]
  const batches = []
  const recent = []
  for (const id of keys) {
    if (!batches.length || batches.at(-1).length === width || recent.at(-1).has(id)) {
      batches.push([])
      recent.push(new Set())
      if (recent.length > 5) {
        recent.shift()
      }
    }
    // The current batch cannot contain this ID yet.
    const heat = recent.filter(batch => batch.has(id)).length
    const size = blocks[id - 1]
    batches.at(-1).push([id, size, 5 + size, 5 + 3 * size, 0, heat])
    recent.at(-1).add(id)
  }
  return { capacity: 48, batches }
}

// Only the explicit rebuild command reads stdin. The benchmark uses the offline fixture.
if (import.meta.main) {
  const prefix = readFileSync(0)
  const digest = createHash("sha256").update(prefix).digest("hex")
  if (digest !== "3eb22aa4a7a7af51bbfaeb0a5436dd5d9c3ae08e47c880ec698c0975cc24bdcb") {
    throw Error("Unexpected cluster 52 prefix SHA-256 " + digest)
  }
  // The pinned byte range ends inside a Zstandard frame. Use only its complete records.
  const raw = zstdDecompressSync(prefix, { finishFlush: constants.ZSTD_e_continue })
  const slices = starts.map(start => {
    const ids = new Map()
    const blocks = []
    const keys = []
    for (let i = start; i < start + requestsPerSlice; i++) {
      // oracleGeneral stores 24-byte records. Skip the timestamp and future-access fields.
      const key = raw.readBigUInt64LE(24 * i + 4)
      const size = Math.ceil(raw.readUInt32LE(24 * i + 12) / blockBytes)
      if (!ids.has(key)) {
        ids.set(key, ids.size + 1)
        blocks.push(size)
      }
      const id = ids.get(key)
      if (!size || size !== blocks[id - 1]) {
        throw Error("Invalid or changing size at source record " + i)
      }
      keys.push(id)
    }
    return { keys, blocks }
  })
  console.log(JSON.stringify(slices))
}
