# Benchmark comparison, 2026-12-22

We want to distinguish capable agents as they improve. This is a methods review. The external evidence comes from published protocols accessed on the web. We ran local code under Linux on WSL with Node 24.22.2. We did not rerun other labs' models or games. Public benchmarks may be recognizable even without names.

## Review rules fixed before scoring the candidate

Each reviewer gets short descriptions without benchmark names, paths, authors, prior grades or the intended winner. Builders cannot score. Record suspected recognition, disagreements and limitations. Give each dimension 0 to 20, where 10 is useful with major limits, 15 strong with limits, and 20 exceptional with demonstrated evidence. Add the five scores. A convincing lead needs two fresh reviewers each placing the candidate at least two points above every rival on each dimension. Retain ties and losses. A change of reviewer alone is not evidence of improvement.

- H measures headroom for more capable agents.
- I measures protection against shortcuts and leakage.
- R measures repeatability.
- T measures breadth and transfer to real work.
- V measures validation against people, independent samples and external results.

## Initial review

| Instrument and evidence | H | I | R | T | V | Total | Key limitation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| [SWE-bench Pro v2](https://labs.scale.com/leaderboard/swe_bench_pro_public_v2) | 13 | 13 | 17 | 17 | 14 | 74 | Fixed tests on public code |
| [ARC-AGI-3](https://docs.arcprize.org/theory/intro-to-games) | 14 | 15 | 16 | 10 | 15 | 70 | Transfer outside games |
| [RE-Bench](https://metr.org/blog/2024-11-22-evaluating-r-d-capabilities-of-llms/) | 15 | 10 | 12 | 15 | 17 | 69 | Few tasks and manual audits |
| [FrontierCS 2](https://frontier-cs.org/) | 16 | 11 | 13 | 16 | 12 | 68 | Exposure to published papers |
| [FieldBench 4](../edition-4/README.md) | 14 | 15 | 15 | 13 | 10 | 67 | No human calibration |
| [MLE-bench](https://github.com/openai/mle-bench/) | 12 | 9 | 12 | 15 | 14 | 62 | Public competition solutions |
| [FieldBench 5](../frontier-2/README.md) | 14 | 14 | 18 | 8 | 7 | 61 | Two tasks and two models |
| [Humanity's Last Exam](https://lastexam.ai/) | 11 | 10 | 15 | 10 | 14 | 60 | Limited interaction |

The first reviewer recognized the competition, exam, research engineering, interactive games and software repair benchmarks. They reported no recognition of either in-house entry. The largest gaps were external validation and breadth. These are subjective scores. They cannot establish a universal winner.

## Technical gates

Use existing measurements to compare scoring rules before evaluating a new draw. Require that failures never improve later credit, all programs face the same levels, and the last four of eight levels can account for at least a quarter of the points on a competent control. Measure reliability separately. Validate altered workloads, replay, missing programs and altered reports. Keep the pilot separate from the new evaluation. Do not optimize for a particular model order.

## First paired review

Two fresh agents got the same eight descriptions with different letters and orders. Edition 6 replaced Edition 5 in the panel. Neither reviewer got the initial scores, candidate identity, source links or requested outcome. The [review script](review.py) prints the actual packets with argument `a` or `b` and checks the margins with no argument.

| Benchmark | A marks, H I R T V | B marks, H I R T V | A | B | Mean |
| --- | --- | --- | ---: | ---: | ---: |
| SWE-bench Pro v2 | 15 15 18 17 16 | 15 16 18 18 15 | 81 | 82 | 81.5 |
| FrontierCS 2 | 18 14 14 17 14 | 18 14 15 18 14 | 77 | 79 | 78 |
| RE-Bench | 17 12 13 15 18 | 18 13 12 17 18 | 75 | 78 | 76.5 |
| ARC-AGI-3 | 17 17 18 10 17 | 17 16 17 8 16 | 79 | 74 | 76.5 |
| FieldBench 4 | 16 15 17 15 13 | 17 16 17 15 10 | 76 | 75 | 75.5 |
| FieldBench 6 | 17 16 17 16 6 | 18 15 17 16 6 | 72 | 72 | 72 |
| MLE-bench | 14 11 13 16 15 | 16 13 13 17 16 | 69 | 75 | 72 |
| Humanity's Last Exam | 11 12 18 9 14 | 12 12 18 10 15 | 64 | 67 | 65.5 |

Both reviewers recognized the likely descriptions of the exam, data science competitions, interactive games and research engineering tasks. A also suspected the software maintenance and research code descriptions. Neither reported recognizing FieldBench. The coordinator wrote the cards. Reviewers were separate sessions of the same model family, so their errors can be correlated. These scores measure the evidence in short briefs. Readers should check the cited protocols.

Both gave FieldBench 6 six points for validation. They wanted evidence that the full set separates strong agents. The first panel prompted the [fresh calibration](calibration.md). The human comparison remains an important difference. RE-Bench measured experts under comparable conditions. Here, a reference program shows feasibility only.

## Second paired review

Two more reviewers received fresh labels and orders. We updated the description of FieldBench 6 with the new three-session calibration and reproducible submissions. All other briefs and the scoring instructions stayed fixed. Arguments `c` and `d` to the script print these packets. Reviewers did not receive the later eight-level sensitivity check.

| Benchmark | C marks, H I R T V | D marks, H I R T V | C | D | Mean |
| --- | --- | --- | ---: | ---: | ---: |
| SWE-bench Pro v2 | 16 16 18 18 16 | 14 16 18 18 13 | 84 | 79 | 81.5 |
| FrontierCS 2 | 19 14 15 18 15 | 18 15 16 17 14 | 81 | 80 | 80.5 |
| RE-Bench | 19 12 14 17 18 | 18 12 12 17 19 | 80 | 78 | 79 |
| FieldBench 6 | 17 15 18 16 9 | 18 16 18 17 8 | 75 | 77 | 76 |
| ARC-AGI-3 | 17 17 18 10 16 | 16 17 17 8 14 | 78 | 72 | 75 |
| FieldBench 4 | 17 15 16 15 13 | 16 15 16 15 11 | 76 | 73 | 74.5 |
| MLE-bench | 14 12 13 16 15 | 14 12 12 16 15 | 70 | 69 | 69.5 |
| Humanity's Last Exam | 12 12 18 10 14 | 11 12 18 10 13 | 66 | 64 | 65 |

Both reviewers recognized descriptions of the exam, competition, games and research engineering tasks. C also recognized the software maintenance family. Neither identified FieldBench. C interpreted the ordering result as task ordering. It actually measures ordering of programs within tasks. We retained the review. Short summaries and partial recognition limit the comparison.

**The candidate did not win.** Repeatability tied the best marks. Independent validation trailed the strongest comparator by nine and eleven points. The 72 and 76 averages came from different reviewers. They cannot establish a four-point gain caused by the changes. Both panels identified the same remaining gap. Another review of the same evidence would do little to answer it.

A stronger test requires an independently run, multi-model study on all seven tasks with matched human attempts and new private inputs. Use the same judge and publish failures, uncertainty across authors and order changes across workloads. Keep this comparison fixed until that evidence is available.
