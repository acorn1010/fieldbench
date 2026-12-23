/** Keep the guest allocator independent of the host checkout path.
 * Emscripten reads argv[1] when each guest starts. Its length can affect measured work.
 * Preserve the program-name lengths of the original calibration across installations.
 */
const name = process.argv[2]
if (!["cli", "validate", "compare-ledgers", "replay"].includes(name)) {
  throw Error("Expected cli, validate, compare-ledgers or replay")
}
process.argv.splice(1, 2, "/fieldbench/releases/6/engineering/six/" + name + ".mjs")
await import("./" + name + ".mjs")
