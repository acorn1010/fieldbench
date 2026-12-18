/** Save tasks that take longer to run than to store. Use the input priority order. */
function solve(tasks, workers, percent) {
  return tasks.map(([cost,write], i) => [i, Number(cost > write)])
}
