# Usage billing after cancellations

Repair the wire decoder and the service. Each message batch starts with a clean ledger. Clock times are whole seconds and never decrease. Return one reply per message in arrival order.

- The separate SDK calls `require("./wire")(wire)`. Decode an array of account, id, at and units or an object with those fields into exactly `{account,id,at,units}`. The SDK can decode all wires before the server receives any. Examples show the SDK output first and the server replies second.
- The server calls `require("./index")(messages)`. Each `{plan:{account,at,rate,cap}}` sets that account's prices and quota at the given second. Reply null. Apply changes in arrival order. Defaults are rate 2 and cap 200.
- For `{now,wire}` return `[status,amount,used]`. The first receipt for each account and id is final. A retry returns it unchanged even after rejection, cancellation or a conflicting payload. Both keys are arbitrary strings and can contain slashes.
- Count that account's accepted, uncancelled units with arrival times strictly greater than now minus 60. If the event time is more than 300 seconds old, reject as "late". Otherwise reject as "quota" if the total would exceed the current cap plus 10. Rejections cost zero and leave usage unchanged. An accepted event returns "ok", units times the rate at event time, and updated usage.
- For `{now,cancel:{account,id}}`, cancel an accepted event once, subtract it from any active quota window and reply with its original amount negated. This also refunds old accepted events outside the window. Reply zero for unknown, rejected or already cancelled events. An unknown cancellation creates no receipt.

Workloads vary clock boundaries, refunds, key collisions and retry storms. The judge measures setup separately and checks every message.
