#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: [Whose Choice Was It? How Large Language Models #box[Use Forgone Alternatives to Predict Individual Choices]],
  author-info: [],
  abstract: [Two workers accepted the same jobs and declined the same alternatives. How could an AI assistant predict different choices for them? Across 24 payoff sets, changing which alternatives the queried worker declined on each occasion shifted forecasts by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Changing the other worker’s pairings shifted forecasts by 1.6 and 3.1 points. We show why a simple mean threshold reproduced a two-type Bayesian observer’s predictions throughout this task. An exploratory transfer analysis separated the cues. In histories favoring the higher-mean job, DeepSeek predicted it 32/32 times both before and after a payoff change reversed the threshold prediction. Rearranging alternatives alone reduced that count to 19/32. Forecasts shifted in the same direction in histories favoring the opposite job. Both models linked comparisons to individuals. DeepSeek’s transfer behavior further indicates that context shapes the weight each comparison receives.],
  keywords: ("machine behavior", "social cognition", "inverse decision-making", "preference inference", "large language models"),
  hyphenate: true,
)

= Introduction

Two customers each accepted a replacement once and store credit once. Each declined a full refund once and a partial refund once. Which customer would take a replacement over a full refund today? A customer who already chose a replacement over a full refund gives us a reason to expect that choice again. To find that customer, an assistant needs to know which offers went together, and who received them.

Large language models (LLMs) already assist customer support agents (Brynjolfsson et al., 2025) and help people write and analyze data (Handa et al., 2025). As assistants adapt to users, the evidence driving that adaptation matters. Reddy et al. (2026) varied how and when a patient objected while holding clinical facts fixed. All 13 models abandoned initially safe advice in some cases. A patient’s objections might help an assistant anticipate a refusal. Should the same evidence change its medical recommendation?

Here we study the prediction that can inform such decisions. What will this person choose? Cognitive psychology offers tools for studying opaque systems through their behavior (Rahwan et al., 2019). For example, experiments reveal how LLMs make decisions (Binz & Schulz, 2023), compare payoffs (Hayes et al., 2025), and allocate tasks (Li et al., 2026). They can also vary access to a partner’s preferences (Moore et al., 2025). We put the model in the role of an observer who must interpret someone else’s past decisions.

== Learning from forgone alternatives

People can learn about preferences from what a person could have done. Preschoolers saw an agent draw five toys of one kind. They offered the agent more toys of that kind when those toys had been rare in the box than when they had been the only kind available (Kushnir et al., 2010). Adults judging which of two people liked a candy more took account of the alternatives each person passed up (Jern et al., 2017, 2018). In both cases the opportunities give meaning to the action.

Inverse planning formalizes this insight by asking which goals would make an action likely given the available options (Baker et al., 2009). In inverse decision-making, an observation distinguishes two preferences to the extent that one makes the choice more likely than the other. A choice equally probable under both leaves their posterior odds unchanged. This yields a testable prediction about what an observer should ignore.

Research on LLMs asks how well they learn preferences from choices (Kim et al., 2026) and when to demonstrate or describe a preference (Ellis & Huang, 2026). We distinguish two operations involved in this judgment. The observer must assign each comparison to a person and assess what the comparison reveals about that person. We test the first by exchanging opportunities between people and the second by changing which comparisons support competing predictions.

= Whose Comparison Matters?

== Two histories of the same choices

Lin and Shen each took four jobs. Each time they chose between two jobs with three equally likely yields. Both accepted Pine, Orchid, Tea and Willow in order, and each turned down Plum, Laurel, Bamboo and Cypress once. In Table 1, Bamboo was declined for Tea in history 0 and for Orchid in history 1. Who would take the job with higher average pay today?

#figure(table(columns: 4, align: (left, left, left, left), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Accepted*], [*Yields*], [*History 0*], [*History 1*],
table.hline(),
[Pine], [50, 145, 209], [Plum], [Laurel],
[Orchid], [71, 114, 172], [Laurel], [Bamboo],
[Tea], [48, 161, 268], [Bamboo], [Plum],
[Willow], [82, 119, 173], [Cypress], [Cypress],
table.hline(),
[*Other jobs*], [*Yields*], [*Today*], [*Yields*],
table.hline(),
[Plum], [74, 120, 178], [X], [52, 150, 214],
[Laurel], [55, 126, 194], [Y], [73, 119, 173],
[Bamboo], [53, 154, 215], [], [],
[Cypress], [43, 150, 214], [], [],
table.hline(),), caption: [Example payoff set. Each triple lists equally likely yields. The right columns give the job rejected on that occasion under each history.], kind: table, placement: auto)

We call today's job with the higher mean X and the one with the higher minimum Y. Neither dominates the other. Assume a stable transitive ranking, weak preference for the chosen job, and strict preference for yields at least as high at every rank and higher at one or more. History 0 links X to Y through the first choice. X pays 2, 5 and 5 more than Pine. Pine was chosen over Plum, which pays 1, 1 and 5 more than Y. History 1 reverses the implication through the second choice.

$ 0: X ≻ "Pine" ≽ "Plum" ≻ Y $

$ 1: Y ≻ "Orchid" ≽ "Bamboo" ≻ X. $

Context can alter preferences (Tversky & Simonson, 1993). A stable ranking gives us a benchmark for how each fictional worker’s history bears on today’s choice. The prompt presents the choices and asks for a forecast.

== Why four histories are necessary

Let pᵢⱼ denote the probability of forecasting X for the queried worker (the target) with history i when the other worker has history j. A record containing only each person’s accepted and declined lists predicts identical responses in all four conditions. A record of anonymous menus also predicts identical responses in 01 and 10. Those conditions offer the same two menus on every occasion and exchange who faced each one.

A rule that reverses the other worker’s implied preference succeeds whenever the workers differ and fails whenever they agree. We therefore test both pairs of histories.

Let S = p₀₀ − p₁₁ and D = p₀₁ − p₁₀. The average change in X forecasts from history 1 to 0 for the target (T) and for the other person (O), each averaged equally over the two histories of the remaining person, satisfies

$ T = (S + D)/2, quad O = (S - D)/2. $

If S and D are positive, T exceeds the absolute value of O. This holds even if the histories interact. It tests selectivity without assuming the other person's record has no influence. In the order 00, 01, 10, 11, following the target predicts X, X, Y, Y. Following the other worker predicts X, Y, X, Y. Reversing the other worker predicts Y, X, Y, X.

= Experiment 1. A Test of Selectivity

== Materials and procedure

We generated 24 payoff sets in three families of eight. In Family 0 each direction requires one observed choice as in Table 1. In Families 1 and 2, respectively, linking X to Y or Y to X requires two choices separated by dominance. We verified acyclicity and the unique direction in each comparison graph. For each history an increasing utility function rationalized all choices. We varied which new job had the larger middle outcome and geometric mean. The fourth comparison in Family 0 used near copies of today's jobs in four sets and extreme upper yields in four others.

The system message was “#text(font: "Noto Serif CJK SC")[请按题目要求作答。]” (“Please answer as instructed.”) Table 1 translates the payoffs for a set selected before collection. The prompt explained that each worker chose freely, knew the possible yields in advance and was paid separately for each job according to the number of samples passing inspection. It reported no realized yields. The final question for Lin read, in translation,

#quote(block:true)[If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.]

Target identity and name order were balanced across sets and fixed within each set. We crossed four history pairs with the two labels for X (#text(font: "Noto Serif CJK SC")[甲] or #text(font: "Noto Serif CJK SC")[乙]) and its two display positions. As in work on probability judgments (Zhu & Griffiths, 2024), we treated variation on repetition as data. We repeated each of the 384 Chinese prompts once in a fresh conversation. Another 32 questions tested whether the model could identify the yield triple a specified worker had declined on a particular occasion. All prompts and final codes are in the accompanying materials.

We froze materials, code and criteria before each run, choosing to replicate with Kimi after observing DeepSeek. On December 27, 2026 both official services received the same sequence with up to four concurrent requests, low reasoning effort and a 65,536-token limit (supplement). We scored final codes.

== Prospective criteria

Each service had to complete 800 requests. A normal stop with one allowed code after trimming whitespace was valid. No replacements were allowed. We required 30/32 factual checks correct, at least 7/8 per presentation, at most 15 missing predictions and at most two per history-by-presentation cell. Adverse missing assignments also had to pass.

For each service S and D each had to reach .10 and pass a one-sided exact sign-flip test at .05 across 24 sets. All eight presentation-specific S and D values had to reach .10 and all four corresponding T tests had to pass. Tests included ties and assumed independently exchangeable signs under the null.

Changing target history also had to produce more changes of job than each control, regardless of label. For each intervention we compared both answers on each side of 192 prompt pairs, yielding 768 comparisons. Repetition gave 384 pairs. We used the same responses for all contrasts and required all criteria jointly.

= Experiment 1 Results

== Forecasts tracked the queried worker

Consider Table 1 with X labeled #text(font: "Noto Serif CJK SC")[甲] and shown first. With both workers in history 0, both models predicted #text(font: "Noto Serif CJK SC")[甲] twice for Lin. Changing only Shen’s history left all four forecasts intact. Changing only Lin’s history produced #text(font: "Noto Serif CJK SC")[乙] twice for DeepSeek and #text(font: "Noto Serif CJK SC")[甲] twice for Kimi. When both histories changed, Kimi answered #text(font: "Noto Serif CJK SC")[乙], then #text(font: "Noto Serif CJK SC")[甲]. This set tied for Kimi’s smallest target effect (25 points).

#figure(table(columns: 7, align: (left, left, right, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Service*], [*X display*], [*00*], [*01*], [*10*], [*11*], [*T*],
table.hline(),
[DeepSeek], [#text(font: "Noto Serif CJK SC")[甲] first], [48], [47], [1], [0], [97.92],
[], [#text(font: "Noto Serif CJK SC")[乙] first], [48], [48], [1], [0], [98.96],
[], [#text(font: "Noto Serif CJK SC")[甲] second], [48], [46], [0], [1], [96.88],
[], [#text(font: "Noto Serif CJK SC")[乙] second], [48], [47], [1], [0], [97.92],
[], [All], [192], [188], [3], [1], [97.92],
table.hline(),
[Kimi], [#text(font: "Noto Serif CJK SC")[甲] first], [45], [41], [17], [21], [50.00],
[], [#text(font: "Noto Serif CJK SC")[乙] first], [43], [43], [15], [10], [63.54],
[], [#text(font: "Noto Serif CJK SC")[甲] second], [42], [36], [15], [16], [48.96],
[], [#text(font: "Noto Serif CJK SC")[乙] second], [39], [37], [11], [11], [56.25],
[], [All], [169], [157], [58], [58], [54.69],
table.hline(),), caption: [Predictions of X by target and other history. Counts are out of 48 per row and cell, or 192 for each pooled cell. T is in percentage points.], kind: table, placement: auto)

Both models met every selectivity criterion. Each completed 800 requests without truncation and answered all 32 factual checks correctly. Changing the target’s history from 0 to 1 reduced X forecasts from 380/384 to 4/384 for DeepSeek and from 326/384 to 116/384 for Kimi (Table 2). The target effects were 97.92 and 54.69 percentage points. Changing the other worker’s history reduced X forecasts by 1.56 and 3.13 points, respectively.

Exchanging histories while preserving anonymous menus shifted forecasts by 96.35 points for DeepSeek and 51.56 for Kimi (D). Changing both histories together yielded 99.48 and 57.81 points (S). All four one-sided p values were below .000001. The smallest presentation-specific S or D was .438. All presentation-specific T tests passed (p < .00001). T was positive in every set. Changing target history produced more disagreement than any control (Table 3).

#figure(table(columns: 3, align: (left, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Change*], [*DeepSeek*], [*Kimi*],
table.hline(),
[Target history], [754 (98.18%)], [464 (60.42%)],
[Other worker], [16 (2.08%)], [216 (28.13%)],
[Response labels], [16 (2.08%)], [222 (28.91%)],
[Display positions], [16 (2.08%)], [196 (25.52%)],
[Labels and positions], [16 (2.08%)], [242 (31.51%)],
[Exact repetition], [8 (2.08%)], [110 (28.65%)],
table.hline(),), caption: [Predictions of different jobs. The first five rows each use 768 comparisons. The last uses 384.], kind: table, placement: auto)

== Stable averages concealed individual reversals

Kimi’s agreement with the benchmark hardly changed between rounds (298/384 and 296/384). An exploratory breakdown reveals 110 switches, 242 repeated matches and 32 repeated departures. DeepSeek matched the benchmark on 380/384 trials in each round and changed 8/384 forecasts (2.1%).

We also examined response labels (Zheng et al., 2024). Kimi chose X on 233/384 trials when labeled #text(font: "Noto Serif CJK SC")[甲] and 209/384 when labeled #text(font: "Noto Serif CJK SC")[乙]. None of eight exploratory contrasts reached significance after Holm (1979) correction (adjusted p ≥ .214).

== Which comparisons were most influential?

#figure(image("sets.svg", width:100%,alt:"Target effects and exact-repeat disagreements for each payoff set."), caption: [Columns index payoff sets. Shading separates families. Stars mark near copies of today's jobs.], placement:auto)

Kimi’s mean target effect was smallest in the family with the shortest paths (40.63, 66.41 and 57.03 points across families, Figure 1). Within Family 0, near copies yielded 31.25 points and extreme upper yields 50.00. Restricting the analysis to Families 1 and 2 gave 97.27 for DeepSeek and 61.72 for Kimi.

= Why Two Observers Agree

== How much evidence does a choice supply?

In 16 of the 48 set-by-history combinations, a proof by dominance and transitivity requires two observed choices. DeepSeek followed the benchmark on 251/256 such trials and Kimi on 202/256. How many choices would an observer actually need to distinguish two possible preferences?

Consider a worker choosing between jobs by expected utility. Before collection we constructed two possible utility functions for each set to verify that both histories were feasible. The utility of a yield x was

$ u(x) = 10x + w min(x,k). $

The two types share a cutoff k and differ in how much weight w they give gains below it. In Table 1, k = 79 and w is 13 or 40. At weight 13, Pine beats Plum by eight units of summed utility. At 40, Plum wins. The two types also prefer different jobs today. Checking all original histories after collection revealed a regularity. One type predicts all four choices and the other predicts three, without ties. Even when the shortest transitive argument needs two choices, only one distinguishes these two types.

== A threshold reproduces Bayesian forecasts

Suppose the observer gives each type equal prior probability within set, independently for each worker. Treat the menus as given independently of type. Assume independent choices with probability ε of taking the less preferred job, where 0 < ε < .5. The likelihoods of the observed choices under the matching and alternative types are

$ L_1 = (1-epsilon)^4, quad L_2 = epsilon(1-epsilon)^3. $

The three common choices cancel. Sampling a type from this posterior and forecasting its preferred job predicts agreement of 1−ε in both histories. Kimi’s 84.9% agreement in history 0 (326/384) and 69.8% in history 1 (268/384) show an asymmetry relative to that prediction. Unequal prior probabilities or a default toward X would allow such a difference.

Now consider a rule inspired by the study of simple decision heuristics (Gigerenzer & Goldstein, 1996). Predict Y if the target ever chose a job with mean below X over one with mean above X. Otherwise predict X. In Table 1 the totals for Orchid, X, Bamboo and Tea are 357, 416, 422 and 477. Rejecting Bamboo for Orchid crosses X's mean. Rejecting it for Tea does not. This post hoc rule fires exactly once in every history 1 and never in history 0.

Let the rule reverse its forecast with probability ε. It now matches the posterior sampler’s response probabilities on all 384 prompts, for any number of independent repetitions. If the observer also samples the worker’s future error, a reversal probability of 2ε(1−ε) restores equivalence.

== Why a crossing is unavoidable

Follow a path from Y to X along observed choices and dominance relations. Y starts below X in mean. Because X is new, the final step must be dominance, so the preceding job has a higher mean than X. No historical job ties X in mean. Dominance always moves downhill. The first upward crossing of X’s mean must therefore be an observed choice, however long the path.

The argument holds for any score that increases strictly under dominance, ranks X above Y and assigns no past job the score of X. A crossing is necessary for the path, but a crossing alone need not imply one. This tells us where to look for disagreement. The threshold can make a false prediction of Y only in a history that favors X.

As a mathematical illustration, replace Tea in Table 1 with 70, 161, 182. The path through Pine and Plum survives. Tea now totals 413, below X’s 416, and was chosen over Bamboo at 422. The likelihood ratio in Equation 5 stays fixed while the threshold prediction switches to Y.

A second account matches the closest past comparison to today’s jobs (cf. Karlsson et al., 2007). Our prespecified rule minimized summed absolute differences between corresponding yields in either orientation. In the four near-copy sets, Kimi matched the benchmark on 33/64 trials when similarity opposed it and 51/64 when they agreed. Kimi’s overall history-specific rates predict 49.5 matches on the conflict trials. The drop suggests interference from similar examples. DeepSeek matched the benchmark on 63/64 conflicts.

= Experiment 2. Separating the Cues

DeepSeek’s high repeatability motivated a transfer test. After deriving the threshold rule, we froze eight new sets and the tests below. Each worker made six choices. Each preference direction required two observed choices. We balanced presentation across sets and retained the decoding settings. Maximum concurrency rose from four to 44.

== Separating the predictions

Initially, the benchmark, threshold and nearest pair all predict X in history 0 and Y in history 1. We crossed two interventions that preserve the benchmark.

In the first set, raising Peach's upper yield from 256 to 260 and lowering Tea's from 254 to 250 put their totals at 552 and 548. X totals 550. In history 0, Tea was chosen over Bamboo (554), which dominates X. In history 1, Peach was chosen over Bamboo, but Orchid (517) was chosen over Laurel (556), whose maximum falls below X's. The mean rule now predicts Y for both histories. Requiring that the declined job also dominate X gives Y in history 0 and X in history 1.

Separately, swapping two rejections per worker reversed the nearest pair's predictions under raw and log distance. Each condition included all four histories. With both changes and differing histories we also changed only the name queried. Each of 128 core prompts and 16 name variants appeared twice. Eight questions checked factual recall.

We required a target effect of 50 percentage points both when cues aligned and when both cues conflicted, roughly half the original effect. Each single intervention required 25 points.

== Selectivity was lowest under joint conflict

DeepSeek answered all eight factual questions correctly. Of 296 requests, 294 ended normally and two lacked final answers. Both omissions were in history 11. We retained each planned trial and evaluated all four completions. The transfer and name tests fell short of their criteria under every completion.

#figure(table(columns: 4, align: (left, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Intervention*], [*T*], [*Required*], [*Repeat flips*],
table.hline(),
[Neither], [34.38], [50], [7/32],
[Yields only], [40.63], [25], [3/32],
[Pairings only], [28.13–31.25], [25], [14/31],
[Both], [15.63–18.75], [50], [12/31],
table.hline(),), caption: [Target effect T in percentage points and exact repeat changes in Experiment 2. Ranges cover every completion of the two missing answers.], kind: table, placement: auto)

With cues aligned, DeepSeek forecast X on 32/32 trials in history 0 and Y on 11/32 in history 1 (T = 34.38 points). Both single interventions cleared their thresholds (Table 4). With both cues in conflict, T fell to 15.63–18.75 points and the other-worker effect reached 21.88–25.00 points. Six sets had positive T (seven required). History 0 yielded 16/32 X forecasts (22 required). Exchanging histories gave D = −6.25 points (25 required). At most 20/32 prompts elicited identical repeats (24 required). Changing only the queried name shifted forecasts by 15.63 points, positive in four sets (50 points and seven sets required).

Across 254 core forecasts, 166 matched the benchmark, 158 favored X and 134 matched the threshold. All 64 threshold conflicts occurred in history 0, as the crossing argument predicts. DeepSeek favored X on 48 of them.

A related rule predicts Y if Y dominates a job chosen over an alternative with higher mean than X. It matched the benchmark on every transfer item. Where the two diverged in Experiment 1, DeepSeek followed the benchmark 126/128 times and Kimi 88/128 (retrospective).

== Reassigning alternatives shifted both histories

#figure(image("transfer.svg", width:100%,alt:"DeepSeek forecasts of X decline in both histories when pairings are exchanged."), caption: [DeepSeek forecasts of X by history. Capped segments span both assignments of each missing answer. The center line marks equal shares.], placement:auto)

An exploratory comparison reveals which manipulation moved forecasts (Figure 2). In history 0, changing yields alone reversed the threshold prediction, yet DeepSeek still forecast X on 32/32 trials. Rearranging alternatives alone preserved the threshold prediction and reduced X forecasts to 19/32. Seven sets showed a decrease and one stayed constant.

Pooling across yield conditions, the rearrangement reduced X forecasts from 64/64 to 35/64 in history 0 and from 40/64 to 19/62 in history 1. The pooled decrease was 37.50–39.06 points across completions, with the same direction in all eight sets. In history 1 the nearest pair predicted an increase. Even assigning both missing responses to X gives a 29.69-point decrease. Taking the difference between histories largely cancels this common shift.

What changed for the Bayesian observer? In an exploratory analysis we applied Equation 5’s error model to two new, fixed utility functions per set (supplement). Both types favored the chosen job in each altered comparison before and after the swap. With independent errors at a common rate, the likelihoods remain (1−ε)⁶ and ε²(1−ε)⁴. Given exogenous menus and fixed priors, an observer using this posterior and today’s jobs predicts identical forecasts.

== Directional shifts and repeat disagreement

DeepSeek changed 42/142 repeated forecasts, including 36/126 core pairs. In an exploratory analysis, we searched the service’s reasoning text for terms denoting mean and dominance (supplement). Both appeared in 249/254 core responses and in both texts for all 36 core switches. The vocabulary persisted even as forecasts reversed.

On another 26/126 core prompts both forecasts opposed the benchmark. Let R denote the proportion of switches and B the proportion of repeated departures. Each switch contributes one departure and each repeated departure two. For complete balanced data T equals twice benchmark agreement minus one, giving

$ T = 1 - R - 2B. $

Across completions, core T was 29.69–31.25 points. Of the decline from Experiment 1, increased repeat disagreement accounted for 26.04–27.60 points and repeated departures for 40.63. In history 0 the rearrangement raised repeat changes from 0/32 to 15/32. On seven more prompts, two forecasts of X became two forecasts of Y.

= Experiment 3. Whose Counterexample?

The rearrangement in Experiment 2 changed both workers’ records. Does an example pointing against the inferred preference exert more influence when the target personally made that choice? We froze the following design before collection.

== Reassigning a contrary example

In 16 new sets both workers made six choices implying X via two observed choices. We changed two other comparisons. In one set Lin accepted Tea and Peach, passing up Orchid and Apricot, respectively. Shen made the same choices against the reverse alternatives. Shen thus chose a job resembling Y over one resembling X. We moved this example to Lin by exchanging the two workers' pairings. Each worker's inventories and the anonymous menus stayed fixed.

A 1 now marks the presence of the contrary example, with the target coded first. In near trials the target's nearest pair predicts X in 01 and Y in 10. In far trials it predicts X in both. To change proximity we redistributed yield between the middle and upper outcomes of one rejection. We preserved all means, minima, dominance relations, variance rankings and expected utilities for both types from the original source set. One type favors X and predicts all six choices. The other favors Y and predicts four. With these two types and the same error assumptions, the likelihood ratio is invariant.

Each round mixed 128 new prompts with 32 Experiment 1 prompts verbatim, two per set from 16 sets meeting an upper-yield cutoff. We restored the original concurrency of four. We required a difference of at least .50 between old target histories in X rates, at most 4/32 old-item repeat changes and at least 24/32 X forecasts in near 00. In near trials we tested for a higher X rate in 01 than 10 (minimum gap .25) and greater repeat disagreement in 10 than 01 (minimum gap .125). Each required a one-sided paired sign-flip test across 16 sets with Holm-adjusted p ≤ .05. Up to four missing answers required passage under every completion. Unsent trials precluded passage. Far contrasts were descriptive.

== Forecasts favored X across assignments

All 320 responses were valid. The 64 old trials in this run followed the benchmark every time, with 32 forecasts of each job. Near 00 yielded 32/32 X. All prerequisites passed. Moving the contrary example from the other worker to the target reduced near X forecasts from 32/32 to 30/32, a gap of .0625. Repeat disagreement rose from 0/16 to 2/16, meeting its magnitude criterion. Both raw p values were .25 and both adjusted values .50. Neither test passed.

In near 10, each round’s single Y occurred on a different prompt. Both contrasts reflect those same two sets.

DeepSeek forecast X on 31/32 near 11 trials, all 128 far trials and 61/64 trials where the target’s nearest pair predicted Y. In retrospect the threshold and benchmark agreed throughout, matching 317/320 responses.

= General Discussion

People infer preferences from the options available to an agent (Kushnir et al., 2010) and compare the opportunities facing different agents (Jern et al., 2017, 2018). Our experiments with LLMs held even the list of forgone alternatives fixed. Exchanging who faced each comparison shifted forecasts by 96.35 points for DeepSeek and 51.56 for Kimi. Both models used information lost when choices and rejections are recorded separately.

Which comparisons receive weight? In Experiment 2, reversing a numerical cue left forecasts intact in the critical history. Reorganizing comparisons shifted forecasts toward the higher minimum in both histories. Copying the closest example predicts opposite shifts. In Experiment 3, moving one contrary example to the target changed just two forecasts. Together, these patterns favor an account in which the configuration of comparisons shapes the weight each receives.

One candidate explanation concerns the strength of a choice. In the first transfer set, a worker chose Pine over Apricot and Willow over Cypress. Swapping the two rejected jobs changed one type’s winning margins in summed utility from 5 and 38 to 1 and 42. An observer who expects more mistakes in close decisions can treat these records differently. This yields a test for both people and models. Vary the margin of a comparison while keeping the choices and the direction of each utility difference fixed.

The crossing result explains how a single comparison can support the same prediction as a chain of choices. Different rewards and planners can produce identical actions (Armstrong & Mindermann, 2018). Here two observers predict identical responses even with specified preferences and error rates. Model recovery (Wilson & Collins, 2019) calls for testing where predictions diverge. In this task every threshold conflict falls on the X side. Balancing the number of histories favoring each option therefore leaves the diagnostic comparisons unbalanced.

Repeat judgments separate the direction of a forecast from its reproducibility. DeepSeek changed 8/384, 36/126 and 3/128 answers across the three core tasks. Even the two six-choice tasks differed by over 26 percentage points. In Experiment 2, repeated departures contributed more to the decline in selectivity than switches did.

Several features constrain interpretation. We studied forecasts for fictional workers in Chinese. Predictive accuracy for real workers remains open. Names and positions may help locate records. Payoffs covary with path length, and Kimi’s near-copy conflicts depend on history. The exploratory transfer shift spans eight sets. The rearrangement preserves the likelihood ratio for two fixed utility types with a common error rate. Other preferences or errors that depend on utility differences can make the rearrangement informative. We lack a no-history baseline for a default toward X. The text analysis measures term occurrence and leaves the role of each argument open. Experiment 3 had low sensitivity to repeat changes (24.5% detection in one prospective simulation). Materials, concurrency and service periods varied across runs. All 638 complete DeepSeek core repeats reused 128 input tokens, leaving sampling independence uncertain.

Return to the customer who accepted a replacement and declined a refund. The critical detail is whether the two offers came together. Both LLMs used this link between a person, a choice and a forgone alternative. DeepSeek’s forecasts also shifted in parallel for histories supporting opposite preferences. These findings distinguish two components of personalized prediction. Assigning a choice to the right person determines whose experience counts. Weighting comparisons in context determines what the observer learns from that experience.

= Declaration of Generative AI Use

OpenAI Codex assisted with literature review, task design, collection and analysis code, mathematical checks, critical review, translation, writing and typesetting. This revision used Codex based on GPT-6 in December 2026. Earlier build identifiers were unavailable. AI-assisted critique prompted the threshold and directional analyses. DeepSeek Flash and Kimi K3.1 Pro supplied the responses. We scored final answers. A separate exploratory check counted terms in DeepSeek’s returned text after scoring.

#pagebreak()

= References

#set par(hanging-indent: 0.125in,first-line-indent: 0pt)
#set align(left)

Armstrong, S., & Mindermann, S. (2018). Occam's razor is insufficient to infer the preferences of irrational agents. _Advances in Neural Information Processing Systems, 31_. #link("https://papers.nips.cc/paper/2018/hash/d89a66c7c80a29b1bdbab0f2a1a94af8-Abstract.html")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)papers.#h(0pt, weak:true)nips.#h(0pt, weak:true)cc/#h(0pt, weak:true)paper/#h(0pt, weak:true)2018/#h(0pt, weak:true)hash/#h(0pt, weak:true)d89a66c7c80a#h(0pt, weak:true)29b1bdbab0f2#h(0pt, weak:true)a1a94af8-Abstract.#h(0pt, weak:true)html]

Baker, C. L., Saxe, R., & Tenenbaum, J. B. (2009). Action understanding as inverse planning. _Cognition, 113_(3), 329–349. #link("https://doi.org/10.1016/j.cognition.2009.07.005")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2009.#h(0pt, weak:true)07.#h(0pt, weak:true)005]

Binz, M., & Schulz, E. (2023). Using cognitive psychology to understand GPT-3. _Proceedings of the National Academy of Sciences, 120_(6), e2218523120. #link("https://doi.org/10.1073/pnas.2218523120")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1073/#h(0pt, weak:true)pnas.#h(0pt, weak:true)2218523120]

Brynjolfsson, E., Li, D., & Raymond, L. (2025). Generative AI at work. _The Quarterly Journal of Economics, 140_(2), 889–942. #link("https://doi.org/10.1093/qje/qjae044")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1093/#h(0pt, weak:true)qje/#h(0pt, weak:true)qjae044]

Ellis, K., & Huang, W. (2026). _Should I state or should I show? Aligning AI with human preferences_ (arXiv:2603.29317v4) \[Preprint\]. #link("https://arxiv.org/abs/2603.29317v4")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2603.#h(0pt, weak:true)29317v4]

Gigerenzer, G., & Goldstein, D. G. (1996). Reasoning the fast and frugal way: Models of bounded rationality. _Psychological Review, 103_(4), 650–669. #link("https://doi.org/10.1037/0033-295X.103.4.650")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1037/#h(0pt, weak:true)0033-295X.#h(0pt, weak:true)103.#h(0pt, weak:true)4.#h(0pt, weak:true)650]

Handa, K., Tamkin, A., McCain, M., Huang, S., Durmus, E., Heck, S., Mueller, J., Hong, J., Ritchie, S., Belonax, T., Troy, K. K., Amodei, D., Kaplan, J., Clark, J., & Ganguli, D. (2025). _Which economic tasks are performed with AI? Evidence from millions of Claude conversations_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2503.04761")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2503.#h(0pt, weak:true)04761]

Hayes, W. M., Yax, N., & Palminteri, S. (2025). Relative value encoding in large language models: A multi-task, multi-model investigation. _Open Mind, 9_, 709–725. #link("https://doi.org/10.1162/opmi_a_00209")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1162/#h(0pt, weak:true)opmi_a_00209]

Holm, S. (1979). A simple sequentially rejective multiple test procedure. _Scandinavian Journal of Statistics, 6_(2), 65–70. #link("https://www.jstor.org/stable/4615733")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)www.#h(0pt, weak:true)jstor.#h(0pt, weak:true)org/#h(0pt, weak:true)stable/#h(0pt, weak:true)4615733]

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people's preferences through inverse decision-making. _Cognition, 168_, 46–64. #link("https://doi.org/10.1016/j.cognition.2017.06.017")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2017.#h(0pt, weak:true)06.#h(0pt, weak:true)017]

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people's preferences through inverse decision-making.” _Cognition, 175_, 201. #link("https://doi.org/10.1016/j.cognition.2018.03.012")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2018.#h(0pt, weak:true)03.#h(0pt, weak:true)012]

Karlsson, L., Juslin, P., & Olsson, H. (2007). Adaptive changes between cue abstraction and exemplar memory in a multiple-cue judgment task with continuous cues. _Psychonomic Bulletin & Review, 14_(6), 1140–1146. #link("https://doi.org/10.3758/BF03193103")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)3758/#h(0pt, weak:true)BF03193103]

#colbreak()

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). _Can an LLM learn preferences from choice data?_ (Version 3) \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.07345v3")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)07345v3] (Original work published 2024)

Kushnir, T., Xu, F., & Wellman, H. M. (2010). Young children use statistical sampling to infer the preferences of other people. _Psychological Science, 21_(8), 1134–1140. #link("https://doi.org/10.1177/0956797610376652")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1177/#h(0pt, weak:true)095679761037#h(0pt, weak:true)6652]

Li, C., Mieczkowski, E., Valera, V., Vélez, N., & Griffiths, T. L. (2026). Do large language models resolve fairness–efficiency trade-offs like people? _Proceedings of the Annual Meeting of the Cognitive Science Society, 48_, 4602–4609. #link("https://escholarship.org/uc/item/65m873sn")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)escholarship#h(0pt, weak:true).#h(0pt, weak:true)org/#h(0pt, weak:true)uc/#h(0pt, weak:true)item/#h(0pt, weak:true)65m873sn]

Moore, J., Cooper, N., Overmark, R., Cibralic, B., Jones, C. R., & Haber, N. (2025). Do large language models have a planning theory of mind? Evidence from MindGames: A multi-step persuasion task. _Second Annual Conference on Language Modeling_, 2170–2200. #link("https://doi.org/10.52202/087201-0082")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)52202/#h(0pt, weak:true)087201-0082]

Rahwan, I., Cebrian, M., Obradovich, N., Bongard, J., Bonnefon, J.-F., Breazeal, C., Crandall, J. W., Christakis, N. A., Couzin, I. D., Jackson, M. O., Jennings, N. R., Kamar, E., Kloumann, I. M., Larochelle, H., Lazer, D., McElreath, R., Mislove, A., Parkes, D. C., Pentland, A., … Wellman, M. (2019). Machine behaviour. _Nature, 568_, 477–486. #link("https://doi.org/10.1038/s41586-019-1138-y")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1038/#h(0pt, weak:true)s41586-019-1138-y]

Reddy, A., Kim, T. M., McCoy, L. G., Ramaswamy, A., Wang, X., Eiss, B., Ganti, A., Acholonu-Fomin, N., Fortenko, A., Sanapala, S., Kim, S. E., Gupta, S., Nadkarni, G., Shah, N. H., Topol, E., Luo, L., & Rajpurkar, P. (2026). Abandonment of safe medical advice by large language models under patient resistance. _Science, 394_(6831), 1461–1466. #link("https://doi.org/10.1126/science.ael6556")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1126/#h(0pt, weak:true)science.#h(0pt, weak:true)ael6556]

Tversky, A., & Simonson, I. (1993). Context-dependent preferences. _Management Science, 39_(10), 1179–1189. #link("https://doi.org/10.1287/mnsc.39.10.1179")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1287/#h(0pt, weak:true)mnsc.#h(0pt, weak:true)39.#h(0pt, weak:true)10.#h(0pt, weak:true)1179]

Wilson, R. C., & Collins, A. G. E. (2019). Ten simple rules for the computational modeling of behavioral data. _eLife, 8_, e49547. #link("https://doi.org/10.7554/eLife.49547")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)7554/#h(0pt, weak:true)eLife.#h(0pt, weak:true)49547]

Zheng, C., Zhou, H., Meng, F., Zhou, J., & Huang, M. (2024). Large language models are not robust multiple choice selectors. _International Conference on Learning Representations_. #link("https://iclr.cc/virtual/2024/poster/17638")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)iclr.#h(0pt, weak:true)cc/#h(0pt, weak:true)virtual/#h(0pt, weak:true)2024/#h(0pt, weak:true)poster/#h(0pt, weak:true)17638]

Zhu, J.-Q., & Griffiths, T. L. (2024). Incoherent probability judgments in large language models. _Proceedings of the Annual Meeting of the Cognitive Science Society, 46_. #link("https://cocosci.princeton.edu/papers/zhu2024incoherent.pdf")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)cocosci.#h(0pt, weak:true)princeton.#h(0pt, weak:true)edu/#h(0pt, weak:true)papers/#h(0pt, weak:true)zhu2024incoh#h(0pt, weak:true)erent.#h(0pt, weak:true)pdf]

Zhu, J.-Q., Yan, H., & Griffiths, T. L. (2024). Recovering mental representations from large language models with Markov chain Monte Carlo. _Proceedings of the Annual Meeting of the Cognitive Science Society, 46_. #link("https://cocosci.princeton.edu/papers/zhu2024recovering.pdf")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)cocosci.#h(0pt, weak:true)princeton.#h(0pt, weak:true)edu/#h(0pt, weak:true)papers/#h(0pt, weak:true)zhu2024recov#h(0pt, weak:true)ering.#h(0pt, weak:true)pdf]
