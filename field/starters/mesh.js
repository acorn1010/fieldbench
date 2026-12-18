/** Put strongly connected neighbors near one another in a breadth-first walk. */
function solve(side, flows) {
  const n = side * side
  const next = Array.from({ length: n }, () => [])
  const weight = new Array(n).fill(0)
  for (const [u, v, demand] of flows) {
    next[u].push([v, demand])
    next[v].push([u, demand])
    weight[u] += demand
    weight[v] += demand
  }
  const roots = weight.map((_, i) => i).sort((a, b) => weight[b] - weight[a])
  const cells = new Array(n).fill(-1)
  let cell = 0
  for (const root of roots) {
    if (cells[root] !== -1) {
      continue
    }
    cells[root] = cell++
    const queue = [root]
    for (const u of queue) {
      next[u].sort((a, b) => b[1] - a[1])
      for (const [v] of next[u]) {
        if (cells[v] === -1) {
          cells[v] = cell++
          queue.push(v)
        }
      }
    }
  }
  return cells
}
