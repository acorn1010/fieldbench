# Replicated ledger

Write one node's function for a bank with n servers. Each server runs a separate copy with private memory. The host supplies a clock, leader and public transaction order. You must get the leader the correct answers, survive failures and minimize communication, storage and simulated response delay. No server knows the full active membership.

Each call receives {family,n,count,id,epoch,tick,leader,boot,disk,ops,inbox}. Server IDs are 0 to n-1. Each epoch has ticks 0 through 4. Only active nodes run, once per tick. The active set and leader stay fixed for that epoch. The leader is active. Between epochs membership can change. Inactive nodes keep their memory unless restarted. A node's first call or first call after a crash has boot=true and disk equal to the last string it saved, initially null. Otherwise disk is null. A crash discards all other memory.

Return an object with any of these optional fields.

- save is a string replacing this node's durable record before sending. Up to 1 MiB written across all nodes in a world.
- send is an array of at most 2n [destination,string] packets per call. Every send costs 16 bytes plus UTF-8 payload, even if dropped. Total limit 4 MiB. Inbox entries are [sender,string]. Packets to inactive nodes drop. Tick 0 sends may drop, duplicate or arrive 1, 2, 3 or 6 ticks later. All other sends arrive next tick. Delivery also requires an active recipient then. Messages survive recipient crashes in transit. Do not rely on arrival order.
- reply is the leader's single array of results for the entire epoch. You may omit a reply and lose that epoch's credit. Every operation still takes effect. A wrong, duplicate or nonleader reply loses the entire world. A final audit reply is mandatory.

Each active node receives its own batch in ops at ticks 0 and 1, identical both times. Other ticks have null. Process each batch once in ascending sender ID, retaining order within each batch. Return one result per operation in this order. Account IDs start at 0 and are below count. Each starts with 100.

- ["get",account] returns its current balance.
- ["pay",key,legs] has a positive integer key. Each leg [a,b,value] moves a positive integer from a to b. Apply all legs as one net change. Reject if any final balance would be negative. Return 1 for success or 0 for rejection. Remember either result. A repeat key with the identical ordered legs returns the first result without changing balances. Different legs return -1 and leave the first receipt intact. Keys may arrive out of order.
- The final epoch contains just ["audit"] on the leader. Its reply is [balances] in account order. For example, a payment of 7 from 0 to 1 followed by a read of account 1 should return [1,107].

Compare the entire ordered list of transfers on every retry. A conflict can change either account, the amount, the number of transfers or their order. Two lists with the same net effect can still conflict. The first request in processing order sets the receipt, even if it failed.

Ledger reliability is the share of worlds where every regular reply and the final audit are correct. Each program faces two worlds in each of four families at levels 0 through 7, for 64 worlds per draw. If point scoring ends early, the remaining checks still count toward reliability. Reliability is reported separately and has no effect on points.

In stable all servers run. In partition, churn and storm a randomly chosen strict majority of size (n+1)/2 runs. In churn some nodes restart before every epoch. In storm all restart and traffic has hotspots. In both, one active node also restarts between ticks 0 and 1, and all restart before the audit. Stable and partition have no restarts.

At level L, n starts at 3 and increases by two every two levels up to 7. There are 5 + min(L,7) regular epochs and an audit. Each regular epoch has 4 times 2^min(L,4) operations across all nodes. Count is twice this batch size. Quality is the mean over regular epochs of 1/(1+reply tick/4) for a correct reply, zero if absent. The initial cost allowance is 2,048.
