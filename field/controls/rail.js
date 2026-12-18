/** Try many single lines and score the commuters near each pair of stations. */
function solve(cash, people, turns, early) {
  let best = 0
  let result = []
  const offsets = []
  for (let x = -2; x <= 2; x++) {
    for (let y = -2; y <= 2; y++) {
      if (Math.abs(x)+Math.abs(y) <= 2) {
        offsets.push([x,y])
      }
    }
  }
  function cells(a,b) {
    const options = []
    for (const [x,y] of offsets) {
      if (a+x >= 0 && a+x < 50 && b+y >= 0 && b+y < 50) {
        options.push((a+x)*50+b+y)
      }
    }
    return options
  }
  const income = new Map()
  for (const [a,b,x,y] of people) {
    const fare = Math.abs(a-x)+Math.abs(b-y)
    const near = cells(x,y)
    for (const p of cells(a,b)) {
      for (const q of near) {
        const key = Math.min(p,q)*2500 + Math.max(p,q)
        income.set(key,(income.get(key)||0)+fare)
      }
    }
  }
  for (const [key,rate] of income) {
    const u = Math.floor(key/2500)
    const v = key%2500
    const a = Math.floor(u/50)
    const b = u%50
    const x = Math.floor(v/50)
    const y = v%50
    const d = x-a+Math.abs(b-y)
    const cost = 10000+100*(d-1)
    const net = (turns-d)*rate-cost + (early ? (early-d)*rate-cost : 0)
    const value = net/(MODE === 1 ? 1 : d+20)
    if (cost <= cash && value > best) {
      best = value
      result = [[0,a,b]]
      const dy = Math.sign(y-b)
      for (let c = b+dy; c !== y; c += dy) {
        result.push([1,a,c])
      }
      if (x !== a && y !== b) {
        result.push([dy > 0 ? 3 : 6,a,y])
      }
      for (let r = a+1; r < x; r++) {
        result.push([2,r,y])
      }
      result.push([0,x,y])
    }
  }
  return result
}
