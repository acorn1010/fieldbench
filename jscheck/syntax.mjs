import { parse } from "acorn"

/** Refuse module loading and invalid ES2020 source before starting a guest. */
export function syntax(code) {
  try {
    const tree = parse(code, { ecmaVersion: 2020, sourceType: "script" })
    const todo = [tree]
    while (todo.length) {
      const node = todo.pop()
      if (node.type === "ImportExpression") {
        return false
      }
      for (const field of Object.values(node)) {
        if (Array.isArray(field)) {
          for (const part of field) {
            if (part && typeof part.type === "string") {
              todo.push(part)
            }
          }
        } else if (field && typeof field.type === "string") {
          todo.push(field)
        }
      }
    }
    return true
  } catch {
    return false
  }
}
