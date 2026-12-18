/** Track most recently used keys first so each index equals a reuse distance. */
function solve(keys) {
  const recent = []
  const out = []
  for (const key of keys) {
    const i = recent.indexOf(key)
    out.push(i)
    if (i >= 0) {
      recent.splice(i, 1)
    }
    recent.unshift(key)
  }
  return out
}
