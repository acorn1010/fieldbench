/** Fill capacities at each merge in a maximum spanning forest. */
function solve(n, edges, pairs) {
  const sets = Array.from({length:n}, (_,i) => [i])
  const table = new Uint16Array(n*n)
  const label = Array.from({length:n}, (_,i) => i)
  edges.sort((a,b) => b[2] - a[2])
  for (let k = 0; k < edges.length; k++) {
    const [u,v,w] = edges[k]
    let x = label[u]
    let y = label[v]
    if (x === y) {
      continue
    }
    if (sets[x].length < sets[y].length) {
      [x,y] = [y,x]
    }
    const left = sets[x]
    const right = sets[y]
    const old = left.length
    for (const j of right) {
      const base = n*j
      for (let i = 0; i < old; i++) {
        table[base + left[i]] = w
        if (MODE === 1) {
          table[n*left[i]+j] = w
        }
      }
      label[j] = x
      left.push(j)
    }
  }
  return pairs.map(([i,j]) => table[i*n+j] || table[j*n+i])
}
