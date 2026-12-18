/** Sweep in several directions and reverse segments with crossed roads. */
function solve(points, limit, fee, fair) {
  const dist = points.map(([a,b]) => points.map(([c,d]) => Math.round(Math.hypot(a-c,b-d))))
  const order = points.map(([x,y],i) => [Math.atan2(y,x),i]).slice(1).sort((a,b) => a[0]-b[0]).map(n => n[1])
  let best = Infinity
  let result = []
  if (MODE === 2) {
    order.reverse()
  }
  for (let shift = 0; shift < 16; shift++) {
    const groups = []
    let load = limit
    for (const id of order) {
      const units = points[id][2]
      if (load+units > limit) {
        load = 0
        groups.push([])
      }
      groups[groups.length-1].push(id)
      load += units
    }
    const lens = groups.map(path => {
      let changed = true
      while (changed) {
        changed = false
        for (let i = 0; i < path.length; i++) {
          for (let j = i+1; j < path.length; j++) {
            const a = path[i-1] || 0
            const b = path[i]
            const c = path[j]
            const d = path[j+1] || 0
            if (dist[a][b]+dist[c][d] > dist[a][c]+dist[b][d]) {
              path.splice(i, j-i+1, ...path.slice(i,j+1).reverse())
              changed = true
            }
          }
        }
      }
      return path.reduce((v,k,i) => v+dist[path[i-1] || 0][k],dist[path[path.length-1]][0])
    })
    const value = fee*groups.length + fair*Math.max(...lens) + lens.reduce((x,y)=>x+y)
    if (value < best) {
      best = value
      result = groups
    }
    order.push(order.shift())
  }
  return result
}
