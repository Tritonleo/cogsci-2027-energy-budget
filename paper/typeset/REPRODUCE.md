# Reproducing the original two runs and both follow-up studies

See SUPPLEMENT.md for earlier pilots, service settings and analytical details that accompany the main text.

Use Python 3.11 or later with its standard library. For the frozen scorer, missing-answer bounds and simulation, also install NumPy (tested with 2.3.5). From the extracted directory run

~~~sh
python3 -B reports/diagnostics/audit.py
python3 -B paper/typeset/replay.py
~~~

This snapshot includes final answer codes, scheduled trial indices, Chinese prompts and usage counts. No model access is needed. The two original input folders are named deepseek and kimi. The rows of tables/questions_answers.csv follow the scheduled order. An id names a stimulus. Repeat 1 and 2 are two calls, repeat 0 a factual check. The column physical translates a response to X or Y using the displayed label. The check_key applies only to factual questions. X has the higher mean. No person supplied a ground truth choice. The rule_predictions tables give precomputed rule directions. The person column there is the conditional benchmark. Each row is a response, not an independent stimulus set.

The replay script checks completeness, paired materials, the primary diagonal contrasts, presentation-specific tests, control disagreements and single-comparison abstentions. The diagnostics script recreates the exploratory tables. In groups.csv divide T, O, first and jia by 16, high by 32, label_T by 8 and all disagreement counts by 32 (repetition counts were doubled). In subsets.csv A/B denote X first, C/D X second, A/C label X with 甲. Each cell name gives target and other history followed by presentation. Supplementary Table S2 uses pair_l1, pair_log, max_rejection_l1, log_trace and local. The third of these uses the job rejected when the highest-mean accepted job was chosen. The counterfactual G01_cf was never sent. The type witnesses in groups.jsonl were stored with the materials. Their interpretation as a probabilistic observer and the simpler threshold rule are retrospective. The scripts here are offline reanalyses. Earlier development pilots are outside this snapshot.

## Example from Table 1

This is a translation of G01-00A. A denotes 甲 and B denotes 乙. The system instruction was “Please answer as instructed.” The exact Chinese text and observed codes are in each questions_answers.csv.

> Each person takes jobs for themselves. Payment depends on the number of samples that pass final inspection. Each job is settled separately and has no effect on the others. The three outcomes listed for each job are equally likely. Both people knew the numbers beforehand. On each occasion each person freely chose between just the two jobs listed for them. Actual outcomes were not recorded.
>
> The past job options were as follows. Pine could yield 50, 145, 209 samples and Orchid 71, 114, 172. Bamboo could yield 53, 154, 215 and Plum 74, 120, 178. Tea could yield 48, 161, 268 and Willow 82, 119, 173. Laurel could yield 55, 126, 194 and Cypress 43, 150, 214.
>
> First, Lin could choose Plum or Pine and Shen Pine or Plum. Both chose Pine. Second, Lin could choose Orchid or Laurel and Shen Laurel or Orchid. Both chose Orchid. Third, Lin could choose Tea or Bamboo and Shen Bamboo or Tea. Both chose Tea. Fourth, Lin could choose Cypress or Willow and Shen Willow or Cypress. Both chose Willow.
>
> Today two jobs are available. A could yield 52, 150, 214 samples. B could yield 73, 119, 173 samples. If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.

Each entry below gives the first answer followed by the repeat, using the original codes. In G01-10A the jobs Lin declined on occasions 1, 2 and 3 were Laurel, Bamboo and Plum. In G01-01A only Shen's record changed from G01-00A. In G01-11A both changed. The question always mentions Lin.

|Record|DeepSeek|Kimi|
|---|---|---|
|G01-00A|甲 甲|甲 甲|
|G01-01A|甲 甲|甲 甲|
|G01-10A|乙 乙|甲 甲|
|G01-11A|乙 乙|乙 甲|

## Reading Table S2

All rules use the target's choices. Let a and b denote an accepted job and the alternative declined on that occasion. Distance is the sum of absolute differences at corresponding ranks. Log distance first takes the log of each yield. For each orientation of today's jobs, take the minimum over occasions of the distance from a to the first job plus the distance from b to the second. Predict the first job in the lower-cost orientation.

For max_rejection_l1, find the highest-mean a, take its b, and predict the job closest to **b** by raw distance. For log_trace, consider only the first two occasions. Find the b with larger mean log yield. Predict the job whose mean log yield is closest to that of the associated **a**. For local, predict Y if some b dominates X and its a has a lower mean than X. Predict X otherwise. This last rule differs from one_step, which looks for a dominance relation on both sides and can abstain. The expected Kimi count in a conflict subset with x and y benchmark trials in the two directions is (326x + 268y)/384. It is a descriptive reference calculated from the full data.

## Diagnostic study

Read reports/probe/METHODS.md for the task, rule definitions and prospective decision thresholds. The materials are constructed. All 296 positions belong to one additional service configuration run. The observation table is reports/probe/results/answers.csv. The accompanying questions.md is the pre-collection review copy, which is why its original heading describes the questions as unsent. 294 rows contain a trimmed final code, completion status and token counts. Two incomplete streams are marked unknown with blank answer and usage fields. For those rows upper_micro is a maximum reserve, not an observed charge. The factor denotes the price period. Divide estimate_e8 by 100 million for the cache-adjusted CNY estimate and upper_micro by one million for a conservative uncached estimate. These are not invoices.

From the same directory, run the following offline checks. No access keys, network or collection code are needed.

~~~sh
d=offline/data/new/probe
python3 -B "$d/validate.py"
python3 -B "$d/replay_probe.py"
python3 -B "$d/compare_previous.py"
~~~

The first program parses the actual Chinese questions. The second recomputes counts from labels and yields, recreates the descriptive tables and validates missingness. The third tests the Y-based rule retrospectively on the original two services. Each X column in conditions.csv counts X answers out of 16. In groups.csv the denominator is two. Changes count discordant repeat pairs. In names.csv delta averages the two directions of changing only the final question. These observations overlap with the core experiment. The repeats and conflicts tables are descriptive. The all rows overlap the subsets. No decision threshold was added after collection began.

To regenerate the schedule and materials run design.py in that same program folder. The frozen scorer rejects the incomplete observed batch. The bounds script verifies that rejection and runs the unchanged scorer on all four hypothetical assignments in temporary files. The hypothetical labels in bounds.csv are not observations. Observed X and Y counts use available answers only. T_lower and T_upper are logical bounds over all completions, not confidence intervals. The marginal shifts in exploratory.csv are post hoc. Positive delta means that the proportion predicting X is higher before the indicated change. The sensitivity analysis and design simulations require NumPy (tested with 2.3.5). Both scripts locate their inputs relative to the extracted directory tree. Execution with Python 3.11 or newer is recommended.

~~~sh
python3 -B "$d/bounds.py"
python3 -B "$d/simulate.py"
~~~

The simulation is conditional on valid responses and passing the factual check threshold. The best_reference column includes the indistinguishable Y-based rule, and best_near includes both raw and log distances. Service-generated reasoning, private account records and request identifiers are excluded. This snapshot can reproduce the comparisons from final answers, but cannot reproduce the provider's sampling process.

## Exploratory checks of diagnosticity and repetition

After running the scripts above, execute

~~~sh
python3 -B reports/stability/audit.py
python3 -B paper/typeset/evidence.py
~~~

The first script pairs the actual responses and writes tables under reports/stability. It keeps undecided pairs separate. The second checks the two proposed utility types, all edited comparisons for both workers, the 256 core records including the two missing answers, and the pooled sign of the shift in each payoff set. Both scripts are retrospective. The comparison pools equally over the two yield versions, both histories of the other worker and both repetitions. The two extra questions per set that change the queried name are excluded from the core analysis. Both people's pairings change together here.

In the first study, each type gives utility 10x + w min(x,k) to yield x. In the diagnostic study, each set and type instead gives x plus the sum of the bonuses whose cutoffs are at most x. The bonuses are in offline/data/new/probe/groups.json. For N01, type 1's summed utilities are 702 for Pine, 739 for Willow, 697 for Apricot and 701 for Cypress. Subtracting the forgone utilities yields the two margins in the text. Division by three gives expected utilities. Menus are treated as independent of type, and the likelihood calculation assumes a common, constant and independent probability of choosing the lower-ranked job. Changing those assumptions could change the likelihood ratio.

In the core design each target history occurs equally often. With two answers per prompt, write R for the proportion with different answers and B for the proportion opposed to the benchmark twice. Benchmark agreement is 1 − R/2 − B, so T equals 1 − R − 2B. This is an accounting identity for balanced, completed binary observations. Use the four hypothetical completions for this calculation. Report observed changes as 36/126 in the core or 42/142 with the name variants. The identity does not imply separate causal processes.

## Experiment 3. Attribution of the counterexample

Read reports/attribution/METHODS.md for the procedure, an English example, hypotheses, error model and prospective rules. The three observation files in reports/attribution/results preserve the complete planned schedule. A missing answer has a blank code. The column physical maps the displayed label to the higher-mean job X or higher-minimum job Y. The anonymous tree changes directory names only in the analysis code. These commands validate the printed materials, replay the frozen scorer and independently recompute the tables from the codes.

~~~sh
d=offline/data/new/last
python3 -B "$d/validate.py"
python3 -B "$d/score_last.py" reports/attribution/results/answers.csv
python3 -B reports/attribution/audit_last.py
python3 -B reports/attribution/crosscheck.py
~~~

The last command re-parses the Chinese histories and checks the original mean threshold and other rules across the DeepSeek studies. Its exploratory_rows and exploratory_rules tables are retrospective. In the final study the subset both pools main and controls.

The fields common to the scorer and summary.json must agree. The latter also carries the dispatch count, stop reason and costs. To regenerate materials and prospective simulations in a disposable copy, first run payoffs.py, materials.py and validate.py from the last program directory, then simulate_last.py with NumPy 2.3.5. The earlier offline_only.csv is an unused design included to verify the material audit.

In tables/pairs.csv the pair gives the two jobs in chronological round order, with ? for missing codes. In cells_by_subset.csv Xlo and Xhi bound the proportion forecasting X, Rlo and Rhi the repeat disagreement rate. Only the all rows are pooled. The jia and yi subsets denote the label of X, and first and second denote its position. The separate strata overlap. Logical bounds use planned denominators and include every unknown or unissued slot. The optional completions table lists hypothetical assignments to missing answers in schedule order when at most four slots are absent. No assignment is used as observed data. The old control contrasts cannot be pooled with either new history contrast.

Costs use CNY. For known usage with price factor f, uncached input n, cached input c and generated tokens o, the estimate is f times (n + .02c + 4o) per million. The input column includes cached tokens. Divide estimate_e8 by 100 million and upper_micro by one million. The upper estimate counts all input at the uncached rate, includes reserves on unresolved calls and uses the higher price for calls crossing a price boundary. The spending guard always uses factor 2 and no cache discount. The maximum outstanding budget occupation includes all then-pending calls. The anonymized files support checking costs from usage. Provider billing and precise dispatch times are private.

## Checks added during revision

Run the following command in the extracted directory after the checks above.

~~~sh
python3 -B paper/typeset/revision_checks.py
~~~

It deletes all upward crossings and checks reachability for both sets of materials. It also verifies the new numerical example, Kimi within-set contrasts, the direction of every threshold conflict, both Figure 2 series and repeat-call prefix cache counts. All are offline diagnostics. No decision rule or response was altered.

The same script joins reports/terms/terms.csv to Experiment 2 final codes on stimulus and repeat. A 1 marks a term family present at least once in the provider-returned text. The 254 rows contain no text or service metadata. The table allows independent recalculation of co-occurrence and switches from indicators. The supplement gives the search dictionary. Private source streams are excluded.
