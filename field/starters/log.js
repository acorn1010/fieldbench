/** Keep a fixed page per consecutive range of keys and replace all touched pages. */
function solve(keys, width, slots, updates) {
  const values = new Array(keys).fill(0)
  return updates.map(changes => {
    const pages = new Set()
    for (const k of changes) {
      values[k]++
      pages.add(k - k % width)
    }
    const rows = []
    for (const first of pages) {
      for (let k = first; k < Math.min(keys, first + width); k++) {
        rows.push([k, values[k]])
      }
    }
    return rows
  })
}
