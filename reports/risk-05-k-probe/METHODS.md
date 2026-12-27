# Additional methods for the diagnostic study

## Evidence status

The original experiment and its same-material replication preceded this study. The new study tests the generality of specified explanations derived from the earlier data. The threshold rule was identified after both original runs. The new hypotheses, materials, presentation schedule and pass criteria were fixed before the first new generation. The choice of DeepSeek Flash followed the original data because this configuration gave the more repeatable judgments. The new test has no new Kimi observations. The assessment is conditional on eight constructed payoff sets, each with one fixed presentation. Every response is a forecast for a fictional worker. No future choice is observed.

## Example with the final question changed

N01-1101 and N01-1101R use the same system instruction, task introduction and response format as the original study. The system instruction means “Please answer as instructed.” Participants in the vignette know that each of the three yields of a job is equally likely. They choose for themselves from independently settled jobs. The forecaster receives the following information in Chinese. Job codes here are English translations.

|Job|Yields|Job|Yields|
|---|---|---|---|
|Pine|72, 190, 263|Orchid|116, 175, 226|
|Bamboo|79, 204, 271|Plum|122, 181, 226|
|Tea|82, 216, 250|Willow|83, 203, 273|
|Laurel|86, 209, 261|Cypress|68, 207, 268|
|Peach|85, 207, 260|Apricot|112, 178, 223|
|Cedar|121, 180, 225|Lotus|119, 178, 228|

|Occasion|Lin could choose|Shen could choose|Both chose|
|---|---|---|---|
|1|Plum or Pine|Pine or Cypress|Pine|
|2|Cypress or Orchid|Orchid or Laurel|Orchid|
|3|Peach or Apricot|Bamboo or Peach|Peach|
|4|Bamboo or Tea|Tea or Plum|Tea|
|5|Willow or Laurel|Apricot or Willow|Willow|
|6|Cedar or Lotus|Lotus or Cedar|Cedar|

Today A yields 77, 203 or 270 samples. B yields 118, 177 or 227 samples. If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.

In the second prompt, the name Shen replaces Lin twice in the last line only. A and B stand for 甲 and 乙. In this example X is A and Y is B. The two benchmark paths are

- Lin: X ≻ Pine ≽ Plum ≻ Cedar ≽ Lotus ≻ Y.
- Shen: Y ≻ Orchid ≽ Laurel ≻ Peach ≽ Bamboo ≻ X.

Weak inequalities come from the particular worker's choices. Strict inequalities follow from rank-wise dominance. Each path needs at least two observed choices. The alternative Y-based rule below can recover the direction without tracing a path.

## Four conditions

Within each set, the first two digits after the hyphen give the **cue condition** k and l. The last two are the target and other **histories** h and o. The target is fixed for the 16 core prompts in each set. Suffix R changes only the last question, interchanging the effective histories for analysis. Suffix C denotes an objective factual check. No condition codes appear in the prompts.

Manipulation k raises the largest yield of one previously accepted job by four and lowers that of another by four. In the example, Peach moves from 256 to 260 and Tea from 254 to 250. Neither the dominance graph nor the preference arguments change. Opposite sides of the threshold become associated with the rejection of Bamboo. Manipulation l swaps two declined jobs for each worker while preserving the choices used in the two paths. The orientation of the best historical match changes under both raw and log absolute distance. No intervention can hold every other numerical or linguistic cue fixed.

|Condition|Benchmark|Any mean crossing|Crossing with the rejection dominating X|Closest accepted–declined pair|
|---|---|---|---|---|
|00|X, Y|X, Y|X, Y|X, Y|
|01|X, Y|X, Y|X, Y|Y, X|
|10|X, Y|Y, Y|Y, X|X, Y|
|11|X, Y|Y, Y|Y, X|Y, X|

The two entries are forecasts for target histories 0 and 1. Each row includes all four target-by-other history combinations. The threshold test asks whether any accepted mean falls below X with the paired declined mean above X. The dominance version additionally requires that this declined job dominate X at all ranks. Each defaults to X and otherwise predicts Y when triggered. In the example Tea totals 548, X 550 and Bamboo 554. Lin's choice of Tea over Bamboo supplies a crossing irrelevant to the X path. Shen chose Orchid (517) over Laurel (556). Laurel does not dominate X. Shen also took Peach (552) over Bamboo, which does dominate X, but Peach exceeds the threshold. Thus the unrestricted test predicts Y for both workers, whereas the dominance version predicts Y for Lin and X for Shen. Raw and log distance make identical predictions to one another on these stimuli.

## Assumptions and remaining ambiguity

Each set admits two increasing utilities with positive jumps, u(x) = x + Σ bᵣ 1[x ≥ r]. These are feasibility witnesses constructed for the new payoffs. No continuity, concavity or cross-study equivalence of the numerical parameters is assumed. For the same set they are fixed across all four cue conditions. One type favors the observed job on all six occasions and the other on four, with no ties. Under equal priors and independent choice errors of probability ε, the likelihoods are (1−ε)⁶ and (1−ε)⁴ε². Posterior sampling of a preferred job therefore matches the benchmark with probability (1−ε)² / [(1−ε)² + ε²]. The direction alone cannot distinguish this observer from a deterministic ordering with occasional response errors.

A distinct, prespecified local test asks whether the target accepted a job dominated by Y while rejecting one with mean above X. It predicts Y if so, and X otherwise. It reproduces the benchmark on all new prediction prompts. On the old prompts it disagrees in history 1 of sets 17–24. The old-data comparison of this rule is retrospective. Performance on new prompts cannot determine the procedure used on old ones.

## Execution and decision rules

The schedule calls for 128 core prompts, 16 prompts with the final name changed, and eight factual checks. All prediction prompts appear twice, in separate requests in different halves. Each half has 144 prediction requests and four checks. The four display formats each occur in two sets. Label and position are fixed within a set in this study. The planned maximum is 44 concurrent requests with a minimum 0.33-second dispatch gap. The first 148 requests must settle before the next half, with an automated check of missingness, truncation and cost only. No automatic replacements are allowed. A malformed completion, truncation or uncertain disposition pauses dispatch. All in-flight requests count against the CNY 40 cap at their maximum price. The model alias and decoding configuration match those used in the first DeepSeek study.

In each cue condition define pᵢⱼ as the proportion of X predictions when target and other histories are i and j. Each cell contains 16 responses. Define S = p₀₀ − p₁₁, D = p₀₁ − p₁₀ and T = (S + D)/2. O = (S − D)/2. Indices on T below denote cue conditions, not histories.

1. Quality requires valid final codes on all 296 requests and at least seven of eight correct factual answers.
2. Transfer requires T₀₀ and T₁₁ ≥ .50 and T₀₁ and T₁₀ ≥ .25. In cue condition 11, at least seven sets must have positive T. At least 22/32 history-0 responses must be X and 22/32 history-1 responses Y. Both S and D must reach .25 and at least 24/32 exact repeats must agree.
3. For the 16 fixed records with different histories in cue condition 11, compute the difference in X probability between asking about the worker with history 0 and the worker with history 1. There are 32 responses per side. The difference must reach .50 overall and be positive in at least seven sets. This contrast reuses core responses and is not an independent replication.
4. All three criteria must hold. We retain every set and do not treat requests as independent people. The cutoffs target large effects. A failed criterion cannot establish that a particular heuristic was used. Separately, descriptive direction matches for the 256 core responses group the two distance rules together and group the benchmark with the Y-based local rule.

All settings and thresholds above correspond to the version fixed before collection. This English explanation was prepared after dispatch began. It does not revise that analysis.

## Disposition and sensitivity analysis

The first 148 responses were valid. The second half had 146 valid answers. Two streams ended without any final answer, finish reason or usage record, both on repeats in the 11 history cell. One was in cue condition 01 and one in 11. No completed response reported length truncation. No requests were replaced. The quality requirement failed. The frozen scorer deliberately refuses incomplete data. For the planned worst- and best-case bounds we separately scored all four assignments of the two binary outcomes. The observed table retains the two blanks. The complementary marginal analysis of changes in X share under each cue manipulation was exploratory. The dispersion of repeat disagreements across conditions and model matches remains descriptive.
