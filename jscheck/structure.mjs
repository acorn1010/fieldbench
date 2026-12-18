/** Measure the structure of JavaScript without running it. Ignore layout, comments and name length. */
import { readFileSync } from "node:fs"
import { pathToFileURL } from "node:url"
import { parse } from "acorn"

const loops = new Set(["ForStatement", "WhileStatement", "ForInStatement", "ForOfStatement", "DoWhileStatement"])
const functions = new Set(["FunctionDeclaration", "ArrowFunctionExpression", "FunctionExpression"])

/** Report control flow and other constructs separately. There is no combined style grade. */
export function structure(source) {
  const fenced = source.trim().match(/^\x60{3}(?:javascript|js)?\s*\n([\s\S]*)\n\x60{3}$/i)
  const code = fenced ? fenced[1] : source
  const result = {
    decisions: 0, nested_decisions: 0, max_depth: 0, logical_operators: 0, ternaries: 0,
    functions: 0, loops: 0, regexps: 0, bitwise_operators: 0, tokens: 0,
  }
  const tree = parse(code, {
    ecmaVersion: 2020,
    onToken(token) {
      if (![";", "eof", "{", "}"].includes(token.type.label)) {
        result.tokens++
      }
    },
  })

  function visit(node, nesting) {
    if (!node || typeof node.type !== "string") {
      return
    }
    const type = node.type
    if (functions.has(type)) {
      result.functions++
      nesting = 0
    }
    if (type === "Literal" && node.regex) {
      result.regexps++
    }
    if (["&", "|", "~", "^", "<<", ">>", ">>>", "&=", "|=", "^=", "<<=", ">>=", ">>>="].includes(node.operator)) {
      result.bitwise_operators++
    }
    if (type === "LogicalExpression") {
      result.logical_operators++
    }
    if (type === "ConditionalExpression") {
      result.ternaries++
    }
    if (loops.has(type)) {
      result.loops++
    }
    const branch = loops.has(type) || type === "IfStatement" || type === "CatchClause" ||
      type === "ConditionalExpression" || (type === "SwitchCase" && node.test !== null)
    if (branch) {
      result.decisions++
      result.max_depth = Math.max(result.max_depth, nesting + 1)
      result.nested_decisions += nesting
    }
    for (const [key, value] of Object.entries(node)) {
      // An else-if chain has one level. Each switch arm uses the same depth.
      const peer = type === "IfStatement" && key === "alternate" && value?.type === "IfStatement"
      const depth = nesting + Number((branch && !peer) || (type === "SwitchCase" && !node.test))
      if (Array.isArray(value)) {
        for (const child of value) {
          visit(child, depth)
        }
      } else if (value && typeof value === "object") {
        visit(value, depth)
      }
    }
  }
  visit(tree, 0)
  return result
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const answers = JSON.parse(readFileSync(0, "utf8"))
  const metrics = answers.map((answer) => {
    try {
      return structure(answer)
    } catch {
      return null
    }
  })
  process.stdout.write(JSON.stringify(metrics))
}
