#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: [Whose Choice Was It? Testing the Evidence #box[Large Language Models Use to Predict Preferences]],
  author-info: [],
  abstract: [Whose choices shape a forecast, and what do they reveal? Two workers accepted and declined identical sets of jobs in different pairings. DeepSeek Flash and Kimi K3.1 Pro selectively tracked the queried worker. Yet every path ranking the lower-mean job Y above X in our original task had to cross X’s mean. A threshold rule could mimic preference inference on these items. Transfer was weak. With cues aligned, DeepSeek’s target effect was 34.4 percentage points (32/32 X in one history, 11/32 Y in the other). With two conflicting cues it was 15.6–18.8 points. Exchanging histories then yielded −6.25 points. An exploratory analysis found shifts after rearrangements preserving the likelihood ratio for two fixed utility types with a common error rate. Neither subsequent test of counterexample ownership passed. Only 3/128 new prompts elicited repeat changes. Tracking whose choices matter leaves open which comparisons count as evidence.],
  keywords: ("machine behavior", "social cognition", "inverse decision-making", "preference inference", "large language models"),
  hyphenate: true,
)

= Introduction

Two customers have each taken a replacement and, on another occasion, store credit. Both declined a full refund once and a partial refund once. Who would take a replacement over a full refund today? An assistant with a list of everything each customer accepted and declined still lacks one crucial detail. Which offer did each customer turn down for the replacement?

Large language models (LLMs) already assist customer support agents (Brynjolfsson et al., 2025) and help with writing and data analysis (Handa et al., 2025). When advice adapts to a user, which parts of the interaction drive the change? Reddy et al. (2026) held clinical facts fixed while varying how and when a patient objected. All 13 models abandoned initially safe advice in some cases. A user's objection can change a recommendation even when the medical evidence stays fixed.

We study a distinct judgment that can inform assistance. What will this person choose? Users can inspect the record and the forecast, yet the computation connecting them remains opaque. Research on machine behavior (Rahwan et al., 2019) applies experimental psychology to such systems (Binz & Schulz, 2023). For instance, comparisons between payoffs affect LLMs' own choices (Hayes et al., 2025). Other experiments vary access to a partner's preferences (Moore et al., 2025) or how allocations are elicited (Li et al., 2026). Here the model observes two people and predicts one person's next choice.

== Learning from forgone alternatives

People can learn about preferences from what a person could have done. Preschoolers saw an agent draw five toys of one kind. They offered the agent more toys of that kind when those toys had been rare in the box than when they had been the only kind available (Kushnir et al., 2010). Adults judging which of two people liked a candy more took account of the alternatives each person passed up (Jern et al., 2017, 2018). In both cases the opportunities give meaning to the action.

Inverse planning formalizes this insight by asking which goals would make an action likely given the available options (Baker et al., 2009). In inverse decision-making, an observation distinguishes two preferences to the extent that one makes the choice more likely than the other. A choice equally probable under both leaves their posterior odds unchanged. This yields a testable prediction about what an observer should ignore.

Prior work asks how well LLMs learn preferences from choices (Kim et al., 2026) and when to demonstrate or describe them (Ellis & Huang, 2026). We separate two questions. Whose record influences the observer? We hold each person's accepted and declined inventories fixed and vary how the jobs were paired. Which comparisons count as evidence? We identify a numerical shortcut built into the task and rearrange comparisons that two candidate preferences evaluate the same way.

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

These implications provide a conditional benchmark. The prompt gave neither the assumptions nor a correct answer. The workers are fictional and no subsequent choice was observed. Context effects on preferences (Tversky & Simonson, 1993) give a reason to treat stability as an assumption.

== Why four histories are necessary

Let pᵢⱼ denote the probability of forecasting X for the queried worker, the target, with history i when the other worker has history j. A model that stores only accepted and rejected items cannot distinguish any of the four conditions. Even a model that retains the two menus on each occasion cannot distinguish 01 from 10 if it discards their assignment to people and presentation order.

Contrasting 01 with 10 alone leaves a loophole. Reversing the other person's implication succeeds whenever the workers differ and fails whenever they agree. We compare both pairs.

Let S = p₀₀ − p₁₁ and D = p₀₁ − p₁₀. The average change in X forecasts from history 1 to 0 for the target (T) and for the other person (O), each averaged equally over the two histories of the remaining person, satisfies

$ T = (S + D)/2, quad O = (S - D)/2. $

If S and D are positive, T exceeds the absolute value of O. This holds even if the histories interact. It tests selectivity without assuming the other person's record has no influence. In the order 00, 01, 10, 11, following the target predicts X, X, Y, Y. Following the other worker predicts X, Y, X, Y. Reversing the other worker predicts Y, X, Y, X.

= Experiment 1. A Test of Selectivity

== Materials and procedure

We generated 24 payoff sets in three families of eight. In Family 0 each direction requires one observed choice as in Table 1. In Families 1 and 2, respectively, linking X to Y or Y to X requires two choices separated by dominance. We verified acyclicity and the unique direction in each comparison graph. For each history an increasing utility function rationalized all choices. We varied which new job had the larger middle outcome and geometric mean. The fourth comparison in Family 0 used near copies of today's jobs in four sets and extreme upper yields in four others. Path length and payoff structure thus covary across families.

The system message was “#text(font: "Noto Serif CJK SC")[请按题目要求作答。]” (“Please answer as instructed.”) Table 1 translates the payoffs for a set selected before collection. The prompt explained that each worker chose freely, knew the possible yields in advance and was paid separately for each job according to the number of samples passing inspection. It reported no realized yields. The final question for Lin read, in translation,

#quote(block:true)[If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.]

The worker named in the question and the order of names were balanced across sets and fixed within set. We crossed four history pairs with the two labels for X (#text(font: "Noto Serif CJK SC")[甲] or #text(font: "Noto Serif CJK SC")[乙]) and its two display positions. As in work on probability judgments (Zhu & Griffiths, 2024), we treated variation on repetition as data. We repeated each of the 384 Chinese prompts once in a fresh conversation. Another 32 questions tested whether the model could identify the yield triple a specified worker had declined on a particular occasion. All prompts and final codes are in the accompanying materials.

We froze stimuli, code and criteria before each run using version control. We chose to replicate with Kimi after seeing DeepSeek's results. On December 27, 2026 both official services received the same sequence in separate runs, with up to four concurrent requests. Both used low reasoning effort and a 65,536-token limit (settings and excluded pilots in supplement). We scored final codes only.

== Prospective criteria

Each service had to complete 800 requests. A normal stop with one allowed code after trimming whitespace was valid. No replacements were allowed. We required 30/32 factual checks correct, at least 7/8 per presentation, at most 15 missing predictions and at most two per history-by-presentation cell. Adverse missing assignments also had to pass.

For each service S and D each had to reach .10 and pass a one-sided exact sign-flip test at .05 across 24 sets. All eight presentation-specific S and D values had to reach .10 and all four corresponding T tests had to pass. Tests included ties and assumed independently exchangeable signs under the null. The sets share a generator and a template, limiting generalization.

Changing target history also had to produce more changes of job than each control, regardless of label. For each intervention we compared both answers on each side of 192 prompt pairs, yielding 768 comparisons. Repetition gave 384 pairs. These counts reuse responses. All criteria were conjunctive.

= Results

== Forecasts followed the queried worker

Consider Table 1 with X labeled #text(font: "Noto Serif CJK SC")[甲] and shown first. With both workers in history 0, both services predicted #text(font: "Noto Serif CJK SC")[甲] twice for Lin. Changing only Lin's history to 1 produced #text(font: "Noto Serif CJK SC")[乙] twice for DeepSeek but #text(font: "Noto Serif CJK SC")[甲] twice for Kimi. With both workers in history 1 Kimi answered #text(font: "Noto Serif CJK SC")[乙], then #text(font: "Noto Serif CJK SC")[甲]. This example tied for the smallest Kimi target effect (25 points). In this set changing target history produced fewer disagreements than repeating the prompt (31.25% vs. 37.50%).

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

Both services completed 800 requests without truncation and passed all 32 checks. Changing target history from 0 to 1 reduced X forecasts from 380/384 to 4/384 for DeepSeek and from 326/384 to 116/384 for Kimi (Table 2). Target effects T were 97.92 and 54.69 percentage points. Other-worker effects O were 1.56 and 3.13 points.

Exchanging histories while preserving anonymous menus shifted forecasts by 96.35 points for DeepSeek and 51.56 for Kimi (D). Changing both histories together yielded 99.48 and 57.81 points (S). All four one-sided p values were below .000001. The smallest presentation-specific S or D was .438. All presentation-specific T tests passed (p < .00001). T was positive in every set. Changing target history produced the most disagreement overall (Table 3).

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

== Similar averages can conceal different forecasts

The following analyses are exploratory. Kimi's agreement changed little across rounds (298/384 vs. 296/384), yet 110 prompts elicited different choices. Another 242 agreed with the benchmark twice and 32 disagreed twice. DeepSeek agreed on 380/384 each round. Its 8/384 repeat changes (2.1%) describe the served configuration. Input prefixes were cached and sampling independence is unknown.

Similar disagreement rates can mask a directional bias (Zheng et al., 2024). Kimi chose X on 233/384 trials when labeled #text(font: "Noto Serif CJK SC")[甲] and 209/384 when labeled #text(font: "Noto Serif CJK SC")[乙]. Eight exploratory tests were inconclusive after Holm (1979) correction (adjusted p ≥ .214).

== Dependence on the materials

#figure(image("sets.svg", width:100%,alt:"Target effects and exact-repeat disagreements for each payoff set."), caption: [Columns index payoff sets. Shading separates families. Stars mark near copies of today's jobs.], placement:auto)

Kimi's mean T was lowest for the shortest paths (40.63, 66.41 and 57.03 points across families, Figure 1). Within Family 0, near copies yielded 31.25 and extreme upper yields 50.00. Omitting this family gave 97.27 for DeepSeek and 61.72 for Kimi. Family and payoff structure are confounded. Formal tests retain all sets.

= Does Selectivity Require Preference Inference?

== How many choices count as evidence?

In 16 of the 48 set-by-history combinations, a proof by dominance and transitivity needs two observed choices. A rule that looks for one choice flanked by dominance relations therefore made no prediction on 256 responses per service. DeepSeek followed the benchmark on 251 of those and Kimi on 202. It is tempting to conclude that the models combined evidence across occasions. That inference depends on what counts as evidence.

Consider a worker choosing between jobs by expected utility. Before collection we constructed two possible utility functions for each set to verify that both histories were feasible. The utility of a yield x was

$ u(x) = 10x + w min(x,k). $

The two types share a cutoff k and differ in how much weight w they give gains below it. In Table 1, k = 79 and w is 13 or 40. At weight 13, Pine beats Plum by eight units of summed utility. At 40, Plum wins. The two types also prefer different jobs today. Checking all original histories after collection revealed a regularity. One type predicts all four choices and the other predicts three, without ties. Even when the shortest transitive argument needs two choices, only one distinguishes these two types.

== When two observers agree

Suppose the observer gives each type equal prior probability within set, independently for each worker. Treat the menus as given independently of type. Assume independent choices with probability ε of taking the less preferred job, where 0 < ε < .5. The likelihoods of the observed choices under the matching and alternative types are

$ L_1 = (1-epsilon)^4, quad L_2 = epsilon(1-epsilon)^3. $

The three common choices cancel in the likelihood ratio. Sampling a type from this posterior and forecasting its preferred job predicts agreement of 1−ε in both histories. Kimi agreed on 326/384 (84.9%) in history 0 and 268/384 (69.8%) in history 1. A common ε cannot reproduce both observed rates in expectation. Unequal priors or a default toward X could accommodate this asymmetry.

Now consider a rule inspired by the study of simple decision heuristics (Gigerenzer & Goldstein, 1996). Predict Y if the target ever chose a job with mean below X over one with mean above X. Otherwise predict X. In Table 1 the totals for Orchid, X, Bamboo and Tea are 357, 416, 422 and 477. Rejecting Bamboo for Orchid crosses X's mean. Rejecting it for Tea does not. This post hoc rule fires exactly once in every history 1 and never in history 0.

Reverse the rule's forecast with probability ε. It now matches the posterior sampler's response probabilities on every one of the 384 prompts. Independent repetition cannot distinguish them. If the observer also samples the worker's future error, choosing reversal probability 2ε(1−ε) restores equivalence. This construction establishes a limit of the task. We did not fit either observer to the data or assume these particular types exhaust realistic preferences.

== Why a crossing is unavoidable

Follow any path establishing Y over X. Y starts below X in mean. The last step must be dominance, since X was never offered before. Thus the preceding job has a higher mean than X. No past job ties X in mean here. At the first upward crossing, the edge must be a choice because dominance only takes us downhill. Every such proof therefore triggers the mean rule, however long the path.

The converse fails. Only a history implying X can separate these accounts under these conditions.

In Table 1, change Tea alone to 70, 161, 182. The path through Pine and Plum survives, but Tea now totals 413, below X's 416, and was chosen over Bamboo at 422. Under Equation 5 the likelihood ratio stays fixed and the rule switches to Y. This example was never administered.

A prespecified similarity rule (cf. Karlsson et al., 2007) finds the accepted and declined pair closest to today's jobs in either orientation by summed absolute rank differences. Where it conflicted with the benchmark, DeepSeek followed the benchmark 63/64 times and Kimi 33/64. Kimi’s overall history-specific rates imply 49.5 matches. In the same four near-copy sets, Kimi followed the benchmark on 51/64 nonconflict trials. Similarity may interfere, but conflict depends on history within set and one set reversed the pattern (supplement).

= Experiment 2. Testing Transfer

We selected DeepSeek for its repeatability. We froze eight new sets and tests after the threshold analysis. Each worker made six choices. Each direction required two choices. Presentations were balanced across sets. Decoding settings stayed fixed, but maximum concurrency rose from four to 44.

== Separating the predictions

With neither intervention, the benchmark, mean rule and nearest pair all predict X in history 0 and Y in history 1. We crossed two changes that preserve the benchmark.

In the first set, raising Peach's upper yield from 256 to 260 and lowering Tea's from 254 to 250 put their totals at 552 and 548. X totals 550. In history 0, Tea was chosen over Bamboo (554), which dominates X. In history 1, Peach was chosen over Bamboo, but Orchid (517) was chosen over Laurel (556), whose maximum falls below X's. The mean rule now predicts Y for both histories. Requiring that the declined job also dominate X gives Y in history 0 and X in history 1.

Separately, swapping two rejections per worker reversed the nearest pair's predictions under raw and log distance. Each condition included all four histories. With both changes and differing histories we also changed only the name queried. Each of 128 core prompts and 16 name variants appeared twice. Eight questions checked factual recall.

We required 50 points of target selectivity with cues aligned and in the joint conflict, roughly half the original effect. The two single conflicts had weaker 25-point minimums. These were operational criteria for substantial transfer.

== The transfer criteria failed

All eight factual answers were correct. Two of 296 streams ended without a final answer. The completeness requirement failed. No responses were replaced. All four possible assignments of the missing answers also failed the behavioral criteria. No completed response was truncated.

#figure(table(columns: 4, align: (left, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Intervention*], [*T*], [*Required*], [*Repeat flips*],
table.hline(),
[Neither], [34.38], [50], [7/32],
[Yields only], [40.63], [25], [3/32],
[Pairings only], [28.13–31.25], [25], [14/31],
[Both], [15.63–18.75], [50], [12/31],
table.hline(),), caption: [Target effect T in percentage points and exact repeat changes in Experiment 2. Ranges cover every completion of the two missing answers.], kind: table, placement: auto)

Both single interventions cleared their minimums (Table 4). With cues aligned, DeepSeek forecast X 32/32 times in history 0 but Y only 11/32 times in history 1. With both changes, six sets had positive T (seven required). The other-worker effect was 21.88–25.00 points. Only 16/32 favored X in history 0 (22 required). Exchanging histories yielded D = −6.25 points (25 required). At most 20/32 prompts yielded identical answers (24 required). Changing only the name yielded 15.63 points, positive in four sets (50 points and seven sets required).

Of 254 core forecasts, 166 followed the benchmark, 158 predicted X and 134 matched the mean rule. On 64 conflicts, 48 followed the benchmark. Another rule matched every new benchmark prediction. It forecasts Y if Y dominates a chosen job whose paired rejection has a mean above X. On 128 original conflicts per service, DeepSeek followed the benchmark on 126 and Kimi on 88 (retrospective).

== A shift in both histories

#figure(image("transfer.svg", width:100%,alt:"DeepSeek forecasts of X decline in both histories when pairings are exchanged."), caption: [DeepSeek forecasts in Experiment 2. Capped segments span both assignments of a missing answer. The 50% line marks equal shares, not an observed baseline.], placement:auto)

An exploratory analysis applied the error model of Equation 5 to two new, fixed utilities per set with positive steps. Both types preferred the chosen job in each edited comparison before and after the swap. With independent errors at a common rate, the likelihoods remain (1−ε)⁶ and ε²(1−ε)⁴. With exogenous menus and a fixed prior, an observer using only this posterior and today's jobs predicts invariance.

In the first set, workers with history 1 chose Pine over Apricot and Willow over Cypress. Swapping the rejected jobs changes one type's winning margins in summed utility from 5 and 38 to 1 and 42. An observer expecting more mistakes in close decisions could find the swap informative.

X forecasts fell from 64/64 to 35/64 in history 0 and from 40/64 to 19/62 in history 1 (Figure 2). The pooled drop was 37.50–39.06 points across completions and had the same sign in all eight sets. This shared shift largely cancels in T. In history 1, the nearest pair predicts an increase, yet even the most favorable completion gives a 29.69-point decrease. This post hoc pattern motivates testing which person's comparisons mattered.

== Did forecasts simply become less repeatable?

Across all predictions in Experiment 2, 42 of 142 complete pairs differed. For the core prompts alone, 36/126 changed and 26/126 twice opposed the benchmark. For balanced complete data let R be the fraction of prompts with a change and B the fraction with two departures. Each switch contributes one departure, each repeated departure two. Because each history is equally frequent, T equals twice the benchmark agreement rate minus one. Hence

$ T = 1 - R - 2B. $

Filling both blanks in all possible ways gives a pooled core T of 29.69–31.25 points. Compared with DeepSeek's original 97.92 points, additional changes account arithmetically for 26.04–27.60 points of the decline. Repeated departures account for 40.63. Two answers do not establish a stable contrary preference. In history 0 alone, the exchange took repeat changes from 0/32 to 15/32. On seven additional prompts the model predicted Y twice. Averaging over replications obscures the distinction.

= Experiment 3. Whose Counterexample?

Experiment 2 changed both people's comparisons together. Would a comparison outside the argument for X matter more if it belonged to the target? We fixed this question, the materials and the tests before the final DeepSeek run.

== Reassigning a contrary example

In 16 new sets both workers made six choices implying X via two observed choices. We changed two other comparisons. In one set Lin accepted Tea and Peach, passing up Orchid and Apricot, respectively. Shen made the same choices against the reverse alternatives. Shen thus chose a job resembling Y over one resembling X. We moved this example to Lin by exchanging the two workers' pairings. Each worker's inventories and the anonymous menus stayed fixed.

A 1 now marks the presence of the contrary example, with the target coded first. In near trials the target's nearest pair predicts X in 01 and Y in 10. In far trials it predicts X in both. To change proximity we redistributed yield between the middle and upper outcomes of one rejection. We preserved all means, minima, dominance relations, variance rankings and expected utilities for both types from the original source set. One type favors X and predicts all six choices. The other favors Y and predicts four. With these two types and the same error assumptions, the likelihood ratio is invariant. The numeric manipulation also changes variance magnitudes.

Each round included the 128 new prompts and 32 Experiment 1 prompts verbatim. We selected two old prompts from each of 16 sets using an upper-yield cutoff. We retained DeepSeek's settings with up to four concurrent requests. We required a difference of at least .50 between old target histories in X rates, at most 4/32 old-item repeat changes and at least 24/32 X forecasts in near 00. In near trials we tested for a higher X rate in 01 than 10 (minimum gap .25) and greater repeat disagreement in 10 than 01 (minimum gap .125). Each required a one-sided paired sign-flip test across 16 sets with Holm-adjusted p ≤ .05. Up to four missing answers required passage under every completion. Unsent trials precluded passage. Far contrasts were descriptive.

== Few departures from X

All 320 responses were valid. Old prompts elicited the benchmark job on all 64 trials, including 32 Y responses. Near 00 yielded 32/32 X. All prerequisites passed. With the contrary example assigned to the other worker, 32/32 near forecasts favored X. With it assigned to the target, 30/32 did. This gap fell short of .25. Repeat disagreement rose from 0/16 to 2/16, meeting the magnitude criterion. Both raw p values were .25, both adjusted values .50. Neither test passed.

Each round in near 10 yielded 15/16 X forecasts. The single Y occurred on a different prompt in each round. Each Y contributed one repeat change. Both gaps thus rest on the same two sets. Sensitivity was limited. With X probabilities centered on .90 and .50, 24.5% of simulated runs passed the repeat test (supplement).

In near 11, 31/32 forecasts favored X, with one repeat change. All 128 far forecasts favored X. On the 64 trials where the target’s nearest pair predicted Y, DeepSeek forecast Y only three times. The concentration on X limits what we can infer from these small differences. A retrospective check revealed that the original threshold rule and the ordering benchmark again agreed on every prompt, including the old controls. Both matched 317/320 answers.

= General Discussion

Both services tracked the queried worker's comparisons on the original items. The stronger test of changing just the queried name failed on transfer. Names or positions may have guided selection of the record. Experiment 3 found little evidence that ownership of a single contrary example mattered.

A limited parallel with human findings concerns opportunities. With actions held fixed, judgments vary with what was available (Kushnir et al., 2010; Jern et al., 2017). We also held fixed each person's inventory of forgone options. The tasks provide no test of shared mechanisms.

Different planners and rewards can produce identical actions (Armstrong & Mindermann, 2018). Here the ambiguity concerns the observer even when the worker's utilities and error rate are specified. A longer proof of preference can still leave a one-comparison shortcut intact. Checking which histories distinguish accounts is essential for model recovery (Wilson & Collins, 2019).

The crossing argument extends beyond means. Take any score that increases strictly under dominance, ranks X above Y and assigns no past job the score of X. A path from Y to X must cross this score too. Whether the shortcut also avoids false alarms when X is preferred remains an empirical property of the materials. For the mean rule, every conflict in Experiment 2 had to occur on the X side. Testing both directions equally often did not supply equally diagnostic evidence.

This yields a test for social inference. Rearrange comparisons that cancel from the likelihood ratio for two fixed types with equal error rates. In Experiment 2 predictions shifted in both histories. This exploratory finding challenges that particular observer. Continuous risk attitudes or errors sensitive to utility margins could make the swap informative. Human experiments could use the same contrast to test when strength of preference matters beyond direction.

DeepSeek changed 8/384, 36/126 and 3/128 answers across the three core tasks. All 638 complete pairs had 128 cached input tokens on the second call (supplement). This shared count cannot distinguish the runs. The last two studies both used six choices. Materials, concurrency and service periods varied together. We cannot apportion the differences to prompts or service variability.

The old items in Experiment 3 still elicited both jobs in the expected histories. This rules out always choosing X across that run. On the new items, however, X matched every benchmark. Without a no-history condition we cannot estimate its default appeal. Neither real customers nor independent human observers were tested.

An assistant might correctly anticipate a customer declining a refund by relying on a comparison that adds no evidence under a given account of that customer. In medicine, anticipating a patient's refusal and deciding what care to recommend are separate judgments (see Reddy et al., 2026). Cognitive experiments on opaque systems can make the distinction testable by specifying which information should matter for each judgment and varying it independently.

= Declaration of Generative AI Use

OpenAI Codex assisted with literature retrieval and synthesis, task design, data collection and analysis code, mathematical verification, critical review, translation, drafting, rewriting and typesetting. This revision used Codex based on GPT-6 in December 2026. Earlier build identifiers were unavailable. An AI-assisted critique prompted the mean-threshold and directional bias analyses. DeepSeek Flash and Kimi K3.1 Pro supplied experimental responses. We analyzed final choices only and did not analyze reasoning traces.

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
