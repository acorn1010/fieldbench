/** Ingest a stream and return one receipt per message in arrival order. */
const decode = require("./wire")
const { create, charge } = require("./ledger")

module.exports = (messages) => {
  const state = create()
  return messages.map((message) => {
    if (message.plan) {
      state.plans.set(message.plan.account, message.plan)
      return null
    }
    return charge(state, message.now, decode(message.wire))
  })
}
