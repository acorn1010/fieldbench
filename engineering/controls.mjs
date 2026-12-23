/** Handwritten calibration patches. Keep this file and the judge outside the contestant tree. */
const replacements = {
  lookup(files, fast) {
    const key = "operators/pipeline/lookup.js"
    // Keep pipeline evaluation in the original engine, but restrict it to matching rows.
    const select = fast
      ? `
      const index = new Map()
      for (const doc of joinColl) {
        for (const v of keys(doc, foreignField)) {
          if (!index.has(v)) {
            index.set(v, [])
          }
          index.get(v).push(doc)
        }
      }
      const order = new Map(joinColl.map((doc,i) => [doc,i]))
      const select = local => [...new Set(local.flatMap(v => index.get(v) ?? []))]
        .sort((a,b) => order.get(a)-order.get(b))
    `
      : `
      const select = local => joinColl.filter(doc =>
        keys(doc, foreignField).some(v => local.includes(v)))
    `
    files[key] = files[key].replace(
      "if (foreignField && localField) {",
      `
      if (foreignField && localField && !letExpr) {
        const keys = (obj,path) => [import_util.resolve(obj,path) ?? null].flat()
        ${select}
        const sub = new import_internal.AggregatorImpl(pipeline,options)
        return collection.map(obj => {
          const rows = select(keys(obj,localField))
          return {...obj, [expr.as]:pipeline.length ? sub.run(rows) : rows}
        })
      }
      if (foreignField && localField) {`,
    )
  },

  pages(files, fast) {
    files["boundary.js"] = `
      const {resolve} = require("./util")
      module.exports = (row,sort,after) => {
        if (!after) {
          return true
        }
        let i = 0
        for (const key of Object.keys(sort)) {
          const diff = (resolve(row,key)-after[i++])*sort[key]
          if (diff) {
            return diff > 0
          }
        }
        return false
      }`
    files["cursor.js"] = files["cursor.js"]
      .replace(
        "#source;",
        `#source;
        #after = null
        after(value) {
          this.#after = value
          return this
        }`,
      )
      .replace(
        "const mode = this.#options",
        `
        if (this.#after) {
          const past = require("./boundary")
          this.#result.filter(x => past(x,this.#operators.$sort,this.#after))
        }
        const mode = this.#options`,
      )
    files["aggregator/index.js"] = files["aggregator/index.js"].replace(
      "addPipelineOps({",
      `addPipelineOps({
        $page: (input, {sort,after,limit}, options) => {
          const past = require("../boundary")
          return import_sort.$sort(input.filter(x => past(x,sort,after)),sort,options).take(limit)
        },`,
    )
    if (fast) {
      const key = "operators/pipeline/sort.js"
      files[key] = files[key].replace(
        "let cmp = import_util.compare;",
        `
        if (!options.collation && sortKeys.id === 1 && sortKeys.fee && sortKeys["stats.rank"]) {
          const keys = Object.keys(sortKeys)
          const fee = sortKeys.fee
          const rank = sortKeys["stats.rank"]
          return collection.transform(rows => rows.sort(keys[0] === "fee"
            ? (a,b) => fee*(a.fee-b.fee) || rank*(a.stats.rank-b.stats.rank) || a.id-b.id
            : (a,b) => rank*(a.stats.rank-b.stats.rank) || fee*(a.fee-b.fee) || a.id-b.id))
        }
        let cmp = import_util.compare;`,
      )
    }
  },

  billing(files, fast) {
    files["wire.js"] = `module.exports = wire => Array.isArray(wire)
      ? {account:wire[0],id:wire[1],at:wire[2],units:wire[3]} : wire`
    files["index.js"] = files["index.js"].replace(
      "state.plans.set(message.plan.account, message.plan)",
      "require('./ledger').update(state,message.plan)",
    )
    files["ledger.js"] = `
      exports.create = () => new Map()
      function account(state,key) {
        if (!state.has(key)) {
          state.set(key,{rates:[], seen:new Map(), recent:[], total:0})
        }
        return state.get(key)
      }
      exports.update = (state,p) => account(state,p.account).rates.push(p)
      exports.charge = (state,now,e) => {
        const a = account(state,e.account)
        if (a.seen.has(e.id)) {
          return a.seen.get(e.id)
        }
        ${
          fast
            ? `
          while (a.recent.length && a.recent[0].now <= now-60) {
            a.total -= a.recent.shift().units
          }`
            : `
          a.total = a.recent.reduce((sum,x) => sum + (x.now > now-60 ? x.units : 0),0)`
        }
        const cap = a.rates.at(-1)?.cap ?? 200
        const rate = a.rates.findLast(p => p.at <= e.at)?.rate ?? 2
        const status = e.at < now-300 ? "late" : a.total+e.units > cap+10 ? "quota" : "ok"
        if (status === "ok") {
          a.recent.push({now,units:e.units})
          a.total += e.units
        }
        const reply = [status, status === "ok" ? rate*e.units : 0, a.total]
        a.seen.set(e.id,reply)
        return reply
      }`
  },

  journal(files, fast) {
    if (!fast) {
      files["store.js"] = files["store.js"]
        .replace(
          "store.push(write)",
          `
          const old = store.findLast(x => x.key === write.key)
          if (!old || old.rev < write.rev) {
            store.push(write)
          }`,
        )
        .replace("row.value", "row.until !== null && row.until <= now ? null : row.value")
      return
    }
    files["store.js"] = `
      exports.put = (store,{key,rev,value,until}) => {
        if (!store.has(key) || store.get(key)[0] < rev) {
          store.set(key,[rev,value,until])
        }
      }
      exports.get = (store,key,now) => {
        const [rev,value,until] = store.get(key) ?? [0,null,null]
        return [rev,until === null || until > now ? value : null]
      }`
    files["snapshot.js"] = `
      exports.open = saved => new Map(saved ? JSON.parse(saved) : [])
      exports.save = store => JSON.stringify([...store])`
  },
}

/** The two repairs must give identical answers before comparing their costs. */
export function repair(name, tree, fast = true) {
  const copy = { ...tree }
  replacements[name](copy, fast)
  return copy
}
