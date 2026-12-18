/** Dispatch among early operations with a preference for longer remaining paths. */
function solve(jobs, flow) {
  const remaining = jobs.map(row => row.reduce((s,op)=>s+op[1],0))
  const step = jobs.map(() => 0)
  const done = step.slice()
  const free = []
  const order = []
  while (true) {
    let best = Infinity
    let chosen = -1
    for (let i = 0; i < jobs.length; i++) {
      if (step[i] === jobs[i].length) {
        continue
      }
      const [m,t] = jobs[i][step[i]]
      const at = Math.max(free[m] || 0, done[i])
      const merit = MODE === 1 ? at + t : at - remaining[i]*0.23 + t*0.3
      if (merit < best) {
        best = merit
        chosen = i
      }
    }
    if (chosen < 0) {
      return order
    }
    order.push(chosen)
    const [m,t] = jobs[chosen][step[chosen]++]
    remaining[chosen] -= t
    free[m] = done[chosen] = Math.max(done[chosen],free[m] || 0) + t
  }
}
