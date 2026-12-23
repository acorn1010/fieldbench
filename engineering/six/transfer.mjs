/** Edition six reuses the frontier guest protocols with new host-side laws and workloads. */
import { createHash } from "node:crypto"
import { suites } from "../frontier/index.mjs"

/** Draw a complete paired world before opening any guest. Each split has its own random stream. */
export function drawTransfer(task, family, seed, split, level, copy) {
  if (!Object.hasOwn(suites, task) || !suites[task].includes(family)) {
    throw Error("Unknown transfer task or family")
  }
  const key = JSON.stringify(["transfer-6", task, family, seed, split, level, copy])
  let block = Buffer.alloc(0), offset = 0, counter = 0
  function rand(n) {
    if (offset === block.length) {
      block = createHash("shake256", { outputLength: 4096 }).update(key + counter++).digest()
      offset = 0
    }
    const word = block.readUInt32LE(offset)
    offset += 4
    return Math.floor(word * n / 2 ** 32)
  }
  return task === "cluster" ? ledger(family, level, rand) : instrument(family, level, rand)
}

function instrument(family, level, rand) {
  const d = 5 + 2 * Math.min(level, 20)
  const m = 3 + Math.min(level, 15)
  const weight = () => (1 + rand(5)) * (rand(2) ? 1 : -1)
  const vector = () => Array.from({ length: d }, () => rand(9) - 4)
  const laws = Array.from({ length: m }, () => ({
    bias: 3 * weight(),
    terms: Array.from({ length: d }, () => ({
      slope: weight(),
      square: family === "switches" ? weight() : 0,
      magnitude: family === "switches" || family === "cascade" ? weight() : 0,
      distance: family === "coupled" || family === "cascade" ? weight() : 0,
      product: family === "cascade" ? weight() : 0,
    })),
  }))
  function read(x) {
    return laws.map(({ bias, terms }) => terms.reduce((total, term, i) => {
      const a = x[i], b = x[(i + 1) % d]
      return total + term.slope * a + term.square * a * a + term.magnitude * Math.abs(a) +
        term.distance * Math.abs(a - b) + term.product * a * b
    }, bias))
  }
  const probes = Array.from({ length: 32 }, vector)
  const targets = Array.from({ length: 12 }, () => read(vector()))
  return { family: "unknown", d, m, budget: 6 * d, read, probes, targets }
}

// Evaluate net changes only after all legs. Even a rejected first attempt owns its key.
function serialLedger(count) {
  const balance = Array(count).fill(100)
  const receipts = new Map()
  return ([kind, id, legs]) => {
    if (kind === "audit") {
      return balance.slice()
    }
    if (kind === "get") {
      return balance[id]
    }
    const ordered = JSON.stringify(legs)
    const prior = receipts.get(id)
    if (prior) {
      return ordered === prior.ordered ? prior.ok : -1
    }
    const delta = new Map()
    for (const [a, b, amount] of legs) {
      delta.set(a, (delta.get(a) ?? 0) - amount)
      delta.set(b, (delta.get(b) ?? 0) + amount)
    }
    const ok = Number([...delta].every(([id, change]) => balance[id] + change >= 0))
    if (ok) {
      for (const [id, change] of delta) {
        balance[id] += change
      }
    }
    receipts.set(id, { ordered, ok })
    return ok
  }
}

function ledger(family, level, rand) {
  const n = 3 + 2 * Math.min(2, Math.floor(level / 2))
  const epochs = 5 + Math.min(level, 7)
  const width = 4 * 2 ** Math.min(level, 4) + 8 * Math.max(0, Math.min(level, 12) - 4)
  const count = 2 * width
  const nodes = Array.from({ length: n }, (_, i) => i)
  const storm = family === "storm"
  const crashes = storm || family === "churn"
  const apply = serialLedger(count)
  const pick = (items) => items[rand(items.length)]
  function sample(size) {
    const pool = nodes.slice()
    return Array.from({ length: size }, () => pool.splice(rand(pool.length), 1)[0])
  }

  // One short and one wide key can share the same low 32 bits. Neither acts as a sequence number.
  const history = []
  const base = 1 + rand(10000)
  function request() {
    const account = () => storm && rand(3) ? rand(4) : rand(count)
    const action = rand(10)
    if (action < 2) {
      return ["get", account()]
    }
    if (history.length && action < 5) {
      const prior = rand(2) ? pick(history) : history.at(-1)
      const copy = structuredClone(prior)
      const legs = copy[2]
      if (action === 2) {
        if (legs.length > 1 && rand(2)) {
          legs.reverse()
        } else {
          legs.push([0, 0, 1])
        }
      } else if (action === 3 && rand(2)) {
        const leg = pick(legs)
        const index = rand(3)
        leg[index] = index === 2 ? leg[index] + 1 : (leg[index] + 1) % count
      }
      return copy
    }
    const i = history.length
    const key = base + Math.floor(i / 2) * 37 + (i % 2 ? 0 : 2 ** 32)
    const a = account(), b = (a + 1 + rand(count - 1)) % count
    const amount = 1 + rand(160)
    // Include payments that exceed any possible balance until the return leg clears.
    const gross = count * 100 + amount
    const legs = action === 5 ? [[a, b, gross], [b, a, gross - 1]] :
      action === 6 ? [[a, b, gross]] :
      Array.from({ length: 1 + rand(3 + Math.min(5, level)) }, () => [account(), account(), 1 + rand(120)])
    const payment = ["pay", key, legs]
    history.push(payment)
    return payment
  }

  const waves = []
  for (let epoch = 0; epoch <= epochs; epoch++) {
    const active = family === "stable" ? nodes : sample((n + 1) / 2)
    const leader = pick(active)
    const batches = nodes.map(() => [])
    if (epoch === epochs) {
      batches[leader].push(["audit"])
    } else {
      const busy = pick(active)
      for (let i = 0; i < width; i++) {
        batches[rand(3) ? pick(active) : busy].push(request())
      }
    }
    // Simultaneous loss or late duplicates into the leader stress the unreliable first tick.
    const burst = pick([0, 5, null])
    waves.push({
      active, leader, batches, expected: batches.flat().map(apply),
      reboot: crashes ? storm || epoch === epochs ? nodes : sample(1 + rand(n)) : [],
      cut: crashes ? rand(2) ? leader : pick(active) : -1,
      noise: nodes.map(() => nodes.map((to) => to === leader && burst !== null ? burst : rand(6))),
    })
  }
  return { family, n, count, waves, units: width * epochs }
}
