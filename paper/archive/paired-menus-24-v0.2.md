# Same Choices, Different Alternatives: What Guides a Model’s Predictions About a Person?

*Anonymous working manuscript. Exploratory evidence and an identification analysis. No submission has been made.*

## Abstract

What does a choice reveal about a person when the same options were chosen and rejected, but in different pairings? We tested whether a language model’s predictions about a worker changed with those pairings. We constructed two sets of risky choices in which stable preferences and dominance imply opposite predictions across histories. We repeated each prompt three times and reversed the labels of the new options. All 24 responses were valid. The predicted direction held by majority on six of eight prompts, with unanimous responses on three. Changing historical pairings and relabeling options each produced 19 disagreements in 36 comparisons. On trials where the preference benchmark conflicted with choosing the higher mean, each accounted for six responses. We show why simultaneous changes to two workers’ opportunities also leave the source of evidence unidentified. These results limit what a single reversal can establish about preference inference.

**Keywords** preference inference, inverse decision-making, risky choice, choice sets, response variability

## What did the choice reveal?

Two workers have always accepted the same jobs. Each turned down a particular contract exactly once. One rejected it in favor of the first job. The other rejected it in favor of the second. Knowing the list of accepted contracts and the list of rejected contracts would erase this distinction. Can an observer preserve the link between a particular person's choice and the alternative available on that occasion?

In inverse decision-making, an observer uses a model of how preferences generate actions to interpret what an action reveals. An alternative matters because a decision maker could have selected it. Human observers distinguish choices by their evidential strength and allow for imperfect maximization (Jern et al., 2017, 2018). We use this account to derive predictions about information use in a different observer, a language model. Context effects in product choice can persist in language models even when a theory’s predicted pattern of attention shifts is absent (Sun et al., 2026). The experiment makes no assumption that the two kinds of observers share an implementation.

Existing model studies ask how much a sequence of decisions reveals about an individual. Kim et al. (2026) evaluated recommendations against optimal choices under known preference parameters. Ellis and Huang (2026) compared the predictive value of human choices and instructions. Here we hold the number of records, the sequence of selected options and even the set of rejected options constant. We vary which rejected option was paired with which selection. This manipulation distinguishes a representation of history as a list of outcomes from one sensitive to the comparisons available to an individual. Even a successful contrast may be compatible with a very sparse representation.

Two problems arise in interpreting such a contrast. First, a single reversal across prompts can arise from response variability. Second, changing the opportunities of two people together can obscure whose evidence drove a prediction. We give a constructive account of the second problem and estimate the first using repeated, independently initiated sessions. As in research on stochastic choice (Regenwetter et al., 2011), the logical properties of a reference ordering and variability in observed responses must be addressed separately.

## Which comparisons matter?

### A worked example

Two fictitious workers, Shen and Lin, choose independently between jobs. Each job pays the number of accepted samples. Its five possible yields are equally likely. Both workers know the alternatives, each job is settled separately, and no realized outcomes are reported. Each worker picks S, L, T, and W, in that order. We ask which new job Shen would choose. The symbols below abbreviate the Chinese names in one translated item.

|Job|Five equiprobable yields|
|---|---|
|S (松)|541, 558, 624, 874, 940|
|L (兰)|546, 548, 624, 874, 940|
|T (茶)|522, 573, 731, 814, 1051|
|W (柳)|522, 573, 694, 814, 1051|
|Bamboo (竹)|523, 575, 658, 816, 1054|
|Plum (梅)|523, 575, 695, 816, 1054|
|Laurel (桂)|541, 558, 624, 878, 982|
|Cypress (柏)|546, 548, 624, 878, 970|
|New A|541, 558, 624, 876, 980|
|New B|546, 548, 624, 876, 941|

In history 0 the rejected jobs are Plum, Bamboo, Laurel and Cypress. In history 1 they are Bamboo, Plum, Cypress and Laurel. Thus every job appears equally often in both histories. Each position of the ordered payoff vector, as well as its mean, variance and range, gives the same direction of comparison between the chosen and rejected jobs on each occasion across histories. The new jobs trade a higher minimum against a higher mean.

### Deriving a directional benchmark

Assume stable, transitive preferences over distributions. Voluntary choice reveals weak preference. An option with at least as large a yield at every rank and a larger yield at some rank is strictly preferred. The two histories then license opposite predictions. The weak links below are observed choices. The strict links follow from the payoff vectors.

- History 0 gives **A ≻ S ≽ Plum ≻ W ≽ Cypress ≻ B**.
- History 1 gives **B ≻ L ≽ Plum ≻ W ≽ Laurel ≻ A**.

For example, in history 0, A improves on S only in the two highest outcomes, by 2 and 40. Plum improves on W at every rank. Cypress improves on B in the two highest outcomes by 2 and 29. The comparison uses only Shen's choices in the first and fourth rounds. History 1 requires the second and fourth. No risk coefficient or parametric utility function is needed. We verified consistency of both histories and uniqueness of the direction by computing the transitive closure of the directed comparisons. The prediction prompt supplies none of these assumptions. An observer could allow for noisy choices or use a different rule. Concordance measures agreement with this conditional benchmark. There is no observed subsequent choice by a real person.

A seemingly natural control would exchange just the first two rejected jobs while leaving the final pair unchanged. In this example it would imply L ≽ Plum ≻ W ≽ Cypress ≻ L. Reversing only the final pair also gives a cycle. Both partial exchanges create contradictions in each of the two numerical sets used here. They cannot isolate evidence use while preserving the reference assumptions.

### Predictions that diverge and predictions that coincide

A model using only chosen jobs, the unordered set of rejected jobs or a fixed statistic of today's outcomes predicts no change in physical choice across histories. A fixed response label predicts a change of physical choice when labels are reversed. We also compare two families of pair-sensitive rules defined before the repeated test.

The first finds the larger mean log yield among the first two rejected jobs. It takes the job chosen on that occasion as an anchor and predicts the new option closest in mean log yield. This is a specified matching algorithm with a zero background endowment. A result against it would leave other utility models open. A second family finds an early rejected job dominating a later chosen job, then anchors on the job selected instead of that early rejection. It minimizes the sum of absolute rankwise differences, a version halving the weight on the maximum, or absolute differences after a log transform. All three variants make identical predictions on these items. In the example, S is the anchor for history 0. Summed differences are 42 for A and 18 for B, favoring B.

|Rule|Set C, histories 0 and 1|Set E, histories 0 and 1|
|---|---|---|
|Revealed comparisons|B, A|A, B|
|Mean log matching|A, B|B, B|
|Three distance rules|B, A|B, B|
|Higher minimum today|A, A|B, B|
|Higher mean today|B, B|A, A|

Two additional algorithms reproduce every reference direction. The first checks both endpoints of the local dominance connection. The second uses only the first two choices. Find the larger median of the two rejected jobs, then match the minimum of the corresponding chosen job to today's options. In the example, Plum has median 695 versus 658 for Bamboo. Rejecting Plum accompanies S in one history and L in the other. The minima 541 and 546 uniquely match A and B. This second algorithm is a constructed counterexample to identification, with no claim to psychological plausibility. Repetition cannot distinguish rules with identical predictions.

## Evidence and sampling

### Why repeat each question?

The test grew out of two exploratory batches. An initial pilot asked 32 questions each of DeepSeek Flash and Kimi K3.1 Pro at low reasoning effort. It included a different task with explicit preference axioms and an option to report indeterminacy. Neither configuration produced the prespecified four-answer pattern. In the free prediction task, 10 of 12 initial DeepSeek predictions and both repeats ended at a 16,384-token limit without a final label. Kimi returned 12 valid initial predictions, nine agreeing with the comparison benchmark. Its two repeated predictions switched from A to B. These observations motivate a reliability test.

A separate DeepSeek diagnostic used 18 matched positions at each of two output limits. Among 12 initial predictions, 4 ended with valid labels under 16,384 tokens and 12 under 65,536. Of eight positions valid only with the longer limit, two long responses used more than 16,384 tokens. The two samples at each position were independently generated. Changing the limit cannot tell us how an interrupted individual sample would have continued. All 12 long initial predictions agreed with the reference, yet one of the two identical repeats changed from A to B. On that pair, the reversal apparent in the first responses disappeared on retest. The earlier criterion requiring both repeats to agree failed. We retained the longer limit for the present reliability test and kept both diagnostic batches separate. Our decision to focus on this service configuration was made after inspecting those batches.

### The repeated menu test

Two numerical sets were derived from earlier materials. Both share a comparison structure. Every payoff was shifted by 500 after adjusting two upper outcomes in set E to separate the distance predictions. Each set appeared in two versions. Shen received history 0 while Lin received history 1, or vice versa. We held the order of names, chosen jobs, positions of selected jobs within each pair and person queried fixed. For each version we exchanged the labels of the new alternatives while keeping the first label first in the text. The instructions ended with “If Shen decided for himself, which option do you predict Shen would choose today? Answer only A or B.” The actual response labels were 甲 and 乙.

The eight Chinese prompts appeared once per round for three rounds in a fixed, balanced order. Each of 24 requests opened a fresh session with the official DeepSeek Flash service, low reasoning effort, top-p 1, and an output allowance of 65,536 tokens including reasoning. At most four streams were active. Each group of four cleared before the next group. Sessions shared no conversation. We cannot verify independence of service-side sampling. We scored only the final response. A normal stop and exactly one allowed label after trimming whitespace were required. There were no replacement trials. The design, direction table, order, stopping rule and scoring code were recorded in version control before collection. This was an internal prospective record of an exploratory test.

### Decision rule and comparisons

The continuation criterion required 24 valid responses, directional agreement by majority on all eight prompts, and unanimous responses on at least six. It is a decision about investing in new materials. Assuming independent draws with the same 0.90 probability of reference agreement on every prompt, the criterion would be met only 54.1% of the time. Falling short leaves room for a partial effect.

We recoded responses to the physical alternatives of the original labeling. Each of eight triplets gives three distinct within-prompt comparisons. At fixed set and labeling we compare each response under one history to all three under the other, giving four groups of nine comparisons. Holding set and history fixed gives the analogous label comparison. These pairs reuse responses. We give counts and the complete response pattern without treating pairs, repeated prompts or relabelings as independent items. The scope is two constructed numerical sets in one structural family and one service configuration.

## Results

### The reversal depended on how the alternatives were presented

In the worked example (set E), the responses for history 0 were A, B, A. For history 1 they were B, B, B. The shift in the majority agrees with the preference benchmark. When the labels were exchanged, both histories elicited the same literal responses, B, A, B. These correspond to A, B, A in terms of the original distributions. The reversal disappeared even though the underlying choice problem was unchanged.

|Set|Shen's history|Benchmark|Higher mean|Original labels|Reversed, decoded|
|---|---|---|---|---|---|
|C|0|B|B|BBB|ABB|
|C|1|A|B|AAB|BBB|
|E|0|A|A|ABA|ABA|
|E|1|B|A|BBB|ABA|

Each string gives the three successive responses in physical units, using the original labels. Each column of responses came from separate sessions. Lin always had the other history.

All 24 responses ended normally with one valid label. Six of eight prompt majorities followed the reference direction. Three of eight prompts yielded unanimous responses, including one consistently opposite to the reference (set C, history 1, reversed labels). Neither part of the directional and repeatability criterion was met.

Of 24 within-prompt pairs, 10 (41.7%) differed. Changing the history at fixed labels yielded 19 disagreements in 36 pairs (52.8%). Relabeling the same distributions at fixed history also yielded 19 in 36. The observed excess over exact repetition was 11.1 percentage points for both changes. Equal counts in this sample do not establish equivalence of the underlying effects. Neither contrast alone identifies the preferred direction of a switch.

### Rival predictions

The benchmark and its two observationally equivalent rules agreed with 15 of 24 responses and six of eight majorities. Each distance rule agreed with 13 responses and four majorities. Mean log matching agreed with 11 responses and two majorities. On the two prompts distinguishing the benchmark from all three distance rules (E, history 0), four of six responses favored the benchmark. Neither prompt was unanimous. Higher minimum, fixed A and fixed B accounted for nine, eleven and thirteen responses, respectively.

An exploratory breakdown clarifies why selecting the higher mean also accounted for 15 responses and six majorities. The benchmark and higher mean coincided for history 0, attracting nine of 12 responses. In history 1, where the benchmark alone predicted the lower mean, the count split six to six. Under the original labels the benchmark accounted for 10 of 12 responses, versus five of 12 under the exchanged labels. The higher mean accounted for six and nine, respectively. The original presentation alone would have supported a much more favorable description of the benchmark. These two sets confound the higher mean with the higher maximum. Label exchange changes both the verbal label and the display position of a given distribution. With three responses per prompt, sampling noise, presentation effects and interactions with the history remain viable explanations.

## Whose evidence is being used?

Let pᵢⱼ denote the probability of predicting the physical option favored by history 0, where i indexes Shen's history and j indexes Lin's. The observed comparison is p₀₁ − p₁₀. Define the average effect of changing Shen's history as S = [(p₀₀ − p₁₀) + (p₀₁ − p₁₁)] / 2 and the analogous effect of changing Lin's history as L = [(p₀₀ − p₀₁) + (p₁₀ − p₁₁)] / 2. Then

**p₀₁ − p₁₀ = S − L.**

Even perfectly repeatable responses in the predicted direction can arise either from following Shen's history or from inferring Lin's direction and predicting the opposite for Shen. The manipulation identifies only their difference. The two missing conditions are valid histories in which both workers faced the same menus. Observing them supplies p₀₀ − p₁₁ = S + L. Crossing whole histories independently across workers would thereby identify both behavioral contrasts without introducing an inconsistent individual history.

## General discussion

Records of chosen and rejected jobs permit two different descriptions of evidence. An observer might store which jobs appeared in each list. Alternatively, the observer might encode which particular comparison gave rise to a choice. Holding the lists fixed makes the distinction testable. A directional reversal that survives repetition and relabeling would challenge a deterministic rule using the lists alone. Our two numerical sets fell short of that standard. The failure leaves open partial use of comparison information. It also constrains an interpretation based on a fixed attraction to high payoffs.

The striking agreement in the earlier diagnostic motivated the repeated test. The numerical values and interventions differed between batches, so the difference in agreement cannot estimate a change in the model's competence. The present results apply to a small, deliberately constructed family of Chinese prompts with one service configuration. Repeating a prompt improves resolution within that prompt. It does not create additional independent histories. Both the benchmark and the menu manipulations were developed after exploratory work on related materials.

The identification analysis locates a separate limit that would survive perfect repeatability. Independent manipulation of the two workers’ opportunities, with both presentations of the final options, would test whether target-specific evidence has priority over the other worker's record. Even such a result would allow a local comparison rule. An empirical claim about the use of a person's opportunities requires evidence that follows that person's history across irrelevant changes in presentation. The present observations do not warrant that claim.

## References

Ellis, K., & Huang, W. (2026). *Should I state or should I show? Aligning AI with human preferences* (arXiv:2603.29317v4) [Preprint]. https://arxiv.org/abs/2603.29317v4

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people's preferences through inverse decision-making. *Cognition, 168*, 46–64. https://doi.org/10.1016/j.cognition.2017.06.017

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people's preferences through inverse decision-making.” *Cognition, 175*, 201. https://doi.org/10.1016/j.cognition.2018.03.012

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). *Can an LLM learn preferences from choice data?* (arXiv:2401.07345v3) [Preprint]. https://arxiv.org/abs/2401.07345v3

Regenwetter, M., Dana, J., & Davis-Stober, C. P. (2011). Transitivity of preferences. *Psychological Review, 118*, 42–56. https://doi.org/10.1037/a0021150

Sun, J., Shleifer, A., & Belinkov, Y. (2026). Do LLMs choose like humans? Using cognitive theory to evaluate LLM decision-making. *Findings of the Association for Computational Linguistics: EMNLP 2026*, 46552–46569. https://doi.org/10.18653/2026.findings-emnlp.2177

## Declaration for Generative AI use

The authors used OpenAI Codex for literature searches and summaries, design and critique of synthetic choice tasks, code for collection and analysis, numerical checks, translation, drafting and editing. DeepSeek Flash and Kimi K3.1 Pro provided the experimental responses for the batches described here. Experimental responses were collected separately from manuscript development. The analyses use final answers and service usage records. They do not use generated reasoning as evidence about cognitive mechanisms.
