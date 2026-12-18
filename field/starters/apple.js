/** Buy efficient producers first. Then balance upgrades on a single cheap line. */
function solve(yieldPerLine, cost, turns, early) {
  const power = cost.map(row => row.map(() => 0n))
  const count = cost.map(row => row.map(() => 1n))
  const line = cost[1].indexOf(Math.min(...cost[1]))
  const moves = []
  let apples = 1n
  for (let t = 0; t < turns; t++) {
    let move = -1
    let best = 0
    for (let i = 0; i < 10; i++) {
      const price = BigInt(cost[0][i]) * (power[0][i]+1n)
      const rate = yieldPerLine[i]/Number(price)
      if (price <= apples && rate > best && t < 48) {
        best = rate
        move = [0,i]
      }
    }
    if (t >= 48) {
      let fewest = turns
      for (let k = 0; k < 4; k++) {
        const p = power[k][line]
        if (BigInt(cost[k][line])*(p+1n) <= apples && p < fewest && (k || p < 32 || power[1][line])) {
          move = [k,line]
          fewest = p
        }
      }
    }
    moves.push(move)
    if (move !== -1) {
      const [k,i] = move
      power[k][i]++
      apples -= BigInt(cost[k][i])*power[k][i]
    }
    for (let i = 0; i < 10; i++) {
      apples += count[0][i]*power[0][i]*BigInt(yieldPerLine[i])
      for (let k = 1; k < 4; k++) {
        count[k-1][i] += count[k][i]*power[k][i]
      }
    }
  }
  return moves
}
