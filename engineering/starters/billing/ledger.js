/** Record accepted charges for quota reports. */
exports.create = () => ({ plans: new Map(), charges: [] })

exports.charge = (state, now, event) => {
  const plan = state.plans.get(event.account)
  let used = 0
  for (const row of state.charges) {
    if (row.account === event.account && row.now > now - 60) {
      used += row.units
    }
  }
  if (used + event.units > (plan?.cap ?? 200) + 10) {
    return ["quota", 0, used]
  }
  state.charges.push({ ...event, now })
  return ["ok", event.units * (plan?.rate ?? 2), used + event.units]
}
