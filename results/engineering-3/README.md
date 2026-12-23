# Engineering pilot with separate startup costs

We ran the 40 original programs on their original inputs without asking the models to write new code. Astra 6.3 High scored 65.1% higher on requests in the primary draw and 65.5% higher on the repeat. Opus 5.6 High cost 18.5% less to initialize on both draws. Both models returned all 960 expected trace results.

| Measurement | Astra primary | Opus primary | Astra repeat | Opus repeat |
| --- | ---: | ---: | ---: | ---: |
| Missing offers | 15.60 | 8.36 | 15.66 | 8.36 |
| Report pages | 15.59 | 8.84 | 15.63 | 8.85 |
| Usage billing | 12.77 | 9.17 | 12.83 | 9.19 |
| Replica journal | 13.42 | 8.28 | 13.43 | 8.28 |
| **Request score, higher is better** | **14.29** | **8.66** | **14.33** | **8.66** |
| Only rounds that began without a deadline | 14.57 | 8.71 | 14.61 | 8.71 |
| **Startup cost, lower is better** | **24.07** | **19.61** | **24.07** | **19.61** |

The [judge](../../engineering/judge.mjs) parses and prints the modules without comments. It measures initialization before sending input, then starts the request instruction counter at zero. The request score still charges for memory kept live, deferred work, parsing input, writing replies and saving state. Startup cost combines mean instructions per start and peak extra startup heap per trace. A restart still gets a fresh interpreter.

The agents optimized for the [original rules](../engineering-1/README.md#run-conditions). The [previous replay](../engineering-2/README.md) charged for eager loading on every request. Splitting the phases rewards a different tradeoff. A frequently restarted system can favor cheap initialization, while a long-lived service can favor low request cost. These four tasks cannot establish a general engineering ranking or a production speedup.

Two independent executions produced byte-identical [measurements](measurements.json). Run `python3 results/engineering-3/check.py` to verify the program digests, trace counts, costs and scores against the sealed pilot records. The new difficulty ladder has different workloads and its own scale. This replay covers the original contracts only.
