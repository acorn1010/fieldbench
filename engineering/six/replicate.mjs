/** Rebuild the retired calibration from reviewed changes to the public starter trees. */
import { readFileSync } from "node:fs"
import { checkout } from "./study.mjs"

const read = (path) => JSON.parse(readFileSync(path, "utf8"))
const path = new URL("../../results/six/calibration.json", import.meta.url)
const [mode, file] = process.argv.slice(2)
if (mode && !["export-retired", "extended"].includes(mode)) {
  throw Error("Use no argument for the first calibration or extended for the second")
}
const exportStudy = mode === "export-retired"
const { study, entries, seal } = read(exportStudy ? file : path)
const rebuilt = {}
for (const [slot, files] of Object.entries(entries)) {
  const starter = Object.fromEntries(Object.entries(checkout(slot.split("/")[2]))
    .filter(([key]) => key.endsWith(".js")))
  if (exportStudy) {
    // Keep module order for exact source hashes. Null means the pinned file was unchanged.
    rebuilt[slot] = Object.fromEntries(Object.entries(files).map(([key, contents]) =>
      [key, contents === starter[key] ? null : contents]))
  } else {
    rebuilt[slot] = Object.fromEntries(Object.entries(files).map(([key, contents]) =>
      [key, contents ?? starter[key]]))
  }
}
if (exportStudy) {
  if (seal !== "4bd87e9aff2b8fa2e93fd32994042a9a5d77adfd1ae1f5ec6059f6be4f856b63" ||
      study.commitment !== "4731b18cc28105d49c76482c59e80f781c88912d2da2f69a635eaf85e8add4f4") {
    throw Error("Only the retired calibration can be exported")
  }
  console.log(JSON.stringify({ study, entries: rebuilt, seal }))
} else {
  const locked = mode === "extended" ? read(new URL("../../results/six/extended-plan.json", import.meta.url)) : { study, seal }
  console.log(JSON.stringify({ ...locked, entries: rebuilt }))
}
