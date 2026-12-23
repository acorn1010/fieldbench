/** Run editable CommonJS trees inside QuickJS. Only the host computes costs and checks replies. */
import { readFileSync, readdirSync, lstatSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { join } from "node:path"
import { isDeepStrictEqual } from "node:util"
import { parse } from "acorn"
import { generate } from "astring"
import { newGuest } from "./meter.mjs"
import { tasks } from "./scenarios.mjs"

const maxBytes = 2 ** 20
const maxInterrupts = 4096
const maxHeap = 48 * 1024 * 1024
const maxInstructions = 65536 * 1_000_000

function cost(instructions, peakBytes, bytes) {
  return instructions / 1_000_000 + peakBytes / 65536 + bytes / 256
}

const failureCost = cost(maxInstructions, maxHeap, maxBytes)

/** Load data files without importing contestant code into Node. */
export function readTree(directory) {
  if (!lstatSync(directory).isDirectory()) {
    throw Error("Expected a directory without links")
  }
  const files = Object.create(null)
  let total = 0
  function visit(path, prefix) {
    for (const entry of readdirSync(path, { withFileTypes: true }).sort((a, b) =>
      a.name < b.name ? -1 : a.name > b.name ? 1 : 0,
    )) {
      const file = join(path, entry.name)
      const key = prefix + entry.name
      if (!/^[a-zA-Z0-9_$.-]+$/.test(entry.name) || key.length > 160 || entry.isSymbolicLink()) {
        throw Error("Unexpected file " + key)
      }
      if (entry.isDirectory()) {
        if (entry.name === "node_modules") {
          throw Error("Dependencies are not part of a submission")
        }
        visit(file, key + "/")
      } else if (entry.name.endsWith(".js")) {
        if (
          !entry.isFile() ||
          (total += lstatSync(file).size) > maxBytes ||
          Object.keys(files).length >= 400
        ) {
          throw Error("Invalid submission size or file type")
        }
        files[key] = readFileSync(file, "utf8")
      }
    }
  }
  visit(directory instanceof URL ? fileURLToPath(directory) : directory, "")
  if (!files["index.js"]) {
    throw Error("Missing index.js")
  }
  return files
}

const trees = new Map()

/** Return a new editable copy of the pinned package or service. */
export function starter(name) {
  if (!Object.hasOwn(tasks, name)) {
    throw Error("Unknown task")
  }
  const dir = name === "lookup" || name === "pages" ? "node_modules/mingo/cjs" : "starters/" + name
  if (!trees.has(dir)) {
    trees.set(dir, readTree(new URL("./" + dir + "/", import.meta.url)))
  }
  return { ...trees.get(dir) }
}

// This entire function executes inside the guest. No host require, timers or file handles.
function boot(sources, task) {
  const parse = JSON.parse
  const stringify = JSON.stringify
  const cache = new Map()
  globalThis.Date = class {
    static now() {
      return 0
    }
  }
  Math.random = undefined
  function load(path) {
    const key = [path, path + ".js", path + "/index.js"].find((k) => Object.hasOwn(sources, k))
    if (!key) {
      throw Error("Missing module " + path)
    }
    if (!cache.has(key)) {
      const mod = { exports: {} }
      cache.set(key, mod)
      const require = (ref) => {
        if (!ref.startsWith(".")) {
          throw Error("Relative imports only")
        }
        const parts = key.split("/").slice(0, -1)
        for (const part of ref.split("/")) {
          if (part === "..") {
            parts.pop()
          } else if (part !== ".") {
            parts.push(part)
          }
        }
        return load(parts.join("/"))
      }
      new Function("require", "module", "exports", sources[key])(require, mod, mod.exports)
    }
    return cache.get(key).exports
  }
  const api = load("index.js")
  if (task === "interactive") {
    return (text) => stringify(api(parse(text)))
  }
  if (task === "lookup") {
    load("init/system")
    return (text) => {
      const { requests, spec } = parse(text)
      const { Aggregator } = load("aggregator")
      const split = Math.floor(requests.length / 2)
      const pipeline = [{ $lookup: spec }]
      const front = api.aggregate(requests.slice(0, split), pipeline)
      const back = new Aggregator(pipeline).stream(requests.slice(split)).value()
      return stringify(front.concat(back))
    }
  }
  if (task === "pages") {
    return (text) => {
      const { rows, calls } = parse(text)
      return stringify(
        calls.map(({ channel, criteria, sort, after, limit, offset }, i) => {
          if (channel === "pipeline") {
            const stages = [{ $match: criteria }, { $page: { sort, after, limit } }]
            return i === 1
              ? new (load("aggregator").Aggregator)(stages).run(rows)
              : api.aggregate(rows, stages)
          }
          const cursor = (
            i === 2 ? new (load("query").Query)(criteria).find(rows) : api.find(rows, criteria)
          ).sort(sort)
          if (channel === "legacy") {
            return cursor.skip(offset).limit(limit).all()
          }
          cursor.after(after).limit(limit)
          return cursor.hasNext() ? [cursor.next(), ...cursor.all()] : cursor.all()
        }),
      )
    }
  }
  return (text) => {
    const [input, saved, probe] = parse(text)
    if (probe) {
      const store = load("snapshot").open(saved)
      const { get } = load("store")
      return stringify(input.map(({ read, now }) => get(store, read, now)))
    }
    if (task === "billing") {
      const decode = load("wire")
      const decoded = input.filter((x) => x.wire).map((x) => decode(x.wire))
      return stringify([decoded, api(input)])
    }
    return stringify(api(input, saved))
  }
}

/** Keep node memory local until the host cuts power. Every call shares the trace budget. */
export async function openGuest(source, meter) {
  const { vm, counters } = await newGuest()
  let measuring = false
  function overBudget() {
    return meter.interrupts > maxInterrupts || counters.peak.value > maxHeap ||
      meter.startupInstructions + meter.instructions + (measuring ? Number(counters.instructions.value) : 0) > maxInstructions
  }
  let watchdog = false
  let deadline = performance.now() + 15000
  let active = false
  try {
    vm.runtime.setMemoryLimit(maxHeap)
    vm.runtime.setMaxStackSize(1024 * 1024)
    vm.runtime.setInterruptHandler(() => {
      watchdog ||= performance.now() > deadline
      meter.interrupts++
      return overBudget() || watchdog
    })
    const factory = vm.evalCode(source)
    if (factory.error || overBudget()) {
      ;(factory.error ?? factory.value).dispose()
      return { error: overBudget() ? "budget" : "load" }
    }
    const baseline = counters.live.value
    counters.peak.value = baseline
    counters.instructions.value = 0n
    measuring = true
    const fn = vm.callFunction(factory.value, vm.undefined)
    measuring = false
    meter.starts++
    meter.startupInstructions += Number(counters.instructions.value)
    meter.startupPeakBytes = Math.max(meter.startupPeakBytes, counters.peak.value - baseline)
    factory.value.dispose()
    if (fn.error || overBudget()) {
      ;(fn.error ?? fn.value).dispose()
      return { error: overBudget() ? "budget" : "load" }
    }

    // The program sees input only here. Count live state retained from startup,
    // excluding temporary compiler allocations and the host-supplied input string.
    active = true
    return {
      call(input) {
        deadline = performance.now() + 15000
        const retained = Math.max(0, counters.live.value - baseline)
        const arg = vm.newString(JSON.stringify(input))
        const ready = counters.live.value
        counters.peak.value = ready
        counters.instructions.value = 0n
        measuring = true
        const result = vm.callFunction(fn.value, vm.undefined, arg)
        measuring = false
        meter.instructions += Number(counters.instructions.value)
        meter.peakBytes = Math.max(meter.peakBytes, retained + counters.peak.value - ready)
        try {
          if (result.error || overBudget() || vm.typeof(result.value) !== "string") {
            return { error: overBudget() ? "budget" : "exception" }
          }
          const raw = vm.getString(result.value)
          if (raw.length <= maxBytes) {
            try {
              return { answer: JSON.parse(raw) }
            } catch {
              return { error: "malformed" }
            }
          }
          return { error: "output" }
        } finally {
          ;(result.error ?? result.value).dispose()
          arg.dispose()
          checkClock()
        }
      },
      close() {
        fn.value.dispose()
        dispose()
      },
    }
  } finally {
    if (!active) {
      dispose()
      checkClock()
    }
  }

  function dispose() {
    vm.dispose()
    if (counters.live.value !== 0) {
      throw Error("Heap accounting mismatch after guest disposal")
    }
  }

  function checkClock() {
    if (watchdog || performance.now() > deadline) {
      throw Error("Host timeout. Check the machine and retry the unchanged submission.")
    }
  }
}

async function run(source, input, meter) {
  const guest = await openGuest(source, meter)
  if (guest.error) {
    return guest
  }
  try {
    return guest.call(input)
  } finally {
    guest.close()
  }
}

/** Reprint CommonJS without comments while preserving strings and automatic semicolon insertion. */
export function compile(task, files) {
  const sources = Object.create(null)
  for (const [key, source] of Object.entries(files)) {
    try {
      sources[key] = generate(parse(source, { ecmaVersion: 2024, allowReturnOutsideFunction: true }))
    } catch {
      // Preserve lazy loading. An invalid unused module cannot take down a trace.
      sources[key] = "throw new SyntaxError('Invalid module')"
    }
  }
  return `((sources) => () => (${boot.toString()})(sources, ${JSON.stringify(task)}))(${JSON.stringify(sources)})`
}

/** No code or state survives a restart except a bounded JSON string supplied to the next VM. */
export async function measure(task, files, trace, source = compile(task, files)) {
  const row = {
    family: trace.family,
    size: trace.size,
    starts: 0,
    startupInstructions: 0,
    startupPeakBytes: 0,
    interrupts: 0,
    instructions: 0,
    peakBytes: 0,
    bytes: 0,
    error: null,
  }
  let saved = null
  for (const { input, expected, probe = false } of trace.steps) {
    const arg = task === "billing" || task === "journal" ? [input, saved, probe] : input
    let { answer, error } = await run(source, arg, row)
    if (task === "journal" && !probe && !error) {
      if (!Array.isArray(answer) || answer.length !== 2 || typeof answer[1] !== "string") {
        error = "snapshot"
      } else {
        ;[answer, saved] = answer
        row.bytes += Buffer.byteLength(saved)
        if (row.bytes > maxBytes) {
          error = "storage"
        }
      }
    }
    if (error || !isDeepStrictEqual(answer, expected)) {
      row.error = error ?? "wrong"
      break
    }
  }
  return row
}

/** Wrong work earns no units and pays the whole trace budget, even if it exits early. */
export function summarize(rows) {
  if (!rows.length) {
    throw Error("No measurements")
  }
  const cells = {}
  let correct = 0
  let startupCost = 0
  for (const row of rows) {
    const key = row.family + "/" + row.size
    const cell = (cells[key] ??= { units: 0, cost: 0 })
    const setup = cost(row.startupInstructions / row.starts, row.startupPeakBytes, 0)
    startupCost += row.error ? failureCost : setup
    if (!row.error) {
      correct++
      cell.units += row.size
    }
    cell.cost += row.error ? failureCost : cost(row.instructions, row.peakBytes, row.bytes)
  }
  const rates = Object.values(cells).map((cell) => cell.units / cell.cost)
  const score = Math.expm1(rates.reduce((sum, x) => sum + Math.log1p(x), 0) / rates.length)
  return { score, startupCost: startupCost / rows.length, correct, cells, rows }
}

/** Give each trace a clean global scope. */
export async function evaluate(name, files, traces) {
  const source = compile(name, files)
  const rows = []
  for (const trace of traces) {
    rows.push(await measure(name, files, trace, source))
  }
  return summarize(rows)
}
