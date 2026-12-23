/** An exact ledger control. Every adjacent pair of active majorities shares at least one server. */
const compact = true
let handoff, local, outgoing
module.exports = function step({ family, id, epoch, count, tick, leader, ops, inbox, boot, disk }) {
  if (tick === 0) {
    // The previous leader sent one snapshot to its active set on reliable tick four.
    // An intersecting server can crash before tick one, so persist the incoming snapshot here.
    if (family !== "stable") {
      handoff = inbox[0]?.[1]
    }
    if (handoff && (family === "churn" || family === "storm")) {
      return { save: handoff }
    }
    return {}
  }
  if (tick === 1) {
    const state = boot ? disk : handoff
    handoff = null
    const current = state?.charCodeAt(0) === epoch ? state : ""
    if (leader === id) {
      local = [ops, current]
      return {}
    }
    // The first line is JSON. Remaining characters are the unescaped snapshot.
    return { send: [[leader, JSON.stringify(ops) + "\n" + current]] }
  }
  if (leader !== id) {
    return {}
  }
  if (tick === 4) {
    return { send: outgoing }
  }
  if (tick !== 2) {
    return {}
  }
  const batches = []
  batches[id] = local[0]
  let state = local[1]
  for (const [from, data] of inbox) {
    const end = data.indexOf("\n")
    batches[from] = JSON.parse(data.slice(0, end))
    state ||= data.slice(end + 1)
  }
  // Encode nonnegative integers in base 128. Keep the original order of every transfer.
  function encode(x) {
    let result = ""
    while (x >= 128) {
      result += String.fromCharCode(128 + x % 128)
      x = Math.floor(x / 128)
    }
    return result + String.fromCharCode(x)
  }
  let at = 1
  function read() {
    let x = 0, scale = 1
    while (at < state.length) {
      const part = state.charCodeAt(at++)
      x += scale * (part % 128)
      if (part < 128) {
        return x
      }
      scale *= 128
    }
    throw Error("Invalid snapshot")
  }
  const money = state ? Array.from({ length: count }, read) : Array(count).fill(100)
  const receipts = new Map()
  let log = state.slice(at)
  while (at < state.length) {
    const key = read(), header = read()
    const ok = compact ? header % 2 : header
    const size = compact ? Math.floor(header / 2) : read()
    receipts.set(key, [ok, state.slice(at, at + size)])
    at += size
  }
  outgoing = []
  const reply = []
  for (const [kind, key, legs] of batches.flat()) {
    if (kind === "audit") {
      return { reply: [money] }
    }
    if (kind === "get") {
      reply.push(money[key])
      continue
    }
    let ordered = ""
    for (const [a, b, value] of legs) {
      ordered += encode(a) + encode(b) + encode(value)
    }
    const prior = receipts.get(key)
    if (prior) {
      reply.push(prior[1] === ordered ? prior[0] : -1)
      continue
    }
    for (const [a, b, value] of legs) {
      money[a] -= value
      money[b] += value
    }
    // Only accounts that paid can go negative. Check them after applying all legs.
    const ok = Number(compact ? legs.every(leg => money[leg[0]] >= 0) : money.every(x => x >= 0))
    if (!ok) {
      for (const [a, b, value] of legs) {
        money[a] += value
        money[b] -= value
      }
    }
    receipts.set(key, [ok, ordered])
    const header = compact ? encode(ordered.length * 2 + ok) : encode(ok) + encode(ordered.length)
    log += encode(key) + header + ordered
    reply.push(ok)
  }
  const snapshot = String.fromCharCode(epoch + 1) + money.map(encode).join("") + log
  if (family === "stable") {
    handoff = snapshot
  } else {
    for (const node of Object.keys(batches)) {
      outgoing.push([Number(node), snapshot])
    }
  }
  return { reply }
}
