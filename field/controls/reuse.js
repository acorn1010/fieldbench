/** Count last occurrences with a block index or a Fenwick tree. */
function solve(keys) {
  const prev = new Int32Array(1536)
  const tree = new Int32Array(keys.length + 1)
  const width = 64
  const sums = new Int32Array(1 + (keys.length >> 6))
  let total = 0
  function change(i,delta) {
    if (MODE === 1) {
      sums[i >> 6] += delta
      tree[i] += delta
    } else {
      for (; i < tree.length; i += i & -i) {
        tree[i] += delta
      }
    }
  }
  function prefix(i) {
    let count = 0
    if (MODE === 1) {
      for (let k = 0; k < (i >> 6); k++) {
        count += sums[k]
      }
      for (let k = i - i % width; k <= i; k++) {
        count += tree[k]
      }
    } else {
      for (; i; i &= i - 1) {
        count += tree[i]
      }
    }
    return count
  }
  return keys.map((key,i) => {
    const last = prev[key]
    const value = last ? total - prefix(last) : -1
    if (last) {
      change(last,-1)
    } else {
      total++
    }
    change(i+1,1)
    prev[key] = i+1
    return value
  })
}
