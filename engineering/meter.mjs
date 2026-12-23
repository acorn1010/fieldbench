/** Instrument the pinned interpreter once. Each guest gets fresh counters and allocator state. */
import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { RELEASE_SYNC, newQuickJSWASMModuleFromVariant, newVariant } from "quickjs-emscripten"
import { BinaryReader, BinaryReaderState as State, OperatorCode as op, SectionCode } from "wasmparser"

// Function numbers and dlmalloc chunk headers below belong to this exact release.
const importedFunctions = 19
const definedFunctions = 1321
const expected = "105c3bed22d457e43e3d1c3c1c6959fda62a8fe06f0fc8a985303c3a2be72232"
const binary = readFileSync(new URL(import.meta.resolve("@jitl/quickjs-wasmfile-release-sync/wasm")))
if (createHash("sha256").update(binary).digest("hex") !== expected) {
  throw Error("Unexpected QuickJS binary. Review the allocator hooks before upgrading.")
}

// This module has one stack pointer global. Append private counters and two scratch registers.
const instructions = 1, live = 2, peak = 3, ptr = 4, old = 5
const get = (id) => [op.global_get, id]
const set = (id) => [op.global_set, id]

// dlmalloc puts the chunk size and three flags four bytes before the pointer.
// Count the entire chunk, including allocator metadata and alignment.
const chunk = [
  ...get(ptr), op.i32_const, 4, op.i32_sub, op.i32_load, 2, 0,
  op.i32_const, 0x78, op.i32_and, // signed LEB128 for -8
]
const release = [
  ...set(ptr), ...get(live), ...chunk, op.i32_sub, ...set(live), ...get(ptr),
]
const remember = [
  ...set(old), ...set(ptr), ...get(ptr), ...get(old), ...chunk, ...set(old),
]
const acquire = [
  ...set(ptr), ...get(ptr), op.if, 0x40,
    ...get(live), ...get(old), op.i32_sub, ...chunk, op.i32_add, ...set(live),
    ...get(live), ...get(peak), op.i32_gt_u, op.if, 0x40,
      ...get(live), ...set(peak),
    op.end,
  op.end, ...get(ptr),
]

// Only instrument the QuickJS allocator callbacks, excluding the host bridge.
// Keep the old size until realloc succeeds. Its original address may be invalid by then.
const sites = new Map([
  ["499:150", [[op.i32_const, 0, ...set(old)], acquire]],
  ["1059:775", [remember, acquire]],
  ["1059:142", [release, []]],
  ["1060:142", [release, []]],
])

function leb(value, signed = false) {
  const bytes = []
  while (value >= (signed ? 64 : 128)) {
    bytes.push((value & 127) | 128)
    value >>>= 7
  }
  return [...bytes, value]
}

function vector(bytes) {
  return Buffer.concat([Buffer.from(leb(bytes.length)), Buffer.from(bytes)])
}

function extend(id, payload) {
  const count = payload[0]
  if (id === SectionCode.Global && count === 1) {
    const globals = [0x7e, 0x7f, 0x7f, 0x7f, 0x7f].flatMap((type, i) =>
      [type, 1, i ? op.i32_const : op.i64_const, 0, op.end])
    return Buffer.concat([Buffer.from([6]), payload.subarray(1), Buffer.from(globals)])
  }
  if (id === SectionCode.Export && count < 125) {
    const exports = ["instructions", "live", "peak"].flatMap((name, i) =>
      [...vector(Buffer.from(name)), 3, i + 1])
    return Buffer.concat([Buffer.from([count + 3]), payload.subarray(1), Buffer.from(exports)])
  }
  throw Error("Unexpected QuickJS counter layout")
}

const delimiters = new Set([op.block, op.loop, op.else, op.end])
const branches = new Set([op.if, op.br, op.br_if, op.br_table, op.return, op.unreachable])

// Charge each run of straight-line instructions together. Split at all control transfers
// and joins, so a skipped branch contributes nothing and loops pay on every iteration.
function instrument() {
  const reader = new BinaryReader()
  reader.setData(binary.buffer, binary.byteOffset, binary.byteOffset + binary.length, true)
  const output = []
  const bodies = []
  let id, start, payload, body, pending, cursor = 0
  let functionId = importedFunctions - 1
  let hooks = 0
  let previous = binary.byteOffset
  while (reader.read()) {
    const end = reader.position - binary.byteOffset
    const offset = previous - binary.byteOffset
    previous = reader.position
    if (reader.state === State.BEGIN_SECTION) {
      id = reader.result.id
      start = offset
      payload = end
    } else if (reader.state === State.BEGIN_FUNCTION_BODY) {
      functionId++
      let locals = offset
      if (functionId === importedFunctions) {
        locals += leb(definedFunctions).length
      }
      while (binary[locals++] & 128) {
        // Skip the old body length. Keep local declarations unchanged.
      }
      body = Array.from(binary.subarray(locals, end))
      pending = 0
    } else if (reader.state === State.CODE_OPERATOR) {
      const { code, funcIndex } = reader.result
      const boundary = delimiters.has(code)
      if (!boundary) {
        pending++
      }
      if (pending && (boundary || branches.has(code))) {
        body.push(...get(instructions), op.i64_const, ...leb(pending, true), op.i64_add, ...set(instructions))
        pending = 0
      }
      const site = code === op.call && sites.get(functionId + ":" + funcIndex)
      if (site) {
        hooks++
        body.push(...site[0], ...binary.subarray(offset, end), ...site[1])
      } else {
        for (let i = offset; i < end; i++) {
          body.push(binary[i])
        }
      }
    } else if (reader.state === State.END_FUNCTION_BODY) {
      bodies.push(vector(body))
    } else if (reader.state === State.END_SECTION &&
               [SectionCode.Global, SectionCode.Export, SectionCode.Code].includes(id)) {
      const data = id === SectionCode.Code
        ? Buffer.concat([Buffer.from(leb(bodies.length)), ...bodies])
        : extend(id, binary.subarray(payload, end))
      output.push(binary.subarray(cursor, start + 1), vector(data))
      cursor = end
    } else if (reader.state === State.ERROR) {
      throw reader.error
    }
  }
  if (hooks !== sites.size || bodies.length !== definedFunctions) {
    throw Error("Missing interpreter instrumentation")
  }
  output.push(binary.subarray(cursor))
  return new WebAssembly.Module(Buffer.concat(output))
}

const compiled = instrument()

/** Keep V8 compilation outside the measurements and never share guest memory across calls. */
export async function newGuest() {
  let counters
  const variant = newVariant(RELEASE_SYNC, {
    emscriptenModule: {
      instantiateWasm(imports, receive) {
        const instance = new WebAssembly.Instance(compiled, imports)
        counters = instance.exports
        receive(instance, compiled)
        return instance.exports
      },
    },
  })
  const engine = await newQuickJSWASMModuleFromVariant(variant)
  const vm = engine.newContext()
  return { vm, counters }
}
