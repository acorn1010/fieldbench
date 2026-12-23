# Missing offers under load

Fix the Mingo join implementation. Two clients share a stock table. The first half of requests goes through `aggregate(requests, [{$lookup: spec}])` in index.js. The rest use `new Aggregator(pipeline).stream(requests).value()` in aggregator/index.js. System operators are loaded. Preserve both APIs and request order.

Resolve the dotted paths in `spec.localField` and `spec.foreignField`. An absent key means null. A field can hold a scalar or a flat array. Compare integers, strings and null without converting types. Include each stock row once if the two sets intersect. Empty arrays match nothing. Preserve distinct rows and their original order.

Apply `spec.pipeline` separately to each list in the supplied order. Stages can repeat. Support inclusive minimum price with `$match` and `$gte`, stable numeric `$sort` in field order (1 ascending, -1 descending), `$skip` and `$limit`. Preserve the request and write the result array under `spec.as`, including empty lists.

Inputs vary the number of aliases, share of popular keys, price ties and number of stages. Optimize cost across the whole batch. The judge measures setup separately, then checks every returned field.
