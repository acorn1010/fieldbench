## How the ladder works

A session gets two practice checks and one final submission. There is no authoring deadline. Only relative CommonJS imports work. The judge accepts up to 400 JavaScript files and 1 MiB of original source. It removes comments before measuring. Do not inspect or depend on source formatting, timers, random numbers or Node APIs.

The judge runs four workload families independently on hidden data. Each level uses two inputs of the same size. Size starts at 128, doubles to 4,096 and stays there. Each correct trace earns its size in units. Size counts requests plus stock rows for joins, rows for pages, messages for billing and writes for the journal.

The judge measures initialization separately before sending input. Request cost is WebAssembly instructions / 1,000,000 plus peak extra heap bytes / 65,536 plus saved UTF-8 bytes / 256. This includes memory kept from startup and any imports after startup. Both phases share limits of 65,536 million instructions and 4,096 QuickJS interrupts per trace. The guest has 48 MiB heap and 1 MiB stack. Each reply can contain 1,048,576 characters. Each trace can write 1 MiB of snapshots. An incorrect trace earns zero units and costs 70,400.

Divide total correct units by total request cost for that pair. The target starts at 0.5 and doubles at each level. Start with weight 1. At each level multiply the weight by the smaller of 1 and rate / target. Earn the new weight in points. The family ends when weight drops below 0.001. The assignment score averages the four families. Higher is better. Startup cost is reported separately. Elapsed time gives no points.
