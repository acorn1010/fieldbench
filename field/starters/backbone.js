/** Buy the fastest paths, then add detours for every failure that can break one. */
function solve(n, links, clients, penalty) {
  const graph = Array.from({ length: n }, () => [])
  links.forEach(([u, v, price, delay], i) => {
    graph[u].push([v, delay, i])
    graph[v].push([u, delay, i])
  })
  const buy = new Set()

  function connect(skip) {
    const done = new Set()
    const dist = new Array(n).fill(Infinity)
    const parent = []
    dist[0] = 0
    for (;;) {
      let u = -1
      for (let v = 0; v < n; v++) {
        if (!done.has(v) && dist[v] < (u < 0 ? Infinity : dist[u])) {
          u = v
        }
      }
      if (u < 0) {
        break
      }
      done.add(u)
      for (const [v, time, i] of graph[u]) {
        if (i !== skip && dist[u] + time < dist[v]) {
          dist[v] = dist[u] + time
          parent[v] = [u, i]
        }
      }
    }
    for (let v of clients) {
      while (v !== 0) {
        const [u, i] = parent[v]
        buy.add(i)
        v = u
      }
    }
  }

  connect(-1)
  for (const i of Array.from(buy)) {
    connect(i)
  }
  return Array.from(buy)
}
