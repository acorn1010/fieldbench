/** Connect one long trip by a horizontal run followed by a vertical run. */
function solve(cash, people, turns, early) {
  let best = 0
  let plan = []
  for (const [a,b,x,y] of people) {
    const d = Math.abs(a-x) + Math.abs(b-y)
    const cost = 10000 + 100*(d-1)
    const gain = d*(turns-d) - cost + (early ? d*(early-d)-cost : 0)
    if (cost > cash || gain <= best) {
      continue
    }
    best = gain
    plan = [[0,a,b]]
    const dx = Math.sign(x-a)
    const dy = Math.sign(y-b)
    for (let c = b+dy; c !== y; c += dy) {
      plan.push([1,a,c])
    }
    if (dx && dy) {
      const corner = dy > 0 ? (dx > 0 ? 3 : 4) : (dx > 0 ? 6 : 5)
      plan.push([corner,a,y])
    }
    for (let r = a+dx; r !== x; r += dx) {
      plan.push([2,r,y])
    }
    plan.push([0,x,y])
  }
  return plan
}
