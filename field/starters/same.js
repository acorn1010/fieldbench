/** Remove the largest group now, then drop tiles and close empty columns. */
function solve(board, turns, bonus) {
  const moves = []
  for (let step = 0; step < turns; step++) {
    const seen = new Set()
    let best = []
    for (let r = 0; r < 15; r++) {
      for (let c = 0; c < 15; c++) {
        const color = board[r][c]
        if (color < 0 || seen.has(r*15+c)) {
          continue
        }
        const group = [[r,c]]
        seen.add(r*15+c)
        for (const [x,y] of group) {
          for (const [u,v] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]]) {
            if (board[u] && board[u][v] === color && !seen.has(u*15+v)) {
              seen.add(u*15+v)
              group.push([u,v])
            }
          }
        }
        if (group.length > best.length) {
          best = group
        }
      }
    }
    if (best.length < 2) {
      break
    }
    moves.push(best[0])
    for (const [r,c] of best) {
      board[r][c] = -1
    }
    const next = board.map(() => new Array(15).fill(-1))
    let dst = 0
    for (let c = 0; c < 15; c++) {
      let write = 14
      for (let r = 14; r >= 0; r--) {
        if (board[r][c] >= 0) {
          next[write--][dst] = board[r][c]
        }
      }
      if (write < 14) {
        dst++
      }
    }
    board = next
  }
  return moves
}
