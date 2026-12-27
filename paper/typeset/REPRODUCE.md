# Reproducing the original two runs and the diagnostic study

Use Python 3.10+ with its standard library. From the extracted directory run

~~~sh
python3 -B reports/diagnostics/audit.py
python3 -B paper/typeset/replay.py
~~~

This snapshot includes final answer codes, scheduled trial indices, Chinese prompts and usage counts. No model access is needed. The two original input folders are named deepseek and kimi. The rows of tables/questions_answers.csv follow the scheduled order. An id names a stimulus. Repeat 1 and 2 are two calls, repeat 0 a factual check. The column physical translates a response to X or Y using the displayed label. The check_key applies only to factual questions. X has the higher mean. No person supplied a ground truth choice. The rule_predictions tables give precomputed rule directions. The person column there is the conditional benchmark. Each row is a response, not an independent stimulus set.

The replay script checks completeness, paired materials, the primary diagonal contrasts, presentation-specific tests, control disagreements and single-comparison abstentions. The diagnostics script recreates the exploratory tables. In groups.csv divide T, O, first and jia by 16, high by 32, label_T by 8 and all disagreement counts by 32 (repetition counts were doubled). In subsets.csv A/B denote X first, C/D X second, A/C label X with 甲. Each cell name gives target and other history followed by presentation. Table 5 uses pair_l1, pair_log, max_rejection_l1, log_trace and local. The third of these uses the job rejected when the highest-mean accepted job was chosen. The counterfactual G01_cf was never sent. The type witnesses in groups.jsonl were stored with the materials. Their interpretation as a probabilistic observer and the simpler threshold rule are retrospective. The scripts here are offline reanalyses. Earlier development pilots are outside this snapshot.

## Diagnostic study

Read reports/probe/METHODS.md for the task, rule definitions and prospective decision thresholds. The materials are constructed. All 296 positions belong to one additional service configuration run. The observation table is reports/probe/results/answers.csv. Each row contains a trimmed final code, completion status and token counts. The factor denotes the price period. Divide estimate_e8 by 100 million for the cache-adjusted CNY estimate and upper_micro by one million for a conservative uncached estimate. These are not invoices.

From the same directory, run the following offline checks. No access keys, network or collection code are needed.

~~~sh
d=offline/data/new/probe
python3 -B "$d/validate.py"
python3 -B "$d/replay_probe.py"
python3 -B "$d/compare_previous.py"
~~~

The first program parses the actual Chinese questions. The second recomputes counts from labels and yields, checks them against frozen_score.json and recreates the diagnostic tables. The third tests the Y-based rule retrospectively on the original two services. Each X column in conditions.csv counts X answers out of 16. In groups.csv the denominator is two. Changes count discordant repeat pairs. In names.csv delta averages the two directions of changing only the final question. These observations overlap with the core experiment. The repeats and conflicts tables are descriptive. The all rows overlap the subsets. No decision threshold was added after collection began.

To regenerate the schedule and materials run design.py in that same program folder. A separate scoring implementation and the design simulations require NumPy (tested with 2.3.5). Both scripts locate their inputs relative to the extracted directory tree. Execution with Python 3.11 or newer is recommended.

~~~sh
python3 -B "$d/score.py" reports/probe/results/answers.csv
python3 -B "$d/simulate.py"
~~~

The simulation is conditional on valid responses and passing the factual check threshold. The best_reference column includes the indistinguishable Y-based rule, and best_near includes both raw and log distances. Service-generated reasoning, private account records and request identifiers are excluded. This snapshot can reproduce the comparisons from final answers, but cannot reproduce the provider's sampling process.
