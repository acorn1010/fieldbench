/** Run from engineering with Node 24. See README.md for the private operator workflow. */
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from "node:fs"
import { dirname, join } from "node:path"
import { compete, ledgerReliability, suites } from "./frontier/index.mjs"
import { challenge, incident, families } from "./ladder.mjs"
import { reference } from "./ladder-controls.mjs"
import { draw, tasks } from "./scenarios.mjs"
import { starter, readTree, evaluate } from "./judge.mjs"
import { repair } from "./controls.mjs"
import { plan, seal, grade, rescorePilot, rescoreFrontier } from "./study.mjs"

const [verb, arg, dir, ...rest] = process.argv.slice(2)
const read = (file) => JSON.parse(readFileSync(file, "utf8"))
const write = (file, value) => writeFileSync(file, JSON.stringify(value) + "\n", { flag: "wx", mode: 0o600 })
const print = (value) => console.log(JSON.stringify(value, null, 2))

function checkout(ladder) {
  const files = starter(arg)
  mkdirSync(dir)
  for (const [name, source] of Object.entries(files)) {
    const file = join(dir, name)
    mkdirSync(dirname(file), { recursive: true })
    writeFileSync(file, source, { flag: "wx" })
  }
  if (arg === "pages" || arg === "lookup") {
    copyFileSync(new URL("node_modules/mingo/LICENSE", import.meta.url), join(dir, "LICENSE"))
  }
  const path = ladder ? "briefs/ladder/" : "briefs/"
  const brief = readFileSync(new URL(path + arg + ".md", import.meta.url), "utf8")
  const scoring = ladder ? "\n" + readFileSync(new URL(path + "scoring.md", import.meta.url), "utf8") : ""
  writeFileSync(join(dir, "TASK.md"), brief + scoring, { flag: "wx" })
  const examples = ladder
    ? families[arg].map((family) => incident(arg, family, "examples", "public", 0)[0])
    : draw(arg, "examples", "public", [64], 1)
  write(join(dir, "examples.json"), examples)
}

async function calibrate() {
  const report = {}
  for (const name of Object.keys(tasks)) {
    const files = starter(name)
    const traces = draw(name, "calibration", "public", arg === "stress" ? [4096] : [128, 512, 2048], 1)
    report[name] = {}
    for (const [key, tree] of Object.entries({
      starter: files,
      simple: repair(name, files, false),
      tuned: repair(name, files),
    })) {
      const result = await evaluate(name, tree, traces)
      report[name][key] = result
      if (key !== "starter" && result.correct !== traces.length) {
        throw Error(
          "Calibration repair failed " +
            name +
            "/" +
            key +
            JSON.stringify(result.rows.filter((r) => r.error)),
        )
      }
    }
  }
  print(report)
}

switch (verb) {
  case "checkout-frontier": {
    if (!Object.hasOwn(suites, arg)) {
      throw Error("Use cluster or lab")
    }
    const file = (name) => readFileSync(new URL("frontier/" + name, import.meta.url), "utf8")
    mkdirSync(dir)
    writeFileSync(join(dir, "index.js"), file(arg + ".js"))
    writeFileSync(join(dir, "TASK.md"), file(arg + ".md") + "\n" + file("rules.md"))
    break
  }
  case "practice-frontier": {
    const attempt = await compete(arg, readTree(dir), "practice", "public")
    if (arg === "cluster") {
      attempt.ledgerReliability = ledgerReliability([{ task: arg, ...attempt }])
    }
    print(attempt)
    break
  }
  case "checkout-ladder":
  case "checkout":
    checkout(verb === "checkout-ladder")
    break
  case "practice-ladder":
    print(await challenge(arg, readTree(dir), "practice", "public"))
    break
  case "calibrate-ladder":
    for (const task of Object.keys(tasks)) {
      const result = await challenge(task, reference(task), "calibration", "public")
      const levels = Object.values(result.families).flatMap((family) => family.levels)
      if (levels.some((level) => level.correct !== 2)) {
        throw Error("Incorrect calibration on " + task)
      }
      print({ task, score: result.score, traces: 2 * levels.length })
    }
    break
  case "practice":
    print(await evaluate(arg, readTree(dir), draw(arg, "practice", "public", [128, 512], 1)))
    break
  case "calibrate":
    await calibrate()
    break
  case "lock-frontier":
  case "lock-ladder":
  case "lock": {
    const study = plan(rest, Number(dir), verb.split("-")[1] ?? "pilot")
    write(arg, study)
    print({ mode: study.mode, commitment: study.commitment, models: study.models, rounds: study.rounds })
    break
  }
  case "seal": {
    const archive = seal(read(arg), dir)
    write(rest[0], archive)
    print({ seal: archive.seal })
    break
  }
  case "grade":
    write(dir, await grade(read(arg)))
    break
  case "rescore-frontier":
    write(dir, await rescoreFrontier(read(arg)))
    break
  case "rescore":
    write(dir, await rescorePilot(read(arg)))
    break
  default:
    throw Error("Unknown command. See engineering/README.md.")
}
