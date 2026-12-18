/** Dispatch the next operation of each job in turn. */
function solve(jobs, flow) {
  const order = []
  const longest = Math.max(...jobs.map(row => row.length))
  for (let step = 0; step < longest; step++) {
    for (let j = 0; j < jobs.length; j++) {
      if (step < jobs[j].length) {
        order.push(j)
      }
    }
  }
  return order
}
