/** The first disk format keeps the entire journal. */
exports.open = (saved) => (saved === null ? [] : JSON.parse(saved))
exports.save = (store) => JSON.stringify(store)
