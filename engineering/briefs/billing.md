# Usage billing • Retries during plan changes

After a client upgrade we charged some events twice. Some customers also lost usage when an old client retried through a new gateway. Repair the wire decoder and the billing service. They have separate callers.

1. `require("./wire")(wire)` returns exactly `{account,id,at,units}`. Old clients send those fields in an array in that order. New clients send the object. Decode both. The SDK caller may decode a batch before the server sees it.
2. `require("./index")(messages)` starts with a clean ledger. Return an array of replies in arrival order. The service clock is in whole seconds and never goes back.
3. A message `{plan:{account,at,rate,cap}}` sets the price per unit and quota for that account from that second. Return null. Apply changes in arrival order. Defaults are rate 2 and cap 200.
4. For `{now,wire}` return `[status,amount,used]`. The first receipt for an account and id is final. A retry returns exactly that receipt, including for rejections, even if fields differ. Other accounts can reuse the same id.
5. Count accepted units for that account with arrival times strictly greater than now minus 60, including earlier arrivals this second. If the event is over 300 seconds old, reject as "late". Otherwise reject as "quota" if the new total would exceed the current cap plus 10. Rejections cost zero and leave usage unchanged.
6. Otherwise reply "ok", charge units times the rate at event time and include the new units in used. Times are never in the future.

The examples show the SDK replies for usage events only, then the server replies for all messages. Workloads cover legacy, mixed-client retries, upgrades and a combined retry storm. Preserve all receipts through the end of the batch.
