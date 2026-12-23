/** The original client sends positional fields. */
module.exports = function decode([account, id, at, units]) {
  return { account, id, at, units }
}
