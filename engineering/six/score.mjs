/** Independent levels keep the value of later work intact after an early failure. */
function allowance(task, row) {
  switch (task) {
    case "cluster": return 256
    case "lab": return 128
    case "cache": return row.requests
    case "lookup":
    case "pages": return row.size
    case "billing": return row.size / 12
    case "journal": return row.size / 5
    default: throw Error("Unknown task")
  }
}

/** Compute the credit for a single fresh guest from host counters. */
export function points(task, row) {
  if (row.error !== null) {
    return 0
  }
  const work = row.instructions / 1e6 + row.peakBytes / 65536 + row.bytes / 256 +
    (row.network ?? 0) / 1024 + (row.experiments ?? 0)
  // Increase pressure after the initial eight levels, even when input sizes stop growing.
  const pressure = Math.max(1, row.level - 6)
  return row.quality / (1 + pressure * work / allowance(task, row))
}

/** Give every level equal weight. The study checker enforces its complete coordinate grid. */
export function summarize(task, rows) {
  const seen = new Set()
  const levels = new Map()
  let complete = 0
  for (const row of rows) {
    const key = JSON.stringify([row.family, row.level, row.copy])
    if (seen.has(key)) {
      throw Error("Duplicate world")
    }
    seen.add(key)
    const level = levels.get(row.level) ?? { count: 0, sum: 0 }
    level.count++
    level.sum += points(task, row)
    levels.set(row.level, level)
    if (row.error === null && (task !== "cluster" ||
        row.replies.reduce((a, b) => a + b, 0) === 5 + Math.min(row.level, 7))) {
      complete++
    }
  }
  const byLevel = Array.from(levels.values(), (x) => x.sum / x.count)
  return { score: byLevel.reduce((a, b) => a + b, 0), complete, total: rows.length, byLevel }
}
