# Report pages with shifting sort orders

Support old offset clients and new clients that resume after a row that might have disappeared. Each batch has multiple calls against the same rows. The filter, sort, limit and boundary can change on every call. Do not mutate the original collection.

Export `find`, `Query`, `aggregate` and `Aggregator` from `index.js`. All clients use those exports.

- Legacy clients use `.sort(sort).skip(offset).limit(limit).all()`. Skip after filtering and sorting. Ignore the boundary.
- Cursor clients call `.sort(sort).after(tupleOrNull).limit(limit)`. Support both `find(rows, criteria)` and `new Query(criteria).find(rows)`. Calls to hasNext, next and all on a cursor must return each result once.
- Pipeline clients use `[{$match: criteria}, {$page: {sort, after, limit}}]` with aggregate and the Aggregator class. No manual operator registration.

Filter by `team: {$ne: number}`. Sort by every key in insertion order with independent directions (1 ascending and -1 descending). Numeric keys are fee, zone, stats.rank and a final unique id. A non-null boundary has one number per sort key in that order. Keep only tuples strictly after it, even if no row has the given id. Null starts at the beginning. Ignore old offsets for both new clients. Return up to limit complete rows.

Workloads mix deep offsets, deleted boundaries, changing sort orders and many ties. The judge measures setup separately, then checks all calls.
