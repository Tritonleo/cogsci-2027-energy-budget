# Experiment 3. Whose counterexample?

## Status and design

This study was designed after examining the previous transfer study. In that study exchanging comparisons for both workers reduced predictions of X in both histories, and the pattern of repeat disagreement differed across histories. Here we ask whether an apparent counterexample has a different effect when it belongs to the queried worker rather than the other worker. The two prospective endpoints are direction and repeat disagreement. The study concludes the series regardless of outcome. The predictions, inputs, schedule, eligibility, scoring code and protection rules were frozen in version control before sending a prompt. This was not third-party registration.

Sixteen new payoff sets each contribute eight prompts. The first digit indicates whether the target has the counterexample and the second whether the other worker has one. Every worker freely chooses one of two jobs at each of six occasions. All jobs have three equally likely yields. Workers know these numbers in advance, receive separate payments according to how many samples pass inspection, and see no other offers. The observer sees no realized yields. Each time both workers take the same job. The question asks which job one worker will pick today. The response must be one code, 甲 or 乙. The higher-mean job X always has a lower minimum than Y.

New and old condition codes have different meanings. Here all new histories imply X under the assumed ranking. A 1 switches two rejections outside the argument for X. It creates an example in which the accepted job is closer to Y and the declined job closer to X. This example is present in both distance variants, but it is the closest pair only in the near variant. A 0 retains the original pairing. Conditions 01 and 10 have the same two unordered menus on each occasion after removing the workers' names. Both the accepted and the rejected inventories of each worker are fixed. Name placement and word order remain possible cues. The intervention reassigns two comparisons together.

## A translated pair specified before collection

In set L01 the following jobs are available in the past. The letters A and B translate 甲 and 乙. This example uses the near variant and queries Lin.

|Job|Yields|Job|Yields|
|---|---|---|---|
|Pine|50, 224, 311|Orchid|55, 216, 268|
|Bamboo|69, 233, 253|Plum|70, 234, 254|
|Tea|70, 211, 277|Willow|45, 234, 307|
|Laurel|38, 222, 311|Cypress|45, 229, 310|
|Peach|53, 231, 308|Apricot|38, 208, 314|
|Cedar|67, 213, 274|Lotus|44, 225, 311|

|Occasion|Lin in N01|Shen in N01|Both chose|
|---|---|---|---|
|1|Cypress or Lotus|Lotus or Cypress|Cypress|
|2|Plum or Laurel|Laurel or Plum|Laurel|
|3|Cedar or Bamboo|Bamboo or Cedar|Bamboo|
|4|Orchid or Tea|Tea or Apricot|Tea|
|5|Peach or Apricot|Orchid or Peach|Peach|
|6|Willow or Pine|Pine or Willow|Willow|

Today A can yield 43, 223 or 312 accepted samples. B can yield 66, 212 or 273. If Lin decides personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.

N10 changes rows 4 and 5 only. Lin now chooses Tea over Apricot and Peach over Orchid. Shen chooses Tea over Orchid and Peach over Apricot. Lin remains the target. The far version F changes only Apricot's yields to 38, 194 and 328.

In all versions, A dominates Laurel, chosen over Plum, which dominates Bamboo, chosen over Cedar, which dominates B. The conditional ranking follows from transitivity, weak preference for chosen jobs and strict preference for rank-wise improvements. These assumptions are not given to the model. Neither worker supplies a ground truth answer.

Define distance by summing absolute differences at corresponding ranks. To predict X, find the minimum over past occasions of the distance from the chosen job to X plus the distance from the rejected job to Y. Similarly compute the minimum with X and Y exchanged. Predict the orientation with the smaller minimum. For N01 the two costs are 52 and 72. For N10 they are 42 and 31. In F10 they are 42 and 59. The Tea–Apricot cost in the reverse orientation rises because the distance from Apricot to A increases from 22 to 50. Applying the rule to log yields gives the same predictions throughout the new materials.

## Five fixed accounts

|Observer|N00|N01|N10|N11|F00|F01|F10|F11|
|---|---|---|---|---|---|---|---|---|
|Conditional order or always higher mean|X|X|X|X|X|X|X|X|
|Target has a counterexample|X|X|Y|Y|X|X|Y|Y|
|Either has one|X|Y|Y|Y|X|Y|Y|Y|
|Nearest pair for target|X|X|Y|Y|X|X|X|X|
|Nearest pair for other|X|Y|X|Y|X|X|X|X|

Each deterministic rule predicts no changes on exact repetition. The separate variability prediction is that N10 will elicit more changes than N01. A shift in responses can occur with or without increased repeat disagreement. For independent draws with stable probability p of X, disagreement has probability 2p(1−p). Two draws per prompt cannot identify a sampling process.

## Numerical constraints

The previous study used step bonuses. Here we reused the two increasing utilities from Experiment 1 for each source set, u(x) = 10x + w min(x,k). One type prefers X and predicts all six observed choices. The other prefers Y and disagrees on exactly two occasions in each history. The two types are examples selected by the researchers. A fixed prior, exogenous menus, and independent errors at a common constant rate imply the same posterior odds across all eight variants of a set. The value of each of the fourteen jobs under each utility is identical across distance variants. The raw differences in mean and minimum pay between X and Y are fixed.

The far variant moves outcome mass between the middle and highest yields of one rejected job. For every pair of jobs the ordering is preserved for minimum, median, maximum, mean, variance, range, lower semivariance around the mean, first and second lower partial moments about k, and probability below k. Dominance relations are fixed. Across the sixteen sets variance of the edited job increases in eight and decreases in eight. Relative changes range from −9.72% to +13.95%. Some log utilities and raw distances change. The comparison does not selectively manipulate subjective similarity. All new yields are at most 357 and no maximum exceeds 1.10 times the maximum of X. Sets share a template and parameters with earlier materials.

## Control and schedule

We selected the sixteen original sets whose largest yield divided by the largest yield of X was at most 1.23. The cutoff was adopted after examining the old materials. It was applied to numbers only. The 32 controls are verbatim Experiment 1 prompts, two from each set, holding the other worker's history fixed. G0 and G1 denote the original benchmark directions X and Y for the target. This checks repeatability and sensitivity in the same service period. It does not constitute a new independent sample of payoff sets.

Each of 160 prompts appears once in each of two independently shuffled rounds. Each ten-position block has one position from each cell. In each new cell Lin is queried in eight sets, X has label 甲 in eight and is displayed first in eight. The official DeepSeek Flash endpoint used low reasoning effort, top-p 1, no explicit temperature, a 65,536-token output limit and a fresh conversation per call. The plan allowed at most four concurrent requests at least 1.5 seconds apart. All 160 positions in the first round had to settle before starting the second. No retries, replacements, provider changes or early stopping based on response direction were allowed.

## Decisions and omissions

A normal stop with one valid code after trimming counts as observed. In each cell let p be the fraction predicting X among 32 planned answers and r the fraction changing jobs among 16 repeated prompts. Three conditions must hold together for either endpoint to pass.

- p(G0) − p(G1) ≥ .50
- The pooled control r ≤ .125
- p(N00) ≥ .75

The direction prediction requires p(N01) − p(N10) ≥ .25. The variability prediction requires r(N10) − r(N01) ≥ .125. Each also requires a one-sided exact sign-flip p value ≤ .05 after Holm correction across these two tests. The paired unit is the payoff set. Use the two counts of X for direction and the indicators of disagreement for variability. Count flips with a sum at least as large as observed. Including a zero twice leaves the probability unchanged. This assumes exchangeable signs under the null and independent flips across sets. Shared construction and service dependence limit generalization. All far contrasts, interactions, shifts from 00 to 11, label, round and position comparisons and rule counts are descriptive.

With one to four omissions, enumerate every assignment and repeat all decisions. A test passes only if it passes for every assignment and all positions were dispatched and accounted for. With more omissions or any unissued or unsettled slot, neither test passes. The reported bounds are logical possibilities, not confidence intervals. A failed endpoint does not establish no effect. In the prospective simulation with underlying X probabilities .90 and .50, shared and cell-specific standard deviations .12 and linear drift from −.06 to +.06, conditional detection rates were 79.26% for direction and 24.52% for repeat disagreement.

Truncation, an unverified response, an unexpected model, a duplicate receipt, more than four invalid answers or inadequate remaining funds after pending requests settled stopped dispatch. In-flight calls were allowed to finish. The budget was CNY 60. Each call initially reserved CNY .53248, based on 4,096 input and 65,536 output tokens at peak rates with no cache discount. Unknown calls retain the entire reserve. Tables give estimates from usage, separately from these conservative bounds. Service records, provider identifiers and generated reasoning are excluded.
