/** Use per-row lists or process several endpoints with one packed range check. */
function solve(trips, rects) {
  const rows = Array.from({length:50}, () => [])
  const cost = []
  const from = []
  const to = []
  for (const [r,c,s,d] of trips) {
    const i = cost.length
    rows[r].push([c,i])
    rows[s].push([d,i])
    cost.push(Math.abs(r-s)+Math.abs(c-d))
    from.push((r << 8) + c)
    to.push((s << 8) + d)
  }
  const seen = new Uint16Array(cost.length)
  return rects.map(([a,b,c,d], q) => {
    let sum = 0
    if (MODE === 1) {
      for (let r = a; r <= c; r++) {
        const row = rows[r]
        for (let i = 0; i < row.length; i++) {
          const pos = row[i][0]
          const k = row[i][1]
          if (b <= pos && pos <= d && seen[k] !== q+1) {
            seen[k] = q+1
            sum += cost[k]
          }
        }
      }
    } else {
      const lo = (a << 8)+b
      const hi = (c << 8)+d
      for (let k = 0; k < cost.length; k++) {
        const x = from[k]
        const y = to[k]
        if (!(((x-lo) | (hi-x)) & 0x8080) || !(((y-lo) | (hi-y)) & 0x8080)) {
          sum += cost[k]
        }
      }
    }
    return sum
  })
}
