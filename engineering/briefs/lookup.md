# Returns desk • Missing offers

We use Mingo 6.7.1 to match a request to available stock. A reseller saw unrelated stock after adding a price filter. Other customers get duplicate offers or a blank entry after adding a second product code. Restore correct results and reduce the cost of large batches.

Customers call both `aggregate(requests, [{$lookup: spec}])` from index.js and `new Aggregator(pipeline).stream(requests).value()` from aggregator/index.js. The system operators are loaded before either call. Both entry points must work without changing callers.

The spec has an array named `from`, two dotted field paths named `localField` and `foreignField`, and a destination property named `as`. Keep requests in order and preserve their fields. Add the matched stock as an array, even if empty.

- Each code can be an integer, string, null or array of codes. Treat a missing field as null. Keep strings and numbers distinct.
- Include a stock row once if any of its codes equal any request code. Keep different stock rows even if they have the same codes. Keep stock order.
- If a pipeline exists, apply it separately to each request's matches. Filter by minimum price, sort by descending price with stable ties, then keep up to three offers.

The two clients share a stock list. Keep scalar joins working. Each workload combines a different choice of scalar or mixed codes and plain or filtered joins. The examples show the whole request list. The judge sends the first half to aggregate and the rest to stream.
