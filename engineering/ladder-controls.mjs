/** Independent solutions to check the higher-load contracts before a study. */
import { repair } from "./controls.mjs"
import { starter } from "./judge.mjs"

/** Reuse the basic repairs where the new contract remains compatible. */
export function reference(task) {
  const files = repair(task, starter(task), task !== "pages")
  if (task === "pages") {
    const path = "operators/pipeline/sort.js"
    files[path] = files[path].replace(
      "let cmp = import_util.compare;",
      `const columns = Object.entries(sortKeys)
      return collection.transform(rows => rows.sort((a,b) => {
        for (const [field, direction] of columns) {
          const x = field === "stats.rank" ? a.stats.rank : a[field]
          const y = field === "stats.rank" ? b.stats.rank : b[field]
          if (x !== y) {
            return direction * (x-y)
          }
        }
        return 0
      }))`,
    )
  } else if (task === "billing") {
    files["index.js"] = files["index.js"].replace(
      "if (message.plan)",
      'if (message.cancel) { return require("./ledger").cancel(state,message.now,message.cancel) }\n    if (message.plan)',
    )
    files["ledger.js"] = files["ledger.js"].replace("recent:[]", "active:new Map(), recent:[]")
      .replace("a.recent.push({now,units:e.units})", `
          const charge = {now,units:e.units}
          a.active.set(e.id,charge)
          a.recent.push(charge)`) + `
      exports.cancel = (state,now,event) => {
        const a = account(state,event.account)
        const charge = a.active.get(event.id)
        if (!charge) {
          return 0
        }
        a.active.delete(event.id)
        // The quota queue expires entries only when the next new wire arrives.
        if (a.recent.includes(charge)) {
          a.total -= charge.units
          charge.units = 0
        }
        return -a.seen.get(event.id)[1]
      }`
  } else if (task === "journal") {
    files["index.js"] = files["index.js"]
      .replace("write, read", "write, read, through")
      .replace("get(store, read, now)", "get(store, read, now, through)")
    files["store.js"] = `
      exports.put = (store,{key,rev,value,until}) => {
        if (!store.has(key)) {
          store.set(key,[])
        }
        const versions = store.get(key)
        if (!versions.length || rev > versions.at(-1)[0]) {
          versions.push([rev,value,until])
        }
      }
      exports.get = (store,key,now,through = Infinity) => {
        const versions = store.get(key) ?? []
        let lo = 0, hi = versions.length
        while (lo < hi) {
          const mid = (lo + hi) >> 1
          if (versions[mid][0] <= through) {
            lo = mid + 1
          } else {
            hi = mid
          }
        }
        const [rev,value,until] = versions[lo - 1] ?? [0,null,null]
        return [rev,until === null || until > now ? value : null]
      }`
  }
  return files
}
