# Additional analyses and procedural details

These sections retain the earlier pilots, service details, signed contrasts, proof and conflict analyses for Experiment 1 and its replication. Tables S1 and S2 below correspond to the model diagnostics in reports/diagnostics. X and Y denote the jobs with the higher mean and higher minimum, respectively. The equation below uses R for mean within-prompt disagreement in the two conditions.

## Study history and services

Earlier pilots shaped the design. We excluded one provider's Qwen responses from the present evidence after observing comprehension failures of unknown origin. Kimi answered “cannot determine” on 11/12 initial conditional questions in an early pilot. DeepSeek lost 10/12 free predictions to truncation. In a limit diagnostic 4/12 were valid at 16,384 tokens and 12/12 at 65,536, with one of two repeats changing at the larger limit. A subsequent five-outcome DeepSeek pilot failed its continuation criteria. Only 6/8 majorities followed the benchmark and 3/8 prompts elicited unanimous answers. We changed wording, payoffs, paths and design together. No pilot data enter the tests.

After loss of an earlier review copy, we rebuilt the materials from the design record and verified seeds, draws, predictions and schedule. Byte identity with that copy is unknown. We froze the exact materials, code and criteria before collection. We decided to replicate with Kimi after seeing DeepSeek's results and froze that protocol separately. Both freezes used version control without third-party registration.

On December 27, 2026, both official services received identical prompts in the same order at different times. Blocks of four predictions covered the four histories for a set and presentation in rotating order. Factual checks were interleaved. First responses occupied positions 1–400, repeats 401–800, with at most four concurrent requests. We paused Kimi every 200 requests to check usage and truncation.

Both used low reasoning effort and a 65,536-token output limit. DeepSeek Flash (deepseek-flash, listed as DeepSeek-V4.1-Flash-1214) used top-p 1 with temperature unspecified. The official Kimi K3.1 Pro service used fixed defaults of top-p .95 and temperature 1. Mean prediction lengths including reasoning were 6,991.5 and 1,498.7 tokens, respectively. Token counts need not measure comparable computation. Caching occurred and server-side sampling independence was unknown. We scored final codes only.

Relabeling can affect model judgments (Zheng et al., 2024). Nearly equal disagreement rates under relabeling and repetition can conceal a directional bias. With stable X probabilities p and q and independent draws, disagreement across prompts is C = p(1−q) + q(1−p). Mean disagreement within prompts is R = p(1−p) + q(1−q). Subtracting gives

$$C − R = (p−q)².$$

A uniform shift of 6.25 points would add just 0.39 points of disagreement. Kimi predicted X on 233/384 trials when labeled 甲 and 209/384 when labeled 乙. Most of the difference arose in history 1 (69 vs. 47 of 192).

**Table S1. Exploratory signed differences in points and two-sided set-level sign-flip tests. X share is relative to 50%. The other contrasts compare probabilities of X.**

|Contrast|DeepSeek|p|Kimi|p|
|---|---:|---:|---:|---:|
|X share|0.00|1.000|+7.55|.027|
|X first vs. second|+0.52|.688|+7.29|.049|
|X labeled 甲 vs. 乙|−0.52|.688|+6.25|.064|
|Other history 0 vs. 1|+1.56|.031|+3.13|.402|

Kimi followed the benchmark more often in history 0 than 1 (84.9% vs. 69.8%). Mean yield covaries with other properties of X. DeepSeek's other-worker effect was positive in six sets and zero in eighteen. Table S1 gives unadjusted tests. Holm (1979) adjustment across all eight gave p values ≥ .214, leaving bias unresolved.

### Why additional examples can fail

The ambiguity has a directional structure. Consider a path from Y to X ending with strict dominance over X. Suppose no past job has X's mean. The path starts below that mean and must reach a job above it before its last step. Dominance can only decrease the mean along the path. The first upward crossing must therefore be an observed choice of a lower-mean job over a higher-mean alternative. Every such path to X from Y triggers the rule.

The converse fails. Change Tea alone to 70, 161, 182. The history-0 argument through Pine and Plum is intact, but Tea now totals 413, below X's 416, and was chosen over Bamboo at 422. The likelihood ratio is unchanged and the rule switches to Y. This mathematical example was never administered. It illustrates how to separate the accounts by changing a comparison outside the argument for X.

### Other shortcuts

We also examined prespecified alternatives. Past examples can support generalization by similarity (Karlsson et al., 2007). Our distance rule matches accepted and declined jobs to today's two jobs in whichever orientation minimizes summed absolute rank-wise differences across all historical pairs. A variant uses log yields. Two further rules match the rejection paired with the highest-mean acceptance or use mean log yields to select an anchor among the first two rejections (details in the supplement).

**Table S2. Conflict trials for prespecified rules. X/Y gives counts by benchmark direction. DS and K count responses favoring the benchmark. E gives Kimi's expected count from its two overall history-specific agreement rates.**

|Rule|Sets|X/Y|DS|K|E|
|---|---:|---:|---:|---:|---:|
|Pair distance|4|32/32|63|33|49.5|
|Log distance|3|48/0|47|43|40.8|
|Paired rejection|4|0/64|64|48|44.7|
|Mean log anchor|17|240/48|285|235|237.3|
|Local dominance|0|0/0|—|—|—|

Requiring the crossing rejection also to dominate X yielded the same predictions. Both crossing rules matched 760/768 and 594/768 responses, exactly like the benchmark. All log-distance conflicts favored X under the benchmark. Raw-distance conflicts came solely from four near-copy sets. Kimi's 33/64 benchmark responses on these conflicts fall below the descriptive reference of 49.5. Within the same sets Kimi matched the benchmark on 51/64 nonconflict trials. The table below gives the full post hoc comparison. Each cell uses 16 responses from eight prompts. The conflict occupies one entire target history within each set.

|Set|Benchmark on conflicts|Matches on conflicts|Matches on nonconflicts|
|---|---|---:|---:|
|G01|X|14|6|
|G02|Y|5|16|
|G04|Y|8|15|
|G08|X|6|14|

Three sets show lower agreement on conflicts, one the reverse. This is compatible with interference from a similar exemplar, but a history-specific set effect can also produce it. The 49.5 reference uses the same observations in estimating Kimi's two marginal rates. The 64 responses are clustered in only four sets. We use neither comparator as an independent null sample.

## Experiment 2. What the transfer test can distinguish

Deleting every observed upward crossing removes every path from Y to X in 48 original and 64 transfer set-by-history combinations, counting distinct manipulations but excluding other-worker variants. The original materials have no ties at the mean of X, nor do the new transfer sets. The property generalizes to any scalar score that ranks X above Y, strictly respects dominance and assigns no past job the score of X. Since the final step into X is dominance, the path reaches a score strictly above that of X. The first upward crossing must be a choice. This necessity says nothing about how often a choice also crosses the threshold in a history implying X.

All 64 core trials on which the threshold and benchmark disagreed were X trials under the benchmark. Forty-eight forecasts favored X and 16 favored Y. A default toward X could also yield majority agreement within this subset. None of these contrasts measures accuracy against a worker's realized future choice.

The criteria in the methods were fixed operational thresholds. A difference of 50 percentage points in the two principal conditions retains about half of the originally observed target effect. A lower minimum of 25 points was set for each individual intervention to require directional transfer throughout. These criteria are study-specific and do not define general significance cutoffs.

For Figure 2, the order of conditions corresponds to 00, 10, 01 and 11 in the cue manipulation fields. The history-0 numbers of X responses were 32, 32, 19 and 16 of 32 each. In history 1 the observed counts were 21/32, 19/32, 9/31 and 10/31. For the two incomplete cells, the interval endpoints divide the observed number of X responses and that number plus one by 32. No observation was imputed. The intervals quantify missingness only.

## Experiment 2. Terms in returned explanations

In an exploratory check after scoring, we searched the reasoning field of each normally completed core response. We joined text fragments in their original order and counted the presence of each term family once per response. We excluded the 32 name variants, eight factual checks and two core attempts without a final answer. We counted negated mentions as well as affirmative ones. The terms were chosen after observing the behavioral results.

* Mean terms comprised 均值, 平均, 期望, mean, average, expected value, expected payoff and EV.
* Dominance terms comprised 支配, 占优, dominance, dominant, dominate, dominates, dominated, dominating and FOSD.
* Transitivity terms comprised 传递性, 传递律, 传递关系, transitive and transitivity.

We used substring matching for Chinese and case-insensitive matching with ASCII word boundaries for English. The final codes were scored separately.

|Final forecast|Responses|Mean terms|Mean and dominance terms|All three families|
|---|---:|---:|---:|---:|
|X|158|158|156|100|
|Y|96|96|93|66|
|Total|254|254|249|166|

Both responses mentioned mean and dominance in 36/36 pairs with a forecast change and 85/90 pairs with the same forecast. The other two prompts each had one valid response. The unit for the table is a response. The unit for the repetition comparison is a complete pair. For the terms and codes used in these counts, see reports/terms/terms.csv and reports/probe/results/questions_answers.csv in the replication package.

## Repeat disagreement at an API endpoint

We compared each complete pair of identical prompts using the final code and the number of cached input tokens reported on its second call. This is a retrospective check. The three samples comprise 384 original DeepSeek prompts, 126 complete transfer core prompts and 128 new prompts in Experiment 3. We exclude the name variants, old controls and two incomplete pairs. All 638 second calls reported 128 cached input tokens, fewer than the input length in every case. No contrast of hit counts across these groups is available.

[The provider's documentation](https://api-docs.deepseek.com/guides/kv_cache/) describes input prefix reuse with newly generated outputs. Neither shared outputs nor independent draws follow from a cache hit. For two binary responses with equal marginal X probability p and covariance c, disagreement equals 2p(1−p) − 2c. Positive covariance reduces disagreement relative to independent draws, negative covariance increases it. The sign is unknown. The observed proportions are not established lower bounds. The [change log](https://api-docs.deepseek.com/updates/) reports an update to the Flash alias on December 14, 2026. We have no run-level evidence for a change in backend version during these experiments.

## Experiment 3. Complete results

**Table S3. Forecasts of X and repeats by cell.** The two digits mark contrary examples for the target and other worker, in that order. N and F denote near and far. G0 and G1 denote the original target histories. Each row contains 16 prompts presented twice. A pair records jobs in chronological order.

|Cell|X first round|X second round|XX|XY|YX|YY|Disagreements|
|---|---:|---:|---:|---:|---:|---:|---:|
|N00|16|16|16|0|0|0|0|
|N01|16|16|16|0|0|0|0|
|N10|15|15|14|1|1|0|2|
|N11|16|15|15|1|0|0|1|
|F00|16|16|16|0|0|0|0|
|F01|16|16|16|0|0|0|0|
|F10|16|16|16|0|0|0|0|
|F11|16|16|16|0|0|0|0|
|G0|16|16|16|0|0|0|0|
|G1|0|0|0|0|0|16|0|

All 320 responses were valid. No answers were imputed. Every lower and upper bound over missing responses coincides with the observed value. All three prerequisites passed. The two one-sided comparisons each had two positive differences, 14 ties and no negative differences across sets. Raw p = .25 and Holm-adjusted p = .50 for each. The near minus far differences were .0625 for direction and .125 for repeat disagreement. Only the near contrasts were tested. See reports/attribution/METHODS.md for the prespecified simulation, eligibility and error assumptions.

In L07-N10 the answers 甲 and 乙 corresponded to X and Y. In L08-N10 the same two codes corresponded to Y and X. In L02-N11 the codes 乙 and 甲 corresponded to X and Y. The other 125 new pairs were XX. In the translated L01 example both rounds in both conditions N01 and N10 elicited 甲.

The five predictions in the methods table matched 253, 131, 67, 195 and 191 of 256 new answers, respectively. The nearest pair for the target predicted Y in N10 and N11. In a retrospective cross-check the original mean threshold and its local variant agreed with the benchmark on all 320 trials, including every old prompt. Always choosing X agreed with only 32/64 old answers. The old stimuli were reused. The observed codes also matched those collected earlier on these same prompts.

**Table S4. Estimated costs in CNY from reported token counts.** All calls used the lower price period. Input includes cache hits. The last column prices all inputs as cache misses. No unresolved charge reserves remained. These amounts are estimates, not provider invoices.

|Round|Responses|Input|Hits|Output|Estimate|Uncached|
|---|---:|---:|---:|---:|---:|---:|
|1|160|57,504|7,168|947,080|3.83879936|3.845824|
|2|160|57,504|20,480|988,964|3.99328960|4.013360|
|Total|320|115,008|27,648|1,936,044|7.83208896|7.859184|
