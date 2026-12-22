# Run FieldBench

Use the repository root as the working directory. Choose how far you want to go.

| Goal | What you need | First command |
| --- | --- | --- |
| Check the two published score tables | Python 3.12 | `python3 -I -S verify.py` |
| Read a challenge | Python 3.12 | `python3 bench.py brief mesh` |
| Try all 24 examples | Python, Linux, Node 24 and npm | [Install the JS runner](#try-a-solver) |
| Compute uncertainty from published numbers | Python and NumPy | [Build the report](#check-the-numbers) |
| Run a study with new authors | A fresh clone, tools below and your own way to call each author | [Prepare a study](#prepare-a-study) |

The published study used 12 tasks, three independent attempts per model and two hidden sets. Opus 5.6 used the same inputs and scoring rules. Its [registration and measurements](results/opus56) are separate from the original four entries. A fresh study gets different inputs. Compare programs on matching inputs.

## Check the numbers

```sh
python3 -I -S verify.py
python3 -I -S verify.py --source ef94a3d
```

The second command requires a Git clone with the full history. It also checks the source files in the original study commit. Both commands read the published numbers without loading the judge or starting any solver. [verify.py](verify.py) multiplies ratios using decimal arithmetic. The judge adds logarithms. Both paths check the same scoring rules.

To compute the intervals, sensitivity checks and raw medians, install the pinned NumPy version or use the full environment below.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "$(grep '^numpy==' requirements.txt)"
python report.py
python report.py --json > analysis.json
python scorecard.py --output my-comparison.html
```

Open `my-comparison.html` locally. Use the first menu to switch areas or tasks and the second to compare two models. The [chart builder](scorecard.py) replaces the data section of [scorecard.html](scorecard.html) in a new file. It refuses to overwrite an existing file. No server is required.

The release includes measurements, hashes and session summaries. It omits private inputs, programs, returned plans, author credentials and conversations. You can audit the aggregation and the links between the files. You need the private archive to recheck what a solver returned or how long it ran. A hash alone cannot prove that a measurement is genuine.

## Try a solver

Use Linux or WSL with `node`, `npm` and `taskset` on the path. The public examples need no model or Python packages.

```sh
npm ci --prefix jscheck --ignore-scripts --no-audit --no-fund
python3 bench.py list
python3 bench.py brief mesh
python3 bench.py starter mesh > solver.js
python3 bench.py run mesh solver.js
python3 bench.py run mesh --control 1
python3 bench.py smoke
```

Edit `solver.js` and run it again. Use `-` as the file name to read from standard input. Omitting the file runs the starter. Each task has two preset alternatives, `--control 1` and `--control 2`. The examples have one input per workload. Their scores are useful for debugging. Tuning against two examples can hurt performance on new inputs.

The starter already works. A small change to a priority rule is enough for a first entry. On the nine tasks that accept plans, a program can save up to eight plans with `submit(plan)`. Save a legal plan early. When the work counter runs out, the evaluator uses the last save. It uses the normal return value on successful completion. An exception or an invalid result still fails. For an exact answer on a speed task, use a bounded algorithm. There are no saves on these three tasks.

## Prepare a study

Use a new checkout for each study. We tested the tools on Ubuntu 24.04 x86-64 under WSL, Python 3.12, Node 24, a JDK with `java` and `javac`, Cargo with Rust, `dpkg-deb` and the GTK 3 runtime. The SameGame generator uses an amd64 Ubuntu package. The setup extracts it under the project. It does not install a system package. Build tools and package downloads need network access during setup.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-deps -r requirements.txt
npm ci --prefix jscheck --ignore-scripts --no-audit --no-fund
python setup_tools.py
python -m unittest discover -s tests
```

Two tests use a study’s calibration cases. They skip in a fresh clone. Run the suite again after `python -m field.prepare` to include the starter replay and both preset variants on every task.

If you use uv, `uv pip install --python .venv/bin/python --no-deps -r requirements.txt` also works. The requirements list contains the packages that the generators use. The no-deps option skips unrelated packages for training and visualization. [setup_tools.py](setup_tools.py) and [arcade/setup.py](arcade/setup.py) check the downloaded archives against fixed SHA-256 hashes and build local tools. Keep `runs/` private.

### Select one timer

- **Published study.** We ran Linux Node 24.22.2 for plans and Windows Node 24.14.0 for speed, with the measurement thread pinned to logical processor 2. Put the checkout on a Windows drive accessible from WSL. Use an x64 Visual Studio developer prompt in the checkout. Run `native\build_cycles.cmd` with the matching Windows Node headers and `x64\node.lib` in the node-gyp cache. You can pass the SDK root as the first argument. Check that `node.exe` works from WSL.
- **Linux study.** Run `python native/build_thread.py` with a C++ compiler and matching Node headers. If needed, pass the directory containing `node_api.h` as an argument. This timer counts thread CPU nanoseconds. The Linux demo can use elapsed nanoseconds without the add-on. Use the thread clock for a study.

A later change added the Linux clock after a short call measured zero on a coarse timer. The original Windows cycle measurements used [the locked source](https://github.com/acorn1010/fieldbench/tree/ef94a3d12e78e4c4050283e357bf98500f628123). Never pool different clocks, machines or Node versions. Quiet the machine before a speed test. Keep the same timer for preparation, practice and grading.

### Lock the design before collecting programs

Edit [study.json](study.json) to identify your models and settings. Give each model a short tag of up to 32 lowercase letters, digits or hyphens. Start with a letter or digit. The names `starter`, `control` and `reference` are reserved.

Keep the task weights and author budget fixed for every model. Record your comparisons and decision rules before seeing scores. If you change the model list, update the study plan and the list of primary pairs in [report.py](report.py). Its two 97.5% intervals assume two primary comparisons. Use a different correction if you change that count.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m field.prepare
python -m field.protocol freeze
python -m field.protocol
```

The preparation step writes the input files and starter results for each split. It also picks a single preset or the starter using practice scores. The lock records the schedule, task text hashes, controls, input hashes, reference hashes, runtime versions and source hashes. The same program will face both workloads on both hidden sets. An interrupted preparation can reuse complete draws. If the draw itself is incomplete, keep the failed archive separate and start a fresh study.

### Collect programs

The benchmark does not open provider sessions or spend money. The operator supplies the authoring harness. The model IDs in this study are the labels the providers returned during collection. Availability can differ by account. With the four example labels a clean run needs 144 fresh sessions. Each row of `runs/field-2/tickets.json` is `[ticket, task, build, model]`. The same position in `prompts.json` holds the exact launch message. Give each fresh session only its own message and the provider settings for its model. Never send the ticket table, other programs or hidden cases.

The default command is for cooperative local use. To give authors a different launcher, pass `--command 'your-launcher'` to `freeze`. Its interface must accept a ticket and one verb. Forward standard input unchanged. The following commands illustrate one session. Replace `TOKEN` with that session's ticket.

```sh
python -m field.desk TOKEN brief
python -m field.desk TOKEN test < draft.js
python -m field.desk TOKEN test < revision.js
python -m field.desk TOKEN keep2
```

The first brief starts the 20-minute clock. Each test returns feedback on the same four practice cases. Use `keep1` or `keep2` to submit the corresponding draft. Alternatively send `save < final.js` once. A final receipt contains the first 12 hex digits of the program's SHA-256 hash. Record the actual model, effort, receipt and any extra tool use. Check the provider record before treating a missing response as a failed attempt.

A session with no final program uses its last practice draft after the deadline. If an author genuinely submitted nothing, confirm that the provider and judge worked before adding an `expired.json` marker in that ticket's submission directory. A provider or host outage is missing evidence. Preserve the draft and restore the run. Never replace a weak answer with a fresh attempt.

The authoring shell and the solver guest serve different purposes. A model with unrestricted shell access can read local files. For untrusted authors, keep the judge on a separate machine and make a broker expose only the assigned ticket and verbs. Isolate guest execution from credentials, sensitive files and network access. The JavaScript checks and work counter alone do not enforce these host restrictions.

### Grade and verify

```sh
python -m field.protocol
python -m field.evaluate seal
python -m field.evaluate controls
python -m field.evaluate models
python -m field.export
python -m field.limits
python -m field.overlap
python -I -S verify.py runs/field-2/numbers
python report.py runs/field-2/numbers
python scorecard.py runs/field-2/numbers --output runs/field-2/comparison.html
```

Seal once after collecting every entry. The CPU judge runs one program at a time. Each measured workload has its own file. After an interruption, restore the same environment and rerun the interrupted grading command. Keep completed files in place. The evaluator checks their program, lock and input hashes. A host watchdog or an inconsistent replay stops the run for investigation.

To speed up grading, you can replace the two commands after `seal` with the following commands. Use up to six workers. Each worker starts a separate Node process.

```sh
python case_workers.py controls --workers 6
python case_workers.py models --workers 6
```

The [parallel runner](case_workers.py) divides a single untimed workload among the workers and restores the original order before scoring. The judge still runs every untimed case twice and checks the plans independently. Speed workloads run alone with all seven timing pairs. Choose the worker count before starting a study and record it with the results.

The optional `field.limits` step computes one optimistic bound for each untimed case. The report checks every valid score against it. These bounds never affect rankings.

The optional `field.overlap` check compares the public examples, calibration, practice and hidden inputs. For five tasks it also tests whether the same graph or machine order appears with different costs. This check preserves node labels. A renamed graph can escape it.

The export checks the plans again and writes numerical records under `runs/field-2/numbers/`. This leaves the published `results/` intact. Archive your private files before changing any software. Some upstream generators draw their own random values, so a seed alone cannot reproduce a study.

## Sources of inputs and checks

| Tasks | Input source | What FieldBench changes |
| --- | --- | --- |
| Reuse distance and durable pages | YCSB 0.17.0 workloads C and A | Convert the operation stream to synthetic keys and batches |
| Network capacity, routes, mesh and resilient network | NetworkX, SciPy sampling and triangulation | Assign weights, requests, labels and cost rules |
| Machine scheduling | JobShopLib | Change size, recirculation and completion cost |
| Workflow recovery | WfCommons Montage and Cycles | Rescale times and simulate restarts |
| Spatial reports and Railway Company | AtCoder AHC043 | Draw distinct commuter lists and add queries or a shorter game with early credit |
| SameGame | Simon Tatham's puzzle generator | Use a move limit and a variant with a bonus every fourth move |
| Apple Incremental | AtCoder AHC058 | Add a shorter game with early credit |

See the [input adapters](field/data.py), [game draws](arcade/cases.py), [task rules](field/tasks.py), [judge](field/judge.py) and [second checker](field/audit.py). The second checker uses the upstream AtCoder scoring tools and a Java SameGame referee for the game rules. The adaptations for the alternate workloads live in this repository. Each upstream project retains its own terms.
