/** The old primary delivered writes in order. */
exports.put = (store, write) => {
  store.push(write)
}

exports.get = (store, key, now) => {
  const row = store.findLast((item) => item.key === key)
  return row ? [row.rev, row.value] : [0, null]
}
