/** Prioritize the longest remaining compute chain and save expensive work. */
function solve(tasks, workers, percent) {
  const tail = new Array(tasks.length).fill(0)
  for (let i = tasks.length-1; i >= 0; i--) {
    tail[i] += tasks[i][0]
    for (const parent of tasks[i][2]) {
      tail[parent] = Math.max(tail[parent],tail[i])
    }
  }
  const threshold = MODE === 1 ? 2 : 6
  const order = tasks.map(([cost,write],i) => [i,Number(cost >= threshold*write)])
  return order.sort((a,b) => tail[b[0]]-tail[a[0]])
}
