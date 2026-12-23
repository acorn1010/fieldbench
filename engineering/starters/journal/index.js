/** Resume a replica, apply one block, then prepare for a possible restart. */
const snapshot = require("./snapshot")
const { put, get } = require("./store")

module.exports = (commands, saved) => {
  const store = snapshot.open(saved)
  const replies = commands.map(({ now, write, read }) => {
    if (write) {
      put(store, write)
    }
    return get(store, read, now)
  })
  return [replies, snapshot.save(store)]
}
