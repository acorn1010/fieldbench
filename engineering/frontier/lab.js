// Replace the zero predictor with a controller that learns from the instrument.
let inputs, outputs
module.exports = function lab({ phase, d, m, observations, probes, targets }) {
  if (phase === "experiment") {
    inputs = d
    outputs = m
    return []
  }
  if (phase === "predict") {
    return probes.map(() => Array(outputs).fill(0))
  }
  return targets.map(() => Array(inputs).fill(0))
}
