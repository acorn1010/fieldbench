/** Generate a synthetic laboratory. The laws stay on the host even during interactive experiments. */
import { openGuest } from "../judge.mjs"

/** Each sensor combines several hidden effects on a signed integer grid. */
export function lab(family, level, rand) {
  const d = 5 + Math.min(20, level * 2)
  const m = 3 + Math.min(6, level)
  const vector = () => Array.from({ length: d }, () => rand(9) - 4)
  const weight = () => (rand(2) ? 1 : -1) * (1 + rand(5))
  const sensors = Array.from({ length: m }, () => {
    const linear = Array.from({ length: d }, weight)
    const effects = Array.from({ length: Math.ceil(d / 2) }, () => {
      const a = rand(d), b = (a + 1 + rand(d - 1)) % d
      return { a, b, w: weight(), t: rand(7) - 3 }
    })
    return (x) => {
      let y = linear.reduce((s, w, i) => s + w * x[i], 0)
      for (const { a, b, w, t } of effects) {
        if (family === "coupled") {
          y += w * x[a] * x[b]
        } else if (family === "switches") {
          y += w * Math.max(0, x[a] + x[b] - t)
        } else if (family === "cascade") {
          y += w * Math.max(-8, Math.min(8, x[a] * x[b] + Math.trunc(y / 8) - t))
        }
      }
      return y
    }
  })
  const read = (x) => sensors.map((f) => f(x))
  const probes = Array.from({ length: 32 }, vector)
  const targets = Array.from({ length: 12 }, () => read(vector()))
  return { d, m, family, budget: 6 * d, read, probes, targets }
}

function grid(rows, d) {
  return Array.isArray(rows) && rows.every((x) =>
    Array.isArray(x) && x.length === d && x.every((v) => Number.isInteger(v) && Math.abs(v) <= 4))
}

// One shared denominator per test prevents near-zero readings from dominating.
function skill(answers, truth) {
  let error = 0, energy = 0, exact = 0
  for (const [i, target] of truth.entries()) {
    let hit = true
    for (const [j, value] of target.entries()) {
      const delta = answers[i][j] - value
      error += delta ** 2
      energy += value ** 2
      hit &&= delta === 0
    }
    exact += Number(hit)
  }
  return 0.8 * Math.max(0, 1 - Math.sqrt(error / Math.max(1, energy))) + 0.2 * exact / truth.length
}

/** Freeze predictions before revealing design targets. No test labels return to the guest. */
export async function runLab(trace, source, row) {
  const { family, d, m, budget, read, probes, targets } = trace
  const guest = await openGuest(source, row)
  if (guest.error) {
    return guest.error
  }
  try {
    let observations = []
    for (let round = 0; round < 4; round++) {
      const { answer, error } = guest.call({
        phase: "experiment", family, d, m, round, remaining: budget - row.experiments, observations,
      })
      if (error || !grid(answer, d) || answer.length + row.experiments > budget) {
        return error ?? "experiment"
      }
      row.experiments += answer.length
      observations = answer.map(read)
    }
    const prediction = guest.call({ phase: "predict", observations, probes })
    const y = prediction.answer
    if (prediction.error || !Array.isArray(y) || y.length !== probes.length ||
        !y.every((v) => Array.isArray(v) && v.length === m && v.every((x) => Number.isFinite(x) && Math.abs(x) <= 1e6))) {
      return prediction.error ?? "prediction"
    }
    const design = guest.call({ phase: "design", targets })
    if (design.error || !grid(design.answer, d) || design.answer.length !== targets.length) {
      return design.error ?? "design"
    }
    row.prediction = skill(y, probes.map(read))
    row.design = skill(design.answer.map(read), targets)
    row.quality = (row.prediction + row.design) / 2
    return null
  } finally {
    guest.close()
  }
}
