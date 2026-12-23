/** Freeze the study before authoring. Seal all entries before revealing any private scores. */
import { createHash, randomBytes } from "node:crypto"
import { readFileSync, existsSync, lstatSync } from "node:fs"
import { join } from "node:path"
import { compete, ledgerReliability, suites } from "./frontier/index.mjs"
import { challenge } from "./ladder.mjs"
import { draw, tasks } from "./scenarios.mjs"
import { starter, readTree, evaluate } from "./judge.mjs"

const sizes = [128, 512, 2048]
const copies = 2
const names = Object.keys(tasks)
const assignments = (mode) => mode === "frontier" ? Object.keys(suites) : names
const digest = (obj) => createHash("sha256").update(JSON.stringify(obj)).digest("hex")

function protocol() {
  const inputs = [
    "package-lock.json",
    ...["index.mjs", "cluster.mjs", "lab.mjs", "rules.md", "cluster.md", "lab.md", "cluster.js", "lab.js"]
      .map((file) => "frontier/" + file),
    "judge.mjs",
    "meter.mjs",
    "ladder.mjs",
    "briefs/ladder/scoring.md",
    ...names.map((name) => "briefs/ladder/" + name + ".md"),
    "scenarios.mjs",
    "study.mjs",
    "bench.mjs",
    ...names.map((name) => "briefs/" + name + ".md"),
  ]
  return digest([
    process.version,
    sizes,
    copies,
    inputs.map((file) => readFileSync(new URL(file, import.meta.url), "utf8")),
    names.map(starter),
  ])
}

function checkRoster(models, rounds) {
  if (
    !Number.isInteger(rounds) ||
    rounds < 1 ||
    rounds > 100 ||
    !models.length ||
    new Set(models).size !== models.length ||
    !models.every((m) => /^[a-z][a-z0-9-]{0,39}$/.test(m))
  ) {
    throw Error("Use 1 to 100 rounds and unique lowercase model names")
  }
}

/** Only the commitment and roster go to the contestants. */
export function plan(models, rounds, mode = "pilot") {
  if (!["pilot", "ladder", "frontier"].includes(mode)) {
    throw Error("Unknown engineering study mode")
  }
  checkRoster(models, rounds)
  const body = { models, rounds, mode, seed: randomBytes(32).toString("hex"), protocol: protocol() }
  return { ...body, commitment: digest(body) }
}

/** Refuse to compare results from a different engine, starter or draw. */
export function validate(study) {
  const { commitment, ...body } = study
  checkRoster(body.models, body.rounds)
  if (digest(body) !== commitment || body.protocol !== protocol()) {
    throw Error("Study commitment or protocol mismatch")
  }
}

function* slots({ models, rounds, mode }) {
  for (const task of assignments(mode)) {
    for (let round = 1; round <= rounds; round++) {
      for (const model of models) {
        yield { task, round, model, path: [model, round, task].join("/") }
      }
    }
  }
}

/** A deliberate absence needs an explicit marker so a typo cannot erase a result. */
export function seal(study, root) {
  validate(study)
  const entries = {}
  for (const { path } of slots(study)) {
    const [model, round] = path.split("/")
    for (const parent of [root, join(root, model), join(root, model, round)]) {
      if (!existsSync(parent) || !lstatSync(parent).isDirectory()) {
        throw Error("Expected one tree or .missing marker for " + path)
      }
    }
    const dir = join(root, path)
    const missing = dir + ".missing"
    if (existsSync(dir) === existsSync(missing)) {
      throw Error("Expected one tree or .missing marker for " + path)
    }
    entries[path] = existsSync(missing) ? null : readTree(dir)
  }
  const body = { study, entries }
  return { ...body, seal: digest(body) }
}

function aggregate(results, mode) {
  const names = assignments(mode)
  // Average independent attempts first, then give each assignment equal weight.
  const tasks = Object.fromEntries(
    names.map((name) => {
      const rows = results.filter((r) => r.task === name)
      return [name, rows.reduce((sum, r) => sum + r.score, 0) / rows.length]
    }),
  )
  const score = Math.expm1(Object.values(tasks).reduce((sum, x) => sum + Math.log1p(x), 0) / names.length)
  const startupCost = results.some((r) => r.missing)
    ? null
    : results.reduce((sum, r) => sum + r.startupCost, 0) / results.length
  const metrics = mode === "frontier" ? { ledgerReliability: ledgerReliability(results) } : {}
  return { score, ...metrics, startupCost, tasks, results }
}

/** Return measurements only. The private seed and source trees stay in the archive. */
export async function grade(archive) {
  validate(archive.study)
  return evaluateArchive(archive)
}

/** Reuse only the frozen five-round pilot. Normal grading still requires the original protocol. */
export async function rescoreFrontier(archive) {
  if (archive.seal !== "a044d2f5bc7b5015031e1f2cbbd1750b52ad80bbcb606aec912cbef79133ee18") {
    throw Error("Expected the original frontier pilot archive")
  }
  return evaluateArchive(archive)
}

/** Only the original pilot can cross the meter change. Pin its inputs and generator. */
export async function rescorePilot(archive) {
  const scenario = readFileSync(new URL("./scenarios.mjs", import.meta.url))
  if (
    archive.seal !== "7261759b73ccf442ed8db859763f619dba9ac87901f8ca2a5808731bb7d0bde1" ||
    createHash("sha256").update(scenario).digest("hex") !==
      "18a0de904ed3a4ad3cd2e9ed79fca8bba7a9d26dd1bb6a74a18805fda780951c" ||
    sizes.join(",") !== "128,512,2048" || copies !== 2
  ) {
    throw Error("Pilot archive or generator mismatch")
  }
  return evaluateArchive(archive)
}

async function evaluateArchive(archive) {
  const { seal: hash, ...body } = archive
  const { study, entries } = body
  if (digest(body) !== hash) {
    throw Error("Entry seal mismatch")
  }
  const report = {
    mode: study.mode ?? "pilot",
    commitment: study.commitment,
    seal: hash,
    rounds: study.rounds,
    meterProtocol: protocol(),
  }
  if (study.mode === "frontier") {
    report.frontierVersion = 2
  }
  for (const split of ["primary", "repeat"]) {
    const all = Object.fromEntries(study.models.map((m) => [m, []]))
    let traces, previous
    for (const { task, model, round, path } of slots(study)) {
      if ((study.mode ?? "pilot") === "pilot" && task !== previous) {
        traces = draw(task, study.seed, split, sizes, copies)
        previous = task
      }
      const files = entries[path]
      let result = { score: 0, missing: true }
      if (files !== null) {
        if (study.mode === "frontier") {
          result = await compete(task, files, study.seed, split)
        } else if (study.mode === "ladder") {
          result = await challenge(task, files, study.seed, split)
        } else {
          result = await evaluate(task, files, traces)
        }
      }
      all[model].push({ round, task, source: digest(files), ...result })
    }
    report[split] = Object.fromEntries(study.models.map((m) => [m, aggregate(all[m], study.mode)]))
  }
  return report
}
