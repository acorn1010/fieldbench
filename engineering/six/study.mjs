/** Lock inputs before authoring and freeze every program before either draw. */
import { createHash, randomBytes } from "node:crypto"
import { existsSync, lstatSync, readFileSync } from "node:fs"
import { join } from "node:path"
import { readTree, starter } from "../judge.mjs"
import { families } from "../ladder.mjs"
import { tracks, runGrid } from "./runner.mjs"

const hash = (x) => createHash("sha256").update(JSON.stringify(x)).digest("hex")
const text = (name) => readFileSync(new URL(name, import.meta.url), "utf8")

/** Build the participant view. Never distribute controls, private tests or generator notes. */
export function checkout(task) {
  if (!Object.hasOwn(tracks, task)) {
    throw Error("Unknown task")
  }
  const rules = text("./rules.md")
  if (task === "cache") {
    return { "TASK.md": text("./cache.md") + rules, "index.js": "module.exports = () => []\n" }
  }
  if (Object.hasOwn(families, task)) {
    const files = starter(task)
    if (task === "lookup" || task === "pages") {
      files.LICENSE = text("../node_modules/mingo/LICENSE")
    }
    return { ...files, "TASK.md": text("../briefs/ladder/" + task + ".md") + rules }
  }
  const brief = text("../frontier/" + task + ".md").replace(/Ledger reliability is .*\n/, "")
  const transfer = text("./transfer.md").split("## Host notes")[0]
  return { "index.js": text("../frontier/" + task + ".js"), "TASK.md": brief + "\nOne world per family and level uses the rules above. The other uses the changes below. Practice uses only the original rules.\n\n" + transfer + rules }
}

function protocol(tasks) {
  const paths = ["study.mjs", "cli.mjs", "score.mjs", "runner.mjs", "cache.mjs", "transfer.mjs",
    "../frontier/index.mjs", "../frontier/lab.mjs", "../frontier/cluster.mjs",
    "../judge.mjs", "../meter.mjs", "../ladder.mjs", "../package-lock.json"]
  return hash([process.version, paths.map(text), tasks.map(checkout)])
}

function check({ models, rounds, depth, tasks }) {
  if (!models.length || new Set(models).size !== models.length ||
      models.some((name) => typeof name !== "string" || !/^[a-z][a-z0-9-]{0,39}$/.test(name)) ||
      !tasks.length || new Set(tasks).size !== tasks.length || tasks.some((t) => !Object.hasOwn(tracks, t)) ||
      !Number.isInteger(rounds) || rounds < 1 || rounds > 100 || !Number.isSafeInteger(depth) || depth < 1) {
    throw Error("Invalid model roster, rounds, depth or tasks")
  }
}

/** A study's depth is fixed in advance. A later study can extend it for every model. */
export function plan(models, rounds, depth, tasks = Object.keys(tracks)) {
  const body = { models, rounds, depth, tasks, seed: randomBytes(32).toString("hex") }
  check(body)
  body.protocol = protocol(tasks)
  return { ...body, commitment: hash(body) }
}

function validate({ commitment, ...body }) {
  check(body)
  if (hash(body) !== commitment || protocol(body.tasks) !== body.protocol) {
    throw Error("Study commitment changed")
  }
}

function* slots({ tasks, rounds, models }) {
  for (const task of tasks) {
    for (let round = 1; round <= rounds; round++) {
      for (const model of models) {
        yield { model, round, task, slot: [model, round, task].join("/") }
      }
    }
  }
}

/** Require a real directory or an explicit absence for every slot. */
export function seal(study, root) {
  validate(study)
  const entries = {}
  for (const { slot, model, round } of slots(study)) {
    const path = join(root, slot)
    const missing = path + ".missing"
    if (![root, join(root, model), join(root, model, String(round))].every((dir) => lstatSync(dir).isDirectory()) ||
        existsSync(path) === existsSync(missing) || (existsSync(missing) && !lstatSync(missing).isFile())) {
      throw Error("Expected one entry or .missing marker for " + slot)
    }
    entries[slot] = existsSync(path) ? readTree(path) : null
  }
  return { study, entries, seal: hash([study, entries]) }
}

/** Return both draws with measurements, never the programs or private seed. */
export async function grade({ study, entries, seal }) {
  validate(study)
  if (hash([study, entries]) !== seal) {
    throw Error("Invalid archive seal")
  }
  const { seed, ...metadata } = study
  const results = []
  for (const split of ["primary", "repeat"]) {
    for (const { model, round, task, slot } of slots(study)) {
      const files = entries[slot]
      const result = await runGrid(task, files, seed, split, study.depth)
      results.push({ split, model, round, task, source: files ? hash(files) : null, ...result })
    }
  }
  return { ...metadata, seal, results }
}
