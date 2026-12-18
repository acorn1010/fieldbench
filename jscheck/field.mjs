/** Evaluate a single program on sealed inputs. Only the host checks answers and reads the timer. */
import { existsSync, readFileSync } from "node:fs"
import { createRequire } from "node:module"
import { pathToFileURL } from "node:url"
import { isDeepStrictEqual } from "node:util"
import { getQuickJS } from "quickjs-emscripten"
import { syntax } from "./syntax.mjs"
import { structure } from "./structure.mjs"

const engine = await getQuickJS()
const windows = process.platform === "win32"
const require = createRequire(import.meta.url)
const counter = windows ? require("../runs/tools/cycles/cycles.node") : null
const clock = !windows && existsSync(new URL("../runs/tools/thread.node", import.meta.url))
  ? require("../runs/tools/thread.node")
  : null
const meter = windows ? "cycles" : clock ? "thread-ns" : "elapsed-ns"
const watchdogMs = 15000
const maxOutput = 262144
const maxSaves = 8

// Linux studies use separate units and cannot be combined with cycle results.
function now() {
  if (windows) {
    return counter.cycles()
  }
  return clock ? clock.nanoseconds() : Number(process.hrtime.bigint())
}

function parse(value) {
  if (typeof value !== "string" || value.length > maxOutput) {
    return null
  }
  function valid(x, depth) {
    return Number.isSafeInteger(x) || (depth < 3 && Array.isArray(x) && x.every((y) => valid(y, depth + 1)))
  }
  try {
    const plan = JSON.parse(value)
    return Array.isArray(plan) && valid(plan, 0) ? plan : null
  } catch {
    return null
  }
}

function source(code) {
  return [
    '"use strict"',
    "globalThis.Date = undefined",
    "globalThis.Atomics = undefined",
    "Math.random = undefined",
    "Function.prototype.constructor = undefined",
    "globalThis.Function = undefined",
    "globalThis.eval = undefined",
    ";(function (text) {",
    "const stringify = JSON.stringify",
    "const args = JSON.parse(text)",
    "return stringify((function () {",
    code,
    ";return solve",
    "})()(...args))",
    "})",
  ].join("\n")
}

function register(vm, name, callback) {
  const fn = vm.newFunction(name, callback)
  try {
    vm.setProp(vm.global, name, fn)
  } finally {
    fn.dispose()
  }
}

/** Measure the call in a fresh context, including input decoding, solver initialization and output encoding. */
export function attempt(code, args, budget, plans = true) {
  if (!Number.isSafeInteger(budget) || budget < 1) {
    throw new RangeError("Missing work limit")
  }
  const vm = engine.newContext()
  const runtime = vm.runtime
  let used = 0
  let saved = null
  let saves = 0
  let deadline = performance.now() + watchdogMs
  let watchdog = false
  try {
    runtime.setMemoryLimit(48 * 1024 * 1024)
    runtime.setMaxStackSize(1024 * 1024)
    runtime.setInterruptHandler(() => {
      used++
      watchdog ||= performance.now() > deadline
      return used > budget || watchdog
    })
    register(vm, "workLeft", () => vm.newNumber(Math.max(0, budget - used)))
    if (plans) {
      register(vm, "sendPlan", (value) => {
        if (saves < maxSaves && used <= budget) {
          saves++
          saved = value && vm.typeof(value) === "string" ? parse(vm.getString(value)) : null
        }
      })
      vm.unwrapResult(
        vm.evalCode(
          [
            "globalThis.submit=((send,encode)=>{",
            "let count=0",
            "return plan=>{if(++count<=8){send(encode(plan))}}",
            "})(sendPlan,JSON.stringify)",
            "delete globalThis.sendPlan",
          ].join("\n"),
        ),
      ).dispose()
    }
    const fn = vm.evalCode(source(code), "solver.js", { type: "global" })
    if (fn.error) {
      fn.error.dispose()
      if (watchdog) {
        throw new Error("Compile watchdog")
      }
      return { error: "compile", used }
    }
    const input = vm.newString(JSON.stringify(args))
    used = 0
    deadline = performance.now() + watchdogMs
    const start = now()
    const out = vm.callFunction(fn.value, vm.undefined, input)
    const ticks = now() - start
    try {
      if (watchdog || performance.now() > deadline) {
        throw new Error("Watchdog reached. Check machine and rerun without changing program.")
      }
      const detail = { used, ticks, saves }
      if (used > budget) {
        return saved ? { ...detail, stopped: true, plan: saved } : { ...detail, stopped: true, error: "budget" }
      }
      if (out.error) {
        return { ...detail, error: "exception" }
      }
      const plan = vm.typeof(out.value) === "string" ? parse(vm.getString(out.value)) : null
      return plan ? { ...detail, plan } : { ...detail, error: "format" }
    } finally {
      ;(out.error || out.value).dispose()
      input.dispose()
      fn.value.dispose()
    }
  } finally {
    vm.dispose()
  }
}

/** Validate all warmups and repeats. Rotate who runs first so both programs see the same inputs. */
export function run({ code, cases, answers, budget, speed = false, starter, rounds = 0, offset = 0 }) {
  const valid = typeof code === "string" && Buffer.byteLength(code) <= 65536 && syntax(code)
  const trials = []
  let stats = null
  if (valid) {
    try {
      stats = structure(code)
    } catch {
      // A metrics failure must not discard a valid answer.
    }
  }
  const results = cases.map((args, i) => {
    const result = valid ? attempt(code, args, budget, !speed) : { error: "syntax", used: 0 }
    if (speed && !result.error && !isDeepStrictEqual(result.plan, answers[i])) {
      result.error = "incorrect"
      result.index = answers[i].findIndex((v, j) => v !== result.plan[j])
    }
    return result
  })
  if (speed && rounds && !results.some((r) => r.error)) {
    const programs = [starter, code]
    for (let round = -1; round < rounds; round++) {
      const costs = [0, 0]
      for (let i = 0; i < cases.length; i++) {
        const first = (round + i + offset) & 1
        for (const k of [first, 1 - first]) {
          const row = attempt(programs[k], cases[i], budget, false)
          if (row.error || row.ticks <= 0 || !isDeepStrictEqual(row.plan, answers[i])) {
            throw new Error("Invalid or inconsistent paired timing")
          }
          costs[k] += row.ticks
        }
      }
      if (round >= 0) {
        trials.push(costs)
      }
    }
  }
  return { results, trials, stats, meter, version: process.version }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const job = JSON.parse(readFileSync(0, "utf8"))
  if (job.speed && windows && counter.pin(job.processor) !== job.processor) {
    throw new Error("Measurement thread was not pinned")
  }
  process.stdout.write(JSON.stringify(run(job)))
}
