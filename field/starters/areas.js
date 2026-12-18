/** Sum each trip exactly once even when both endpoints are in the window. */
function solve(trips, rects) {
  const fares = trips.map(([x,y,u,v]) => Math.abs(x-u) + Math.abs(y-v))
  return rects.map(([a,b,c,d]) => {
    let total = 0
    for (let i = 0; i < trips.length; i++) {
      const p = trips[i]
      if ((a <= p[0] && p[0] <= c && b <= p[1] && p[1] <= d) ||
          (a <= p[2] && p[2] <= c && b <= p[3] && p[3] <= d)) {
        total += fares[i]
      }
    }
    return total
  })
}
