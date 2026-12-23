/** Increase load and required throughput independently for each incident family. */
import { createHash } from "node:crypto"
import { evaluate } from "./judge.mjs"

/** Each family starts at the same target. One broken contract cannot end a different family. */
export const families = {
  lookup: ["aliases", "popular", "ties", "pipeline"],
  pages: ["deep", "deleted", "shifting", "ties"],
  billing: ["boundary", "refund", "collisions", "storm"],
  journal: ["rollback", "expiry", "replicas", "restart"],
}

function stream(key) {
  let state = createHash("sha256").update(JSON.stringify(key)).digest().readUInt32LE()
  return (n) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0
    return Math.floor(state / 4294967296 * n)
  }
}

// The reference scans matches in original order and executes each stage on its own list.
function lookup(family, n, rand, level) {
  const count = Math.floor(Math.sqrt(n)) * 2
  const code = () => {
    const x = family === "popular" && rand(3) ? 1 : rand(count)
    return x === 0 ? null : rand(3) ? x : String(x)
  }
  function record(id, path) {
    const x = code()
    const keys = family === "aliases" ? [x, x, code(), code(), code(), x] : rand(3) ? [x, x, code()] : x
    const value = rand(10) === 0 ? [] : keys
    return { id, [path]: rand(12) ? { keys: value } : {}, price: rand(family === "ties" ? 4 : 32), age: rand(5) }
  }
  const requests = Array.from({ length: count }, (_, i) => record(i, "order"))
  const stock = Array.from({ length: n - count }, (_, i) => record(i, "item"))
  const pipeline = []
  for (let i = 0; i < (family === "pipeline" ? 2 + Math.min(4, level) : 1); i++) {
    const price = rand(2) ? 1 : -1
    const sort = { $sort: { price, age: -price } }
    const filter = { $match: { price: { $gte: rand(3) } } }
    const skip = { $skip: 1 + rand(2) }
    pipeline.push(...(rand(2) ? [filter, sort, skip] : [sort, skip, filter]))
  }
  pipeline.push({ $limit: 2 + rand(6) })
  const as = rand(2) ? "matches" : "offers"
  const spec = { from: stock, as, localField: "order.keys", foreignField: "item.keys", pipeline }
  const expected = requests.map((request) => {
    const keys = new Set([request.order.keys ?? null].flat())
    let rows = stock.filter((row) => [row.item.keys ?? null].flat().some((k) => keys.has(k)))
    for (const stage of pipeline) {
      if (stage.$match) {
        rows = rows.filter((row) => row.price >= stage.$match.price.$gte)
      } else if (stage.$sort) {
        rows.sort((a, b) => stage.$sort.price * (a.price - b.price) || stage.$sort.age * (a.age - b.age))
      } else if (stage.$skip) {
        rows = rows.slice(stage.$skip)
      } else {
        rows = rows.slice(0, stage.$limit)
      }
    }
    return { ...request, [as]: rows }
  })
  return [{ input: { requests, spec }, expected }]
}

function pages(family, n, rand, level) {
  const rows = Array.from({ length: n }, (_, i) => ({
    id: 3 * i + 1, team: rand(7), stats: { rank: rand(family === "ties" ? 2 : 30) },
    fee: rand(5) - 2, zone: rand(4),
  }))
  for (let i = n - 1; i > 0; i--) {
    const j = rand(i + 1)
    ;[rows[i], rows[j]] = [rows[j], rows[i]]
  }
  const calls = [], expected = []
  const count = 6 + 2 * Math.min(level, 6)
  for (let i = 0; i < count; i++) {
    const channel = ["legacy", "pipeline", "cursor"][i % 3]
    const excluded = family === "shifting" ? rand(7) : 1
    const criteria = { team: { $ne: excluded } }
    const fields = ["stats.rank", "zone", "fee"]
    const order = family === "shifting" ? rand(3) : 0
    const keys = [...fields.slice(order), ...fields.slice(0, order), "id"]
    const sort = Object.fromEntries(keys.map((k) => [k, family === "shifting" && rand(2) ? -1 : 1]))
    const tuple = (row) => keys.map((key) => key === "stats.rank" ? row.stats.rank : row[key])
    function compare(a, b) {
      const index = a.findIndex((x, j) => x !== b[j])
      return index < 0 ? 0 : (a[index] - b[index]) * sort[keys[index]]
    }
    const sorted = rows.filter((r) => r.team !== excluded).sort((a, b) => compare(tuple(a), tuple(b)))
    const offset = family === "deep" ? Math.max(0, sorted.length - rand(20)) : rand(sorted.length + 1)
    const after = offset ? tuple(sorted[offset - 1]) : null
    if (after && family === "deleted") {
      after[3] += 1
    }
    const limit = 1 + rand(22)
    // The new clients must honor the boundary even when their old offset is stale.
    calls.push({ criteria, channel, sort, after, limit, offset: channel === "legacy" ? offset : n + 1 })
    const matches = channel === "legacy" ? sorted.slice(offset) : sorted.filter((r) => !after || compare(tuple(r), after) > 0)
    expected.push(matches.slice(0, limit))
  }
  return [{ input: { rows, calls }, expected }]
}

// Work from the original receipts. A cancellation affects quota but never changes
// the reply delivered to a retry of the original wire message.
function billing(family, n, rand) {
  const input = [], decoded = [], replies = [], plans = [], receipts = []
  const accounts = ["__proto__", "a", "a/b", "tenant/" + rand(1000)]
  let now = 600
  for (let i = 0; i < n; i++) {
    const storm = family === "storm"
    now += family === "boundary" ? [0, 1, 59, 60][rand(4)] : storm ? rand(2) : rand(3)
    const account = accounts[rand(accounts.length)]
    if (i % 13 === 0 || (storm && i % 13 === 1)) {
      const plan = { account, at: now, rate: 1 + rand(8), cap: 30 + rand(200) }
      plans.push(plan)
      input.push({ plan })
      replies.push(null)
      continue
    }
    if (storm && i % 17 === 0) {
      input.push({ now, cancel: { account, id: "missing" } })
      replies.push(0)
      continue
    }
    const prior = receipts[rand(receipts.length)]
    if (prior && (family === "refund" || family === "storm") && rand(4) === 0) {
      const valid = prior.reply[0] === "ok" && !prior.cancelled
      input.push({ now, cancel: { account: prior.account, id: prior.id } })
      replies.push(valid ? -prior.reply[1] : 0)
      prior.cancelled = true
      continue
    }
    const conflict = prior && rand(storm ? 2 : 4) === 0
    const event = {
      account: conflict ? prior.account : account,
      id: conflict ? prior.id : (account === "a" ? "b/" : "") + Math.floor(i / 5),
      at: now - [0, 1, 60, 300, 301][rand(5)], units: 1 + rand(25),
    }
    input.push({ now, wire: rand(2) ? event : Object.values(event) })
    decoded.push(event)
    let receipt = receipts.find((r) => r.account === event.account && r.id === event.id)
    if (!receipt) {
      const active = receipts.filter((r) => !r.cancelled && r.account === account && r.now > now - 60)
      const used = active.reduce((sum, r) => sum + r.units, 0)
      const rate = plans.findLast((p) => p.account === account && p.at <= event.at)?.rate ?? 2
      const cap = plans.findLast((p) => p.account === account)?.cap ?? 200
      const status = now - event.at > 300 ? "late" : used + event.units > cap + 10 ? "quota" : "ok"
      const units = status === "ok" ? event.units : 0
      receipt = { account, id: event.id, now, units, reply: [status, units * rate, used + units] }
      receipts.push(receipt)
    }
    replies.push(receipt.reply)
  }
  return [{ input, expected: [decoded, replies] }]
}

function journal(family, n, rand, level) {
  const log = [], steps = []
  const keys = Array.from({ length: Math.floor(Math.sqrt(n)) }, (_, i) => "region/" + rand(5) + "/" + i)
  const pick = () => keys[rand(keys.length)]
  const blocks = family === "restart" ? 4 + Math.min(8, level) : 3
  function read(key, now, through) {
    const r = log.findLast((row) => row.key === key && row.rev <= through)
    return r ? [r.rev, r.until !== null && r.until <= now ? null : r.value] : [0, null]
  }
  let now = 0
  for (let b = 1; b <= blocks; b++) {
    const input = [], expected = []
    while (now < Math.floor(n * b / blocks)) {
      const key = pick()
      const prev = log.findLast((row) => row.key === key)
      const stale = prev && !rand(family === "replicas" ? 2 : 5)
      const rev = stale ? Math.max(1, prev.rev - rand(3)) : now * 2 + 1
      const until = !rand(3) || family === "expiry" ? now + rand(50) : null
      const write = { key, rev, until, value: rand(6) ? rand(1000) : null }
      if (!stale) {
        log.push(write)
      }
      const target = rand(2) ? key : pick()
      const through = family === "rollback" || rand(2) ? rand(2 * now + 2) : undefined
      input.push({ now, write, read: target, through })
      expected.push(read(target, now, through ?? Infinity))
      now++
    }
    for (const key of keys) {
      input.push({ now, read: key })
      expected.push(read(key, now, Infinity))
    }
    steps.push({ input, expected })
  }
  const last = steps.at(-1)
  steps.push({ probe: true, input: last.input.slice(-keys.length), expected: last.expected.slice(-keys.length) })
  return steps
}

const generators = { lookup, pages, billing, journal }

/** Draw matched pairs without coupling seeds to another program's stopping level. */
export function incident(task, family, seed, split, level) {
  const size = 128 * 2 ** Math.min(level, 5)
  return [0, 1].map((copy) => {
    const rand = stream([seed, split, task, family, level, copy])
    return { family, size, steps: generators[task](family, size, rand, level) }
  })
}

/** Accumulate fractional levels. Continuation weight falls with each missed target. */
export async function climb(run, targetAt = (level) => 0.5 * 2 ** level) {
  const levels = []
  let score = 0, weight = 1
  while (weight >= 0.001) {
    const level = levels.length
    const target = targetAt(level)
    const result = await run(level)
    weight *= Math.min(1, result.score / target)
    score += weight
    levels.push({ target, weight, ...result })
  }
  return { score, levels }
}

/** Give equal weight to each family. Practice uses separate seeds. */
export async function challenge(task, files, seed, split) {
  const results = {}
  for (const family of families[task]) {
    results[family] = await climb((level) => evaluate(task, files, incident(task, family, seed, split, level)))
  }
  const score = Object.values(results).reduce((sum, r) => sum + r.score, 0) / families[task].length
  // Compare startup on a common load even if authors reach different levels.
  const startupCost = Object.values(results).reduce((sum, r) => sum + r.levels[0].startupCost, 0) / families[task].length
  return { score, startupCost, families: results }
}
