# Discover and control an unknown instrument

A new deterministic instrument has d integer knobs with settings from -4 through 4 and m signed integer readings. Learn its hidden laws through experiments. Predict readings for new settings and find settings that reproduce requested readings. A fresh instrument has new laws each world. There is no measurement noise.

Export a function that handles six calls in order in a single guest. Keep your own state between calls.

1. Four calls receive {phase:"experiment",family,d,m,round,remaining,observations}. Return an array of knob vectors to try, for example [[0,1,-2,3,0]] for d=5. You can return []. Round starts at 0 and observations is initially []. Later observations are the previous call's reading vectors in the same order. You have 6d experiments total, split as you choose.
2. One call receives {phase:"predict",observations,probes}. Observations are from round 3. Return an array of predicted reading vectors, one per probe, each containing m finite numbers of magnitude at most one million. You get 32 independent uniform knob vectors. Predictions are final.
3. One call receives {phase:"design",targets}. Return one legal knob vector per target. Each of the 12 targets comes from another independent uniform knob vector. Any settings matching those readings are equally good.

The four families share a linear component. Linear has only weighted sums. Coupled adds pairwise products. Switches adds threshold effects on pairs of knobs. Cascade has multiple interacting stages with rounding and saturation. All weights, connections, thresholds and detailed equations are hidden. Sensors may differ within the same world.

Score prediction and design equally. For each phase let E be total squared error of all readings and S the sum of squares of all true readings. For design the judge runs your settings on the true instrument. Phase quality is 0.8 times max(0,1-sqrt(E/max(1,S))) plus 0.2 times the fraction of vectors exactly right. At level L, d = 5 + min(20,2L) and m = 3 + min(6,L). The initial cost allowance is 512.
