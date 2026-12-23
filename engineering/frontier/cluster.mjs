/** The host owns the serial ledger and fault schedule. Only addressed JSON packets cross node boundaries. */
import { isDeepStrictEqual } from "node:util"
import { openGuest } from "../judge.mjs"

function shuffle(a, rand) {
  for (let i = a.length - 1; i > 0; i--) {
    const j = rand(i + 1)
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  return a
}

// Draw only after the schedule is final. Changing a rejected request must leave
// the original receipt, the fault schedule and every other client request intact.
function conflict(original, count, maxLegs, rand) {
  const legs = structuredClone(original)
  const index = rand(legs.length)
  const leg = legs[index]
  const field = rand(5)
  if (field === 4) {
    // Order matters even when the net transfer is identical.
    const other = legs.findIndex((x) => !isDeepStrictEqual(x, leg))
    if (other >= 0) {
      ;[legs[other], legs[index]] = [leg, legs[other]]
      return legs
    }
  }
  if (field >= 3) {
    if (legs.length === maxLegs || (legs.length > 1 && rand(2))) {
      legs.splice(index, 1)
    } else {
      legs.splice(index, 0, [rand(count), rand(count), 1 + rand(80)])
    }
  } else if (field === 2) {
    leg[2] = 1 + (leg[2] + rand(79)) % 80
  } else {
    leg[field] = (leg[field] + 1 + rand(count - 1)) % count
  }
  return legs
}

/** Generate all client decisions and faults before any participant code runs. */
export function cluster(family, level, rand) {
  const n = 3 + 2 * Math.min(2, Math.floor(level / 2))
  const nodes = Array.from({ length: n }, (_, i) => i)
  const count = 8 * 2 ** Math.min(4, level)
  const balance = Array(count).fill(100)
  const history = []
  const waves = []
  const length = 5 + Math.min(7, level)
  const width = 4 * 2 ** Math.min(4, level)
  const maxLegs = 2 + Math.min(4, level)
  const storm = family === "storm"
  const unreliable = storm || family === "churn"
  for (let epoch = 0; epoch <= length; epoch++) {
    const active = family === "stable" ? nodes : shuffle(nodes.slice(), rand).slice(0, (n + 1) / 2)
    const leader = active[rand(active.length)]
    const batches = nodes.map(() => [])
    const expected = []
    if (epoch === length) {
      batches[leader].push(["audit"])
    } else {
      for (let i = 0; i < width; i++) {
        const owner = active[rand(active.length)]
        const pick = () => storm && rand(2) ? rand(4) : rand(count)
        const a = pick()
        if (i && rand(5) === 0) {
          batches[owner].push(["get", a])
          continue
        }
        if (history.length && rand(storm ? 3 : 6) === 0) {
          const old = history[rand(history.length)]
          const retry = structuredClone(old)
          if (!rand(3)) {
            // Keep the pilot's provisional version. It can arrive first and take effect.
            retry[2][0][2]++
          }
          batches[owner].push(retry)
          continue
        }
        const legs = Array.from({ length: 1 + rand(maxLegs) }, () => [pick(), pick(), 1 + rand(80)])
        const tx = ["pay", history.length + 1, legs]
        history.push(tx)
        batches[owner].push(tx)
      }
    }
    waves.push({
      active, leader, batches, expected,
      reboot: unreliable && epoch === length ? nodes : unreliable ? shuffle(nodes.slice(), rand).slice(0, storm ? n : 1 + rand(n)) : [],
      cut: unreliable ? active[rand(active.length)] : -1,
      noise: nodes.map(() => nodes.map(() => rand(6))),
    })
  }
  // Resolve retries by arrival in the public order, independent of generation order.
  const receipts = new Map()
  for (const { batches, expected } of waves) {
    for (const op of batches.flat()) {
      const [kind, id, legs] = op
      if (kind === "audit") {
        expected.push(balance.slice())
      } else if (kind === "get") {
        expected.push(balance[id])
      } else if (receipts.has(id)) {
        const prior = receipts.get(id)
        if (isDeepStrictEqual(prior.legs, legs)) {
          expected.push(prior.ok)
        } else {
          op[2] = conflict(prior.legs, count, maxLegs, rand)
          expected.push(-1)
        }
      } else {
        const next = balance.slice()
        for (const [a, b, amount] of legs) {
          next[a] -= amount
          next[b] += amount
        }
        const ok = Number(next.every((x) => x >= 0))
        if (ok) {
          balance.splice(0, count, ...next)
        }
        receipts.set(id, { legs, ok })
        expected.push(ok)
      }
    }
  }
  return { family, n, count, waves, units: length * width }
}

const validNode = (x, n) => Number.isInteger(x) && x >= 0 && x < n

/** Only the host can deliver a message, restart a node or accept a client reply. */
export async function runCluster(trace, source, row) {
  const { n, count, waves } = trace
  const vm = Array(n).fill(null)
  const disks = Array(n).fill(null)
  const peaks = Array(n).fill(0)
  const pending = new Map()
  let earned = 0
  row.replies = [0, 0, 0, 0, 0]
  function stop(id) {
    vm[id]?.close()
    vm[id] = null
  }
  try {
    for (const [epoch, wave] of waves.entries()) {
      const { active, leader, batches, expected, reboot, cut, noise } = wave
      for (const id of reboot) {
        stop(id)
      }
      let answered = false
      for (let tick = 0; tick < 5; tick++) {
        if (tick === 1 && cut >= 0) {
          stop(cut)
        }
        const time = epoch * 5 + tick
        const inbox = pending.get(time) ?? []
        pending.delete(time)
        for (const id of active) {
          const boot = !vm[id]
          row.peakBytes = peaks[id]
          if (boot) {
            const guest = await openGuest(source, row)
            if (guest.error) {
              return guest.error
            }
            vm[id] = guest
          }
          const { answer, error } = vm[id].call({
            family: trace.family, n, count, id, epoch, tick, leader, boot, disk: boot ? disks[id] : null,
            ops: tick < 2 ? batches[id] : null, inbox: inbox[id] ?? [],
          })
          peaks[id] = row.peakBytes
          if (error || !answer || typeof answer !== "object" || Array.isArray(answer)) {
            return error ?? "format"
          }
          if (Object.hasOwn(answer, "save")) {
            if (typeof answer.save !== "string") {
              return "snapshot"
            }
            disks[id] = answer.save
            row.bytes += Buffer.byteLength(answer.save)
            if (row.bytes > 2 ** 20) {
              return "storage"
            }
          }
          const send = answer.send ?? []
          if (!Array.isArray(send) || send.length > n * 2) {
            return "packets"
          }
          for (const packet of send) {
            if (!Array.isArray(packet) || packet.length !== 2 || !validNode(packet[0], n) || typeof packet[1] !== "string") {
              return "address"
            }
            const [to, data] = packet
            row.network += 16 + Buffer.byteLength(data)
            if (row.network > 4 * 2 ** 20) {
              return "network"
            }
            if (!active.includes(to)) {
              continue
            }
            const fault = noise[id][to]
            const delays = tick === 0 ? [[], [3], [1, 2], [1], [2], [1, 6]][fault] : [1]
            for (const delay of delays) {
              const messages = pending.get(time + delay) ?? []
              ;(messages[to] ??= []).unshift([id, data])
              pending.set(time + delay, messages)
            }
          }
          if (Object.hasOwn(answer, "reply")) {
            if (id !== leader || answered || !isDeepStrictEqual(answer.reply, expected)) {
              return "wrong"
            }
            answered = true
            if (epoch < waves.length - 1) {
              row.replies[tick]++
              earned += expected.length / (1 + tick / 4)
            }
          }
        }
      }
      if (epoch === waves.length - 1 && !answered) {
        return "missing audit"
      }
    }
    row.quality = earned / trace.units
    return null
  } finally {
    for (let id = 0; id < n; id++) {
      stop(id)
    }
    row.peakBytes = peaks.reduce((a, b) => a + b, 0)
  }
}
