/** Copy forward the sparsest live pages until a compacted write fits. */
function solve(keys, width, slots, updates) {
  const values = new Array(keys).fill(0)
  let live = []
  const counts = values.slice()
  for (const tick of updates) {
    for (const k of tick) {
      counts[k]++
    }
  }
  return updates.map(changes => {
    const batch = new Set(changes)
    for (const k of changes) {
      values[k]++
    }
    live = live.map(page => page.filter(k => !batch.has(k))).filter(page => page.length)
    live.sort((a,b)=>b.length-a.length)
    while (live.length+Math.ceil(batch.size/width) > slots) {
      for (const k of live.pop()) {
        batch.add(k)
      }
    }
    const keys = [...batch]
    if (MODE === 2) {
      keys.sort((x,y) => counts[x]-counts[y])
    }
    for (let i = 0; i < keys.length; i += width) {
      live.push(keys.slice(i,i+width))
    }
    return keys.map(k => [k,values[k]])
  })
}
