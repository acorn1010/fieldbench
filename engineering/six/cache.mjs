/** Online cache placement. Only the host owns the objects, dirty flags and cost ledger. */
import { openGuest } from "../judge.mjs"

/** Group worlds by the traffic pattern that dominates the trace. */
export const cacheFamilies = ["catalog", "scans", "sessions", "updates"]

/** Generate complete traces before running a policy so its decisions cannot affect demand. */
export function cache(family, level, rand, heldout = false) {
  const pressure = Math.min(level, 7)
  const ticks = 32 + 4 * pressure
  const width = 6 + Math.floor(pressure / 2)
  const capacity = 64 - 3 * pressure + rand(8)
  const sizes = [1, 1, 2, 2, 3, 4, 6, 9, 14, 22]
  // Shuffle opaque keys so their magnitude and order say nothing about future use.
  const ids = Array.from({ length: ticks * width + 80 }, (_, i) => i + 1)
  for (let i = ids.length - 1; i > 0; i--) {
    const j = rand(i + 1)
    const tmp = ids[i]
    ids[i] = ids[j]
    ids[j] = tmp
  }
  function object() {
    const size = sizes[rand(sizes.length)]
    const latency = [5, 10, 25, 50][rand(4)]
    return [ids.pop(), size, latency + size, latency + 3 * size]
  }
  const shared = Array.from({ length: 12 + pressure }, object)
  const regions = Array.from({ length: 3 }, () => Array.from({ length: 12 + pressure }, object))
  let region = rand(regions.length)
  let switchAt = 0
  let scanUntil = 0
  let localShare = 0
  const history = []
  const batches = []
  for (let tick = 0; tick < ticks; tick++) {
    if (tick === switchAt) {
      region = (region + 1 + rand(2)) % regions.length
      const duration = family === "sessions" ? 4 : 10
      switchAt += duration + rand(duration) - (heldout ? 2 : 0)
      localShare = (family === "sessions" ? 80 : 20) + rand(15)
      if (heldout && rand(3) === 0) {
        localShare = 100 - localShare
      }
    }
    if (family === "scans" && tick >= scanUntil && rand(6) === 0) {
      scanUntil = tick + 2 + rand(heldout ? 5 : 3)
    }
    const batch = []
    const used = new Set()
    const coldShare = tick < scanUntil ? 85 : (heldout ? 20 : 12)
    for (let i = 0; i < width; i++) {
      let item
      if (rand(100) < coldShare) {
        item = object()
      } else {
        const pool = rand(100) < localShare ? regions[region] : shared
        let rank = Math.min(rand(pool.length), rand(pool.length), rand(pool.length))
        while (used.has(pool[rank][0])) {
          rank = (rank + 1) % pool.length
        }
        item = pool[rank]
      }
      const id = item[0]
      used.add(id)
      // Telemetry is an imperfect rolling count. Older or missing samples are more common in scoring.
      const lag = heldout ? 1 + rand(5) : 1
      let heat = 0
      for (let age = lag; age < lag + 4; age++) {
        if (history[tick - age]?.has(id)) {
          heat++
        }
      }
      const write = Number(rand(100) < (family === "updates" ? 75 : 15))
      batch.push([...item, write, rand(100) < (heldout ? 30 : 5) ? null : heat])
    }
    batches.push(batch)
    history.push(used)
  }
  return { capacity, batches }
}

/** Bill reads on arrival, then charge each dirty object once when it leaves residency. */
export async function runCache({ capacity, batches }, source, row) {
  row.quality = 0
  const guest = await openGuest(source, row)
  if (guest.error) {
    return guest.error
  }
  try {
    const resident = new Map()
    let requests = 0, hits = 0, readCost = 0, writeCost = 0, uncachedCost = 0
    for (const [tick, batch] of batches.entries()) {
      const { answer, error } = guest.call({ tick, capacity, requests: batch })
      if (error || !Array.isArray(answer)) {
        return error ?? "selection"
      }
      for (const [id, size, read, write, dirty] of batch) {
        requests++
        uncachedCost += read + dirty * write
        const old = resident.get(id)
        if (old) {
          hits++
        } else {
          readCost += read
        }
        resident.set(id, { size, pending: dirty ? write : old?.pending ?? 0 })
      }
      const keep = new Set()
      let used = 0
      for (const id of answer) {
        if (!Number.isSafeInteger(id)) {
          return "selection"
        }
        if (keep.has(id)) {
          return "duplicate"
        }
        const item = resident.get(id)
        if (!item) {
          return "unknown"
        }
        used += item.size
        if (used > capacity) {
          return "capacity"
        }
        keep.add(id)
      }
      for (const [id, item] of resident) {
        if (!keep.has(id)) {
          writeCost += item.pending
          resident.delete(id)
        }
      }
    }
    let flushCost = 0
    for (const item of resident.values()) {
      flushCost += item.pending
    }
    writeCost += flushCost
    const ioCost = readCost + writeCost
    Object.assign(row, {
      requests, hits, readCost, writeCost, flushCost, ioCost, uncachedCost,
      quality: 1 - ioCost / uncachedCost,
    })
    return null
  } finally {
    guest.close()
  }
}

function policy(tuned) {
  const resident = new Map()
  return function decide({ tick, capacity, requests }) {
    for (const [id, size, read, write, dirty, heat] of requests) {
      const old = resident.get(id)
      resident.delete(id)
      const value = (read + (dirty || old?.dirty ? write / 2 : 0)) * (1 + (heat ?? 0))
      resident.set(id, { id, size, tick, dirty: dirty || old?.dirty, value: value / size })
    }
    const candidates = Array.from(resident.values()).reverse()
    if (tuned) {
      const priority = (item) => item.value / (1 + tick - item.tick)
      candidates.sort((a, b) => priority(b) - priority(a))
    }
    const keep = []
    for (const { id, size } of candidates) {
      if (size <= capacity) {
        keep.push(id)
        capacity -= size
      } else {
        resident.delete(id)
      }
    }
    return keep
  }
}

/** Compare recency-first packing with an age-discounted estimate of savings per block. */
export function cacheControl(tuned) {
  return { "index.js": "module.exports = (" + policy.toString() + ")(" + Boolean(tuned) + ")" }
}
