/** Try simple pair swaps and re-evaluate all links. */
function improve(side, flows, cells) {
  const n = cells.length
  const load = new Int32Array(2 * n)
  function cost() {
    load.fill(0)
    for (const [u, v, w] of flows) {
      const a = cells[u]
      const b = cells[v]
      const corner = a - a % side + b % side
      for (let k = Math.min(a, corner); k < Math.max(a, corner); k++) {
        load[k] += w
      }
      for (let k = Math.min(corner, b); k < Math.max(corner, b); k += side) {
        load[k + n] += w
      }
    }
    let sum = 0
    for (const x of load) {
      sum += x * (x + 4)
    }
    return sum
  }
  let best = cost()
  let state = 17
  function pick() {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0
    return state % n
  }
  for (let step = 0; step < 2400 && workLeft() > 50; step++) {
    const a = pick()
    const b = MODE === 1 ? pick() : (a + 1 + step % side) % n
    const temp = cells[a]
    cells[a] = cells[b]
    cells[b] = temp
    const trial = cost()
    if (trial < best) {
      best = trial
    } else {
      cells[b] = cells[a]
      cells[a] = temp
    }
  }
  return cells
}
