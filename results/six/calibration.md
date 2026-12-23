# Seven-task calibration plan

The two blind method reviews identified missing data on five of seven assignments. Test that gap before another review. Keep the protocol unchanged. The study commitment printed before the first session was `4731b18cc28105d49c76482c59e80f781c88912d2da2f69a635eaf85e8add4f4`.

- Three fresh sessions of the same model and setting each get all seven assignments. Give them the same instructions and starter trees. No clock, execution, practice checks or feedback. Do not substitute a session or select a winner.
- Evaluate all 21 programs, including failures, on two draws at depth three. Run two independent executions of the sealed archive and compare bytes. Check both with the Python reader.
- For each task show the three primary scores and the three repeat scores, counts of completed worlds and order stability. Compare all three session pairs per task. Count ties separately. Use the task mean across sessions and the maximum change for a single program to show sensitivity to inputs.
- Separately test a set of reference programs across eight levels. Show all scores, failures and the late share of points for each task. Report where the last four levels fail to earn a quarter of the total.
- This is a check of the task set and input sensitivity. Three sessions share a model, the assignments share each session, and the second draw shares programs with the first. The sessions have neither practice nor a separate context per task. Do not treat these data as a model ranking, human calibration or replication by another lab.

## Extension after observing the first three levels

All 21 programs produced valid outputs across the first three levels. We then fixed a new [plan](extended-plan.json) for eight levels with a different seed. We verified that all 21 source trees stayed identical. The extension was chosen after the first results. It is a sensitivity check on the same programs. Both study seeds are retired and can be disclosed for reproduction.

Every author was a fresh Astra 6.3 High session. They were asked to read and edit only their own directory. There was no enforced host isolation of author sessions. We kept their submitted code unchanged, including changes to Mingo under its [MIT license](MINGO-LICENSE).
