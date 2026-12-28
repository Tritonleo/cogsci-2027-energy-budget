# Additional analyses and procedural details

These sections retain the earlier pilots, service details, signed contrasts, proof and conflict analyses for Experiment 1 and its replication. Tables S1 and S2 below correspond to the model diagnostics in reports/diagnostics. X and Y denote the jobs with the higher mean and higher minimum, respectively. The equation below uses R for mean within-prompt disagreement in the two conditions.

## Study history and services

Earlier pilots shaped the design. We excluded one provider's Qwen responses from the present evidence after observing comprehension failures of unknown origin. Kimi answered “cannot determine” on 11/12 initial conditional questions in an early pilot. DeepSeek lost 10/12 free predictions to truncation. In a limit diagnostic 4/12 were valid at 16,384 tokens and 12/12 at 65,536, with one of two repeats changing at the larger limit. A subsequent five-outcome DeepSeek pilot failed its continuation criteria. Only 6/8 majorities followed the benchmark and 3/8 prompts elicited unanimous answers. We changed wording, payoffs, paths and design together. No pilot data enter the tests.

After loss of an earlier review copy, we rebuilt the materials from the design record and verified seeds, draws, predictions and schedule. Byte identity with that copy is unknown. We froze the exact materials, code and criteria before collection. We decided to replicate with Kimi after seeing DeepSeek's results and froze that protocol separately. Both freezes used version control without third-party registration.

On December 27, 2026, both official services received identical prompts in the same order at different times. Blocks of four predictions covered the four histories for a set and presentation in rotating order. Factual checks were interleaved. First responses occupied positions 1–400, repeats 401–800, with at most four concurrent requests. We paused Kimi every 200 requests to check usage and truncation.

Both used low reasoning effort and a 65,536-token output limit. DeepSeek Flash (deepseek-flash, listed as DeepSeek-V4.1-Flash-1214) used top-p 1 with temperature unspecified. The domestic Kimi K3.1 Pro service used fixed defaults of top-p .95 and temperature 1. Mean prediction lengths including reasoning were 6,991.5 and 1,498.7 tokens, respectively. Token counts need not measure comparable computation. Caching occurred and server-side sampling independence was unknown. We scored final codes only.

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

Requiring the crossing rejection also to dominate X yielded the same predictions. Both crossing rules matched 760/768 and 594/768 responses, exactly like the benchmark. All log-distance conflicts favored X under the benchmark. Raw-distance conflicts came solely from four near-copy sets. Kimi's 33 versus 31 split there is inconclusive (Table S2).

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
