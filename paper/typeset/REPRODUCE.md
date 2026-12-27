# Reproducing the two completed runs

Use Python 3.10+ with its standard library. From the extracted directory run

~~~sh
python3 -B reports/diagnostics/audit.py
python3 -B paper/typeset/replay.py
~~~

This snapshot includes final answer codes, masked trial indices, Chinese prompts and usage counts. No model access is needed. The two input folders are named deepseek and kimi. The rows of tables/questions_answers.csv follow the scheduled order. An id names a stimulus. Repeat 1 and 2 are two calls, repeat 0 a factual check. The column physical translates a response to X or Y using the displayed label. The check_key applies only to factual questions. X has the higher mean. No person supplied a ground truth choice. The rule_predictions tables give precomputed rule directions. The person column there is the conditional benchmark. Each row is a response, not an independent stimulus set.

The replay script checks completeness, paired materials, the primary diagonal contrasts, presentation-specific tests, control disagreements and single-comparison abstentions. The diagnostics script recreates the exploratory tables. In groups.csv divide T, O, first and jia by 16, high by 32, label_T by 8 and all disagreement counts by 32 (repetition counts were doubled). In subsets.csv A/B denote X first, C/D X second, A/C label X with 甲. Each cell name gives target and other history followed by presentation. Table 5 uses pair_l1, pair_log, max_rejection_l1, log_trace and local. The third of these uses the job rejected when the highest-mean accepted job was chosen. The counterfactual G01_cf was never sent. The type witnesses in groups.jsonl were stored with the materials. Their interpretation as a probabilistic observer and the simpler threshold rule are retrospective. The scripts here are offline reanalyses. Earlier development pilots and the future study are outside this snapshot.
