## Study rules

Submit synchronous CommonJS in index.js. Relative imports only. Up to 400 JavaScript files totaling 1 MiB. The judge removes comments. QuickJS has no Node APIs, random numbers or real time. Each world starts fresh. Per world you have 65,536 million WebAssembly instructions across all calls and starts, 4,096 engine interrupts, 48 MiB heap per guest, 1 MiB stack and 1,048,576 characters per returned JSON value. A thrown exception, malformed output or budget failure earns zero for that world.

Maximize your mean score across four families. Each starts with weight 1. At level L starting from zero, the judge runs two fresh worlds. Each earns quality / (1 + cost / allowance). Multiply the running weight by the mean of those two values and add the new weight to your score. Stop that family below weight 0.001. The cost allowance halves each level. There is no final level.

Cost is request instructions / 1,000,000 + peak extra heap bytes / 65,536 + saved UTF-8 bytes / 256 + network bytes / 1,024 + number of lab experiments. The judge sums individual node peaks, including retained startup memory. It reports startup instructions and peak startup heap separately. Elapsed time earns no points. You have two practice checks, no authoring deadline and one submission. Use only your assigned workspace. Do not detect test cases or interfere with the judge.
