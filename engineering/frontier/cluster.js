// Replace this local reader with your replicated ledger.
module.exports = function step({ id, leader, count, tick, ops, inbox, boot, disk }) {
  if (tick === 1 && id === leader && ops[0]?.[0] === "audit") {
    return { reply: [Array(count).fill(100)] }
  }
  return {}
}
