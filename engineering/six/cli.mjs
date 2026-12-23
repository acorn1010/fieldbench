/** Run the private study workflow from the engineering directory. All output files must be new. */
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { readTree } from "../judge.mjs"
import { runGrid } from "./runner.mjs"
import { plan, checkout, seal, grade } from "./study.mjs"

const [verb, a, b, c, ...rest] = process.argv.slice(2)
const read = (path) => JSON.parse(readFileSync(path, "utf8"))
const write = (path, data) => writeFileSync(path, data, { flag: "wx", mode: 0o600 })
switch (verb) {
  case "checkout": {
    const files = checkout(a)
    mkdirSync(b)
    for (const [name, body] of Object.entries(files)) {
      mkdirSync(dirname(join(b, name)), { recursive: true })
      write(join(b, name), body)
    }
    break
  }
  case "practice": {
    const { rows, ...summary } = await runGrid(a, readTree(b), "public", "practice", 3)
    console.log(JSON.stringify({ ...summary, errors: rows.map((r) => r.error) }))
    break
  }
  case "lock": {
    const study = plan(rest, Number(b), Number(c))
    write(a, JSON.stringify(study))
    console.log(study.commitment)
    break
  }
  case "seal": {
    const archive = seal(read(a), b)
    write(c, JSON.stringify(archive))
    console.log(archive.seal)
    break
  }
  case "grade":
    write(b, JSON.stringify(await grade(read(a))) + "\n")
    break
  default:
    throw Error("Use checkout, practice, lock, seal or grade. See six/README.md")
}
