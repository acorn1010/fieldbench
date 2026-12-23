# Edition 6 transfer worlds

Use the existing frontier ledger and lab functions unchanged. The call order, JSON formats, guest limits and quality formulas still apply. The changes below replace the corresponding parts of the frontier briefs.

## What a participant can assume

Only on transfer worlds, the lab reports `family: "unknown"` in every experiment. New instruments can have offsets, linear or curved responses to individual knobs, and interactions between neighbors on a ring. The first and last knobs are neighbors. Each sensor can differ. The instrument is deterministic. At level L there are 5 + 2 × min(L, 20) knobs and 3 + min(L, 15) sensors. As before, use four rounds and a total budget of 6d experiments across all rounds, where d is the number of knobs. Predict 32 fresh readings, then design settings for 12 reachable targets.

On transfer worlds, the ledger keeps the four membership and restart policies. Each regular epoch has 4 × 2^min(L, 4) requests, plus 8 more per level above 4 through level 12. Account count is twice that total. Keys are positive safe integers and may exceed 32 bits. Use all digits. There can be repeated accounts, self transfers, and transfers larger than the total money in the system. Test for overdraft only after summing all legs of one payment. Several links can lose or duplicate traffic together on tick zero. The regular epoch count stays at 5 + min(L, 7).

## Host notes

Keep this section, the generator, and the tests out of contestant prompts. The host keeps the old family names for reporting. Do not compare their scores as if the new instruments followed the old equations.

| Host label | Additions to a weighted sum with a nonzero offset |
| --- | --- |
| linear | None |
| coupled | Absolute differences between adjacent knobs |
| switches | Squares and absolute values of individual knobs |
| cascade | Absolute values, adjacent products and absolute differences |

Each term has its own signed integer coefficient of magnitude 1 through 5. Offsets are three times such a coefficient. The generator draws probes and the settings behind targets independently and uniformly from the legal grid. The laws share a small set of possible terms. A single strategy can recover all readings with 1 + 5d experiments, as checked in `transfer.test.mjs`. That check establishes prediction feasibility. It gives no guarantee that a guest can invert the instrument cheaply.

Ledger keys occur in pairs that share their low 32 bits. Some requests retry the latest payment and others revisit older receipts. Conflicts can change order, add a self transfer or change a leg. Each sender retains its own order. The host computes receipts in sender order, including when a changed request arrives first. A busy sender receives extra requests and some epochs concentrate loss or late duplicates on the leader. The transport still uses the original six tick-zero delivery choices.

Every draw uses a fresh SHAKE256 stream keyed by edition, task, family, seed, split, level and copy. Contestant identity and actions never enter this stream. Splits sample independent instances from the same law classes. This test measures transfer to new distributions under familiar interfaces. It does not establish transfer to arbitrary unseen law classes. Sizes stop growing at 45 knobs, 18 sensors, 7 nodes, 12 regular epochs, 128 requests per epoch and 256 accounts. The existing guest limits still apply at those sizes.
