/** Populate one public control round for an end-to-end check of a new installation. */
import { mkdirSync, writeFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { reference } from "../ladder-controls.mjs"
import { control } from "../frontier/controls.mjs"
import { cacheControl } from "./cache.mjs"
import { tracks } from "./runner.mjs"

const root = process.argv[2]
mkdirSync(root, { mode: 0o700 })
for (const task of Object.keys(tracks)) {
  const files = task === "cache" ? cacheControl(true) :
    task === "cluster" || task === "lab" ? control(task) : reference(task)
  for (const [name, source] of Object.entries(files)) {
    const target = join(root, "control", "1", task, name)
    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, source, { flag: "wx" })
  }
}
