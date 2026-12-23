/** Generate one trace at a time. Only the host sees the seed and the expected replies. */
import { createHash } from "node:crypto"

function random(key) {
  let state = createHash("sha256").update(JSON.stringify(key)).digest().readUInt32LE()
  return (n) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return Math.floor((n * state) / 4294967296)
  }
}

// An intentionally simple nested join checks the indexed implementation.
function lookup(family, n, rand) {
  const arrays = family === "arrays" || family === "mixed"
  const pipeline = family === "pipeline" || family === "mixed"
  const count = Math.ceil(Math.sqrt(n))
  const key = () => {
    const k = rand(count * 3)
    return k === 0 ? null : k % 3 ? k : String(k)
  }
  function record(id) {
    const a = key()
    const val = arrays && rand(3) ? [a, key(), a] : a
    return { id, meta: rand(18) ? { code: val } : {}, price: rand(100) }
  }
  const requests = Array.from({ length: count }, (_, i) => record(i))
  const stock = Array.from({ length: n - count }, (_, i) => record(i))
  const cutoff = 30 + rand(35)
  const spec = { from: stock, localField: "meta.code", foreignField: "meta.code", as: "offers" }
  if (pipeline) {
    spec.pipeline = [{ $match: { price: { $gte: cutoff } } }, { $sort: { price: -1 } }, { $limit: 3 }]
  }
  const keys = (x) => [x.meta.code ?? null].flat()
  const expected = requests.map((req) => {
    let offers = stock.filter((s) => keys(req).some((v) => keys(s).includes(v)))
    if (pipeline) {
      offers = offers
        .filter((s) => s.price >= cutoff)
        .sort((a, b) => b.price - a.price)
        .slice(0, 3)
    }
    return { ...req, offers }
  })
  return [{ input: { requests, spec }, expected }]
}

function pages(family, n, rand) {
  const rows = Array.from({ length: n }, (_, id) => ({
    id,
    team: rand(5),
    stats: { rank: rand(11) },
    fee: rand(7) - 3,
  }))
  // Otherwise a stable two-key sort passes even if it ignores the final id.
  for (let i = rows.length - 1; i > 0; i--) {
    const j = rand(i + 1)
    ;[rows[i], rows[j]] = [rows[j], rows[i]]
  }
  const sign = rand(2) ? 1 : -1
  const feeFirst = rand(2)
  const sort = feeFirst
    ? { fee: sign, "stats.rank": -sign, id: 1 }
    : { "stats.rank": sign, fee: -sign, id: 1 }
  const tuple = (r) => (feeFirst ? [r.fee, r.stats.rank, r.id] : [r.stats.rank, r.fee, r.id])
  const cmp = (a, b) => sign * (a[0] - b[0]) || sign * (b[1] - a[1]) || a[2] - b[2]
  const team = rand(5)
  const filtered = rows.filter((r) => r.team !== team).sort((a, b) => cmp(tuple(a), tuple(b)))
  const calls = []
  const expected = []
  for (let i = 0; i < 5; i++) {
    const channel = family === "both" ? (i % 2 ? "pipeline" : "cursor") : family
    const offset = i === 0 ? 0 : i === 4 ? filtered.length : rand(filtered.length)
    const limit = 3 + rand(17)
    const after = offset ? tuple(filtered[offset - 1]) : null
    if (i === 2 && after) {
      after[2] += 0.5
    }
    const criteria = { team: { $ne: team } }
    calls.push({ channel, criteria, sort, after, limit, offset })
    expected.push(filtered.slice(offset, offset + limit))
  }
  return [{ input: { rows, calls }, expected }]
}

// The reference keeps the full accepted history and recomputes the rolling sum.
function billing(family, n, rand) {
  const commands = [],
    decoded = [],
    expected = [],
    history = [],
    plans = new Map(),
    receipts = new Map()
  const pace = 2 + rand(4)
  const accounts = Array.from({ length: 4 + rand(6) }, (_, i) => "tenant/" + (i * 11 + rand(10)))
  for (let i = 0; i < n; i++) {
    const now = 600 + Math.floor(i / pace)
    const account = accounts[rand(accounts.length)]
    if (family === "plans" || family === "storm") {
      if (i % 19 === 0) {
        const plan = { account, at: now, rate: 1 + rand(9), cap: 105 + rand(200) }
        if (!plans.has(account)) {
          plans.set(account, [])
        }
        plans.get(account).push(plan)
        commands.push({ plan })
        expected.push(null)
        continue
      }
    }
    const retry = (family === "retry" || family === "storm") && history.length && rand(3) === 0
    const event = retry
      ? history[rand(history.length)]
      : {
          account,
          id: "e" + (family === "legacy" ? i : Math.floor(i / 2)),
          at: now - (family === "storm" ? [0, 1, 60, 300, 301][rand(5)] : 0),
          units: 1 + rand(20),
        }
    if (!retry) {
      history.push(event)
    }
    const wire = family === "legacy" || rand(2) ? [event.account, event.id, event.at, event.units] : event
    commands.push({ now, wire })
    decoded.push(event)
    const key = JSON.stringify([event.account, event.id])
    if (!receipts.has(key)) {
      const list = plans.get(event.account) ?? []
      const rate = list.findLast((p) => p.at <= event.at)?.rate ?? 2
      const cap = list.at(-1)?.cap ?? 200
      let used = 0
      for (const value of receipts.values()) {
        if (value.account === event.account && value.now > now - 60) {
          used += value.units
        }
      }
      const status = now - event.at > 300 ? "late" : used + event.units > cap + 10 ? "quota" : "ok"
      const units = status === "ok" ? event.units : 0
      receipts.set(key, { account: event.account, now, units, reply: [status, units * rate, used + units] })
    }
    expected.push(receipts.get(key).reply)
  }
  return [{ input: commands, expected: [decoded, expected] }]
}

// Each block becomes a different VM. Later blocks can only see the returned snapshot.
function journal(family, n, rand) {
  const steps = [],
    log = []
  const blocks = family === "session" ? 1 : 4
  const prefix = "r" + rand(1000) + "/"
  const keys = Array.from({ length: Math.ceil(Math.sqrt(n)) }, (_, i) => prefix + (i * 7 + 1))
  for (let block = 0; block < blocks; block++) {
    const input = [],
      expected = []
    for (let i = (block * n) / blocks; i < ((block + 1) * n) / blocks; i++) {
      const k = keys[rand(keys.length)]
      const prior = log.findLast((x) => x.key === k)
      const mutating = family === "expiry" || family === "replicas"
      const stale = family === "replicas" && prior && rand(3) === 0
      const rev = stale ? Math.max(1, prior.rev - rand(2)) : i + 1
      const value = mutating && !rand(5) ? null : i % 17 === 0 ? 0 : rand(1000000)
      const until = mutating && rand(2) ? i + 1 + rand(14) : null
      const write = { key: k, rev, value, until }
      if (!prior || rev > prior.rev) {
        log.push(write)
      }
      const read = i % 4 ? keys[rand(keys.length)] : k
      const x = log.findLast((item) => item.key === read)
      input.push({ now: i, write, read })
      expected.push(!x ? [0, null] : [x.rev, x.until !== null && x.until <= i ? null : x.value])
    }
    // A final sweep checks all keys, including tombstones that never get another read.
    for (const read of keys) {
      const now = ((block + 1) * n) / blocks
      input.push({ now, read })
      const x = log.findLast((item) => item.key === read)
      expected.push(!x ? [0, null] : [x.rev, x.until !== null && x.until <= now ? null : x.value])
    }
    steps.push({ input, expected })
  }
  const last = steps.at(-1)
  steps.push({
    probe: true,
    input: last.input.slice(-keys.length),
    expected: last.expected.slice(-keys.length),
  })
  return steps
}

/** Four equally weighted incident families per assignment. */
export const tasks = {
  lookup: { families: ["scalar", "arrays", "pipeline", "mixed"], generate: lookup },
  pages: { families: ["legacy", "cursor", "pipeline", "both"], generate: pages },
  billing: { families: ["legacy", "retry", "plans", "storm"], generate: billing },
  journal: { families: ["session", "reload", "expiry", "replicas"], generate: journal },
}

/** Each case has its own stream so increasing the scale cannot shift earlier cases. */
export function draw(name, seed, split, sizes, copies) {
  const result = []
  for (const family of tasks[name].families) {
    for (const size of sizes) {
      for (let i = 0; i < copies; i++) {
        const rng = random([name, seed, split, family, size, i])
        result.push({ family, size, steps: tasks[name].generate(family, size, rng) })
      }
    }
  }
  return result
}
