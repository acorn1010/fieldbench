/** Sweep around the depot and close a route just before it exceeds capacity. */
function solve(points, limit, fee, fair) {
  const order = points.map(([x,y], id) => [id, Math.atan2(y,x)]).slice(1)
  order.sort((a,b) => a[1] - b[1])
  const tours = []
  let load = 0
  for (const [id] of order) {
    const demand = points[id][2]
    if (!load || load + demand > limit) {
      tours.push([])
      load = 0
    }
    tours[tours.length - 1].push(id)
    load += demand
  }
  return tours
}
