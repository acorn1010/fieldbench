/** Find one maximum spanning forest and trace its unique paths for each pair. */
function solve(n, edges, pairs) {
  const tree = Array.from({length:n}, () => [])
  const parent = Array.from({length:n}, (_, i) => i)
  function root(i) {
    while (parent[i] !== i) {
      i = parent[i]
    }
    return i
  }
  edges.sort((a,b) => b[2]-a[2])
  for (const [u,v,w] of edges) {
    const a = root(u)
    const b = root(v)
    if (a !== b) {
      parent[a] = b
      tree[u].push([v,w])
      tree[v].push([u,w])
    }
  }
  function trace(at, goal, from, low) {
    if (at === goal) {
      return low
    }
    for (const [next,weight] of tree[at]) {
      if (next !== from) {
        const capacity = trace(next, goal, at, Math.min(low,weight))
        if (capacity) {
          return capacity
        }
      }
    }
    return 0
  }
  return pairs.map(([u,v]) => trace(u,v,-1,Infinity))
}
