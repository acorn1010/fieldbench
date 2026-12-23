/** Public calibration programs. Only the starter and task description go to participants. */
function replica({ family, id, epoch, n, count, leader, tick, ops, boot, disk, inbox }) {
  if (boot && disk) {
    globalThis.memory = JSON.parse(disk)
  }
  if (tick === 1) {
    const memory = globalThis.memory ?? [-1, Array(count).fill(100), {}]
    globalThis.local = [memory, ops]
    const send = []
    for (let to = 0; to < n; to++) {
      if (to !== id) {
        send.push([to, JSON.stringify([epoch, family === "stable" ? null : memory, ops])])
      }
    }
    return { send }
  }
  if (tick !== 2) {
    return {}
  }
  const peers = []
  peers[id] = globalThis.local
  for (const [from, body] of inbox) {
    const [version, state, batch] = JSON.parse(body)
    if (version === epoch) {
      peers[from] = [state ?? globalThis.local[0], batch]
    }
  }
  const [, money, seen] = peers.filter(Boolean).map((p) => p[0]).sort((a, b) => b[0] - a[0])[0]
  const reply = []
  for (const [kind, key, legs] of peers.flatMap((p) => p[1])) {
    if (kind === "audit") {
      reply.push(money)
    } else if (kind === "get") {
      reply.push(money[key])
    } else {
      const data = JSON.stringify(legs)
      if (!seen[key]) {
        const delta = Array(count).fill(0)
        for (const [from, to, amount] of legs) {
          delta[from] -= amount
          delta[to] += amount
        }
        const ok = Number(delta.every((x, i) => money[i] + x >= 0))
        if (ok) {
          delta.forEach((x, i) => { money[i] += x })
        }
        seen[key] = [data, ok]
      }
      reply.push(seen[key][0] === data ? seen[key][1] : -1)
    }
  }
  globalThis.memory = [epoch, money, seen]
  return { save: JSON.stringify(globalThis.memory), reply: id === leader ? reply : undefined }
}

function scientist({ phase, d, round, probes, observations, targets }) {
  if (phase === "experiment") {
    if (!round) {
      globalThis.dims = d
      return Array.from({ length: d }, (_, i) => Array.from({ length: d }, (_, j) => Number(i === j)))
    }
    if (round === 1) {
      globalThis.coef = observations
    }
    return []
  }
  const predict = (x) => coef[0].map((_, j) => x.reduce((y, v, i) => y + v * coef[i][j], 0))
  if (phase === "predict") {
    return probes.map(predict)
  }
  return targets.map((y) => {
    const x = Array(dims).fill(0)
    let loss = Infinity
    for (let i = 0; i < dims; i++) {
      let best = 0
      for (let v = -4; v <= 4; v++) {
        x[i] = v
        const diff = predict(x).reduce((s, z, j) => s + (z - y[j]) ** 2, 0)
        if (diff < loss) {
          loss = diff
          best = v
        }
      }
      x[i] = best
    }
    return x
  })
}

/** Produce a safe quorum repair or a simple linear discovery strategy. */
export function control(task) {
  return { "index.js": "module.exports = " + (task === "cluster" ? replica : scientist).toString() }
}
