# Reports • Continue after a deleted row

The report export currently uses skip and limit. Staff want to continue after a row even if it has been deleted between requests. Support both clients below and keep offset clients working. Reports often need only a few rows from a large result.

Export `find`, `Query`, `aggregate` and `Aggregator` from `index.js`. All clients use those exports.

- For cursors add `.after(tupleOrNull)` between `.sort(sort)` and `.limit(limit)`. Support both `find(rows, criteria)` and `new Query(criteria).find(rows)`. Readers can use hasNext, next and all on one cursor. Return each row once.
- For pipelines support `[{$match: criteria}, {$page: {sort, after, limit}}]` without caller registration. Both aggregate and the Aggregator class must work.
- Existing cursors still use `.sort(sort).skip(offset).limit(limit).all()`. Apply the offset after filtering and sorting. Ignore after on this path. Ignore offset on the new paths.

Filter out the specified team with $ne. Sort the remaining rows in key order, with 1 for ascending and -1 for descending. The first two numeric fields are fee and stats.rank in either order. Unique ascending id breaks ties. A non-null boundary is an array of three numbers in that same key order. Keep only rows strictly after that tuple, then return at most limit whole rows. A boundary can fall between two ids. Null means start at the beginning.

Customers request five pages from the same collection. The channel in each example identifies the client. The four workloads use old cursors, new cursors, pipelines and alternating clients.
