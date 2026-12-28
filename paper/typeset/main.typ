#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: [Whose Choice Was It? A Behavioral Test of #box[Preference Inference in Large Language Models]],
  author-info: [],
  abstract: [How does an AI assistant predict a person's next choice? We adapted experiments on human preference learning to study large language models (LLMs) as observers. Two workers accepted the same jobs and declined the same alternatives. We varied which alternatives each worker passed up on each occasion. Across 24 payoff sets, changing the queried worker's pairings shifted forecasts by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Exact repeats yielded different forecasts 2.1% and 28.6% of the time. A Bayesian observer and a simple mean threshold could produce identical response probabilities on all original prompts. DeepSeek failed a transfer test. Exploratory analyses showed that rearranging comparisons uninformative to this observer reduced forecasts of the higher-mean job in all eight new sets. Behavioral tests of opaque systems can distinguish whose choices matter from what those choices reveal about preferences.],
  keywords: ("machine behavior", "social cognition", "inverse decision-making", "preference inference", "large language models"),
  hyphenate: true,
)

= Introduction

Two customers have each taken a replacement and, on another occasion, store credit. Both declined a full refund once and a partial refund once. Who would take a replacement over a full refund today? An assistant with a list of everything each customer accepted and declined still lacks one crucial detail. Which offer did each customer turn down for the replacement?

Large language models (LLMs) already assist customer support agents (Brynjolfsson et al., 2025). Analysis of millions of interactions also documents their use in writing, programming and data analysis (Handa et al., 2025). An assistant may have to anticipate what a particular person wants. Users can inspect the record and the recommendation, yet the computation linking the two is largely opaque. How can we study the way such a system uses evidence?

Research on machine behavior (Rahwan et al., 2019) offers one approach. By changing one relation at a time and tracing the consequences for judgment, cognitive psychologists can study how an opaque system organizes information (Binz & Schulz, 2023; Zhu et al., 2024).

For example, past comparisons influenced LLMs' own choices even with the full reward record available (Hayes et al., 2024). Moore et al. (2025) varied whether a persuader had to infer a partner's preferences. Li et al. (2026) compared selecting an allocation with constructing one. Here the LLM observes two people and predicts one person's next choice.

== Learning from forgone alternatives

People can learn about preferences from what a person could have done. Preschoolers saw an agent draw five toys of one kind. They offered the agent more toys of that kind when those toys had been rare in the box than when they had been the only kind available (Kushnir et al., 2010). Adults judging which of two people liked a candy more took account of the alternatives each person passed up (Jern et al., 2017, 2018). In both cases the opportunities give meaning to the action.

Inverse planning formalizes this insight by asking which goals would make an action likely given the available options (Baker et al., 2009). In inverse decision-making, an observation distinguishes two preferences to the extent that one makes the choice more likely than the other. A choice equally probable under both leaves their posterior odds unchanged. This yields a testable prediction about what an observer should ignore.

Work on LLMs has asked how well choices reveal a user's preferences (Kim et al., 2026) and when people should demonstrate or describe them (Ellis & Huang, 2026). We ask a complementary question. Can a model respond selectively to one person's history yet also respond to changes that leave the evidence for that person's preferences intact?

We extend the human paradigms in two steps. First, we fix even the set of alternatives each person declined and vary which rejection went with which choice, independently for the two people. Then we rearrange comparisons while preserving the evidence that distinguishes two proposed preferences. This separates the source of evidence from its diagnostic value.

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

A difference between 01 and 10 alone leaves a loophole. An observer could read only the other person's history and reverse its implication. That would succeed whenever the two histories differ. It would fail whenever they agree. We therefore compare both pairs of conditions.

Let S = p₀₀ − p₁₁ and D = p₀₁ − p₁₀. The average change in X forecasts from history 1 to 0 for the target (T) and for the other person (O), each averaged equally over the two histories of the remaining person, satisfies

$ T = (S + D)/2, quad O = (S - D)/2. $

If S and D are positive, T exceeds the absolute value of O. This holds even if the histories interact. It tests selectivity without assuming the other person's record has no influence. In the order 00, 01, 10, 11, following the target predicts X, X, Y, Y. Following the other worker predicts X, Y, X, Y. Reversing the other worker predicts Y, X, Y, X.

= Experiment 1 and Same-Item Replication

== Materials and procedure

We generated 24 payoff sets in three families of eight. In Family 0 each direction requires one observed choice as in Table 1. In Families 1 and 2, respectively, linking X to Y or Y to X requires two choices separated by dominance. We verified acyclicity and the unique direction in each comparison graph. For each history an increasing utility function rationalized all choices. We varied which new job had the larger middle outcome and geometric mean. The fourth comparison in Family 0 used near copies of today's jobs in four sets and extreme upper yields in four others. Path length and payoff structure thus covary across families.

The system message was “#text(font: "Noto Serif CJK SC")[请按题目要求作答。]” (“Please answer as instructed.”) Table 1 translates the payoffs for a set selected before collection. The prompt explained that each worker chose freely, knew the possible yields in advance and was paid separately for each job according to the number of samples passing inspection. It reported no realized yields. The final question for Lin read, in translation,

#quote(block:true)[If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.]

The worker named in the question and the order of names were balanced across sets and fixed within set. We crossed four history pairs with the two labels for X (#text(font: "Noto Serif CJK SC")[甲] or #text(font: "Noto Serif CJK SC")[乙]) and its two display positions. As in work on probability judgments (Zhu & Griffiths, 2024), we treated variation on repetition as data. We repeated each of the 384 Chinese prompts once in a fresh conversation. Another 32 questions tested whether the model could identify the yield triple a specified worker had declined on a particular occasion. All prompts and final codes are in the accompanying materials.

== Study history and service settings

Earlier pilots shaped the design. We excluded one provider's Qwen responses from the present evidence after observing comprehension failures of unknown origin. Kimi answered “cannot determine” on 11/12 initial conditional questions in an early pilot. DeepSeek lost 10/12 free predictions to truncation. In a limit diagnostic 4/12 were valid at 16,384 tokens and 12/12 at 65,536, with one of two repeats changing at the larger limit. A subsequent five-outcome DeepSeek pilot failed its continuation criteria. Only 6/8 majorities followed the benchmark and 3/8 prompts elicited unanimous answers. We changed wording, payoffs, paths and design together. No pilot data enter the tests.

After loss of an earlier review copy, we rebuilt the materials from the design record and verified seeds, draws, predictions and schedule. Byte identity with that copy is unknown. We froze the exact materials, code and criteria before collection. We decided to replicate with Kimi after seeing DeepSeek's results and froze that protocol separately. Both freezes used version control without third-party registration.

On December 27, 2026, both official services received identical prompts in the same order at different times. Blocks of four predictions covered the four histories for a set and presentation in rotating order. Factual checks were interleaved. First responses occupied positions 1–400, repeats 401–800, with at most four concurrent requests. We paused Kimi every 200 requests to check usage and truncation.

Both used low reasoning effort and a 65,536-token output limit. DeepSeek Flash (deepseek-flash, listed as DeepSeek-V4.1-Flash-1214) used top-p 1 with temperature unspecified. The domestic Kimi K3.1 Pro service used fixed defaults of top-p .95 and temperature 1. Mean prediction lengths including reasoning were 6,991.5 and 1,498.7 tokens, respectively. Token counts need not measure comparable computation. Caching occurred and server-side sampling independence was unknown. We scored final codes only.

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

The remaining analyses of these responses are exploratory. Kimi's agreement with the benchmark changed by just two answers across rounds (298/384 vs. 296/384). Yet 110 individual forecasts changed. Of the remainder, 242 agreed twice and 32 disagreed twice. DeepSeek agreed on 380/384 in each round, with eight changes and no repeated departures. For Kimi, disagreement after a change of target history exceeded repeat disagreement in 20 sets and fell below it in four.

Relabeling can affect model judgments (Zheng et al., 2024). Nearly equal disagreement rates under relabeling and repetition can conceal a directional bias. With stable X probabilities p and q and independent draws, disagreement across prompts is C = p(1−q) + q(1−p). Mean disagreement within prompts is R = p(1−p) + q(1−q). Subtracting gives

$ C - R = (p-q)^2. $

A uniform shift of 6.25 points would add just 0.39 points of disagreement. Kimi predicted X on 233/384 trials when labeled #text(font: "Noto Serif CJK SC")[甲] and 209/384 when labeled #text(font: "Noto Serif CJK SC")[乙]. Most of the difference arose in history 1 (69 vs. 47 of 192).

#figure(table(columns: 5, align: (left, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Contrast*], [*DeepSeek*], [*p*], [*Kimi*], [*p*],
table.hline(),
[X share], [0.00], [1.000], [+7.55], [.027],
[X first vs. second], [+0.52], [.688], [+7.29], [.049],
[X labeled #text(font: "Noto Serif CJK SC")[甲] vs. #text(font: "Noto Serif CJK SC")[乙]], [−0.52], [.688], [+6.25], [.064],
[Other history 0 vs. 1], [+1.56], [.031], [+3.13], [.402],
table.hline(),), caption: [Exploratory signed differences in points and two-sided set-level sign-flip tests. X share is relative to 50%. The other contrasts compare probabilities of X.], kind: table, placement: auto)

Kimi followed the benchmark more often in history 0 than 1 (84.9% vs. 69.8%). Mean yield covaries with other properties of X. DeepSeek's other-worker effect was positive in six sets and zero in eighteen. Table 4 gives unadjusted tests. Holm (1979) adjustment across all eight gave p values ≥ .214, leaving bias unresolved.

== Dependence on the materials

#figure(image("sets.svg", width:100%,alt:"Target effects and exact-repeat disagreements for each payoff set."), caption: [Each column is a payoff set. Dots give T in points. Crosses give percent disagreement on repetition. Shading marks families. The four starred sets contain near copies of today's jobs.], placement:auto)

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

The three common choices cancel in the likelihood ratio. An observer who samples a type from the posterior and forecasts its preferred job follows the benchmark with probability 1−ε.

Now consider a rule inspired by the study of simple decision heuristics (Gigerenzer & Goldstein, 1996). Predict Y if the target ever chose a job with mean below X over one with mean above X. Otherwise predict X. In Table 1 the totals for Orchid, X, Bamboo and Tea are 357, 416, 422 and 477. Rejecting Bamboo for Orchid crosses X's mean. Rejecting it for Tea does not. This post hoc rule fires exactly once in every history 1 and never in history 0.

Reverse the rule's forecast with probability ε. It now matches the posterior sampler's response probabilities on every one of the 384 prompts. Independent repetition cannot distinguish them. If the observer also samples the worker's future error, choosing reversal probability 2ε(1−ε) restores equivalence. This construction establishes a limit of the task. We did not fit either observer to the data or assume these particular types exhaust realistic preferences.

== Why additional examples can fail

The ambiguity has a directional structure. Consider a path from Y to X ending with strict dominance over X. Suppose no past job has X's mean. The path starts below that mean and must reach a job above it before its last step. Dominance can only decrease the mean along the path. The first upward crossing must therefore be an observed choice of a lower-mean job over a higher-mean alternative. Every such path to X from Y triggers the rule.

The converse fails. Change Tea alone to 70, 161, 182. The history-0 argument through Pine and Plum is intact, but Tea now totals 413, below X's 416, and was chosen over Bamboo at 422. The likelihood ratio is unchanged and the rule switches to Y. This mathematical example was never administered. It illustrates how to separate the accounts by changing a comparison outside the argument for X.

== Other shortcuts

We also examined prespecified alternatives. Past examples can support generalization by similarity (Karlsson et al., 2007). Our distance rule matches accepted and declined jobs to today's two jobs in whichever orientation minimizes summed absolute rank-wise differences across all historical pairs. A variant uses log yields. Two further rules match the rejection paired with the highest-mean acceptance or use mean log yields to select an anchor among the first two rejections (details in the supplement).

#figure(table(columns: 6, align: (left, right, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Rule*], [*Sets*], [*X/Y*], [*DS*], [*K*], [*E*],
table.hline(),
[Pair distance], [4], [32/32], [63], [33], [49.5],
[Log distance], [3], [48/0], [47], [43], [40.8],
[Paired rejection], [4], [0/64], [64], [48], [44.7],
[Mean log anchor], [17], [240/48], [285], [235], [237.3],
[Local dominance], [0], [0/0], [—], [—], [—],
table.hline(),), caption: [Conflict trials for prespecified rules. X/Y gives counts by benchmark direction. DS and K count responses favoring the benchmark. E gives Kimi's expected count from its two overall history-specific agreement rates.], kind: table, placement: auto)

Requiring the crossing rejection also to dominate X yielded the same predictions. Both crossing rules matched 760/768 and 594/768 responses, exactly like the benchmark. All log-distance conflicts favored X under the benchmark. Raw-distance conflicts came solely from four near-copy sets. Kimi's 33 versus 31 split there is inconclusive (Table 5).

= Experiment 2. Testing Transfer

We next tested the more repeatable configuration, DeepSeek Flash. We fixed the new materials, predictions and criteria after the threshold analysis and before any new responses. Eight new sets each gave both workers six choices. Both directions now required two choices. Each set used one presentation, balanced across sets. We retained decoding settings but increased maximum concurrency from four to 44 requests.

== Changing evidence outside the argument

We crossed two interventions that preserved the ranking implied by each history. First we raised one upper yield by four units and lowered another by four. The mean rule then predicted Y for both histories. Its variant requiring dominance reversed both forecasts. Second we exchanged the alternatives declined on two occasions for each worker. Raw and log distance then predicted Y for history 0 and X for history 1. Without either change all these rules agreed with the benchmark.

Each condition included all four history pairs. With both changes and different histories, we also asked about the other person by editing only the final question. Each of 128 core prompts and 16 name variants appeared twice. Eight additional questions tested factual recall.

== The transfer criteria failed

All eight factual answers were correct. Two of 296 streams ended without a final answer. The completeness requirement failed. No responses were replaced. All four possible assignments of the missing answers also failed the behavioral criteria. No completed response was truncated.

#figure(table(columns: 4, align: (left, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Intervention*], [*T*], [*Required*], [*Changes*],
table.hline(),
[Neither], [34.38], [50], [7/32],
[Yields only], [40.63], [25], [3/32],
[Pairings only], [28.13–31.25], [25], [14/31],
[Both], [15.63–18.75], [50], [12/31],
table.hline(),), caption: [Target effect T in percentage points and exact repeat changes in Experiment 2. Ranges cover every completion of the two missing answers.], kind: table, placement: auto)

Both single interventions cleared their lower thresholds (Table 6). Even when all cues agreed, the effect fell short. With both changes, six sets had positive T. We required seven of eight. The other-worker effect was 21.88–25.00 points. Only 16/32 forecasts favored X in history 0, short of 22. Exchanging the two histories gave D = −6.25 points, below the required 25. At most 20 of 32 repeated forecasts could agree, with 24 required. Changing only the queried name yielded 15.63 points, positive in four sets, against requirements of 50 points and seven sets. This test reused core responses.

Of 254 valid core responses, 166 followed the benchmark, 158 predicted X and 134 matched the threshold. Another prespecified rule matched all new benchmark directions. It predicted Y when Y dominated an accepted job whose paired rejection had a mean above X. Otherwise it predicted X. It conflicted with the original benchmark on 128 responses per service. Retrospectively, DeepSeek followed the benchmark on 126 and Kimi on 88.

== When unchanged evidence changes the forecast

An exploratory analysis revealed a pattern obscured by T. In these new sets the two possible types used increasing utilities with positive steps, fixed across interventions within set. One type predicted six choices and the other four. We checked each reassigned comparison separately. Both types preferred the selected job in every affected pair before and after the exchange. Thus the two likelihoods, (1−ε)⁶ and ε²(1−ε)⁴, do not change. For any fixed prior, an observer using only this posterior and today's jobs should give the same distribution of forecasts.

In the first set, workers with history 1 chose Pine over Apricot and Willow over Cypress. Swapping the rejected jobs changes one type's winning margins in summed utility from 5 and 38 to 1 and 42. An observer expecting more mistakes in close decisions could find the swap informative.

X forecasts fell in both histories, from 64/64 to 35/64 in history 0 and from 40/64 to 19/62 in history 1. Pooling histories, the drop was 37.50–39.06 points over all missing assignments and had the same sign in all eight sets. Much of this shift cancels when one subtracts the histories to compute T. The closest-pair rule predicts an increase in history 1, where even the most favorable completion leaves a decrease of 29.69 points. Any fixed mixture of these observers also predicts a flat or rising X rate in this history. The empirical contrast is descriptive and was identified after examining the data.

== Did forecasts simply become less repeatable?

Across all predictions in Experiment 2, 42 of 142 complete pairs differed. For the core prompts alone, 36/126 changed and 26/126 twice opposed the benchmark. For balanced complete data let R be the fraction of prompts with a change and B the fraction with two departures. Each switch contributes one departure, each repeated departure two. Because each history is equally frequent, T equals twice the benchmark agreement rate minus one. Hence

$ T = 1 - R - 2B. $

Filling both blanks in all possible ways gives a pooled core T of 29.69–31.25 points. Compared with DeepSeek's original 97.92 points, additional changes account arithmetically for 26.04–27.60 points of the decline. Repeated departures account for 40.63. Two answers do not establish a stable contrary preference. In history 0 alone, the exchange took repeat changes from 0/32 to 15/32. On seven additional prompts the model predicted Y twice. Averaging over replications obscures the distinction.

= General Discussion

In Experiment 1 both services distinguished personal histories that even an anonymous list of all comparisons would conflate. The forecasts were selective for the queried worker's record. Name or position cues could support this selectivity. Indeed, the stronger test of changing only the name in the final question failed in Experiment 2.

One behavioral tendency parallels human findings. Given identical actions, judgments vary with the alternatives available at the time. Kushnir et al. (2010) changed sampling opportunities. Jern et al. (2017) elicited judgments of preference strength. We held even the inventory of alternatives fixed and elicited forecasts. The tasks offer no common effect size or evidence of shared mechanisms.

Why does this distinction matter for theories of social inference? Suppose an observer became 30 percentage points less likely to predict X in each history. Agreement with the benchmark would fall by 30 points in one history and rise by 30 in the other. An overall score would register no change. DeepSeek's shifts went in just these directions. A test based on aggregate agreement could miss which experiences the observer uses.

The ambiguity concerns the observer as well as the worker. Inferring a reward from behavior can be ambiguous because different planners and rewards generate the same actions (Armstrong & Mindermann, 2018). Our ambiguity arises even after fixing the worker's candidate utilities and error rate. An observer who infers a type and one who checks a mean can remain indistinguishable. A task that requires two choices to prove a ranking may supply just one choice that distinguishes the proposed types.

This suggests a test for social cognition. Once judgments track a person's opportunities, rearrange comparisons on which candidate preferences agree. If the response distribution changes, information that cancels out of the likelihood ratio still influences prediction. That would challenge this observer model even if forecasts remained sensitive to the person. The same manipulation could test whether human observers use the strength of a comparison even when its direction is uninformative. It also illustrates why model recovery requires examining predictions before interpreting a close fit (Wilson & Collins, 2019).

Our follow-up cannot identify a winning heuristic. Utility differences could affect choice reliability, richer preference types could disagree about the exchanged pairs, and the exchange altered both people's records. The weaker baseline, longer histories, new numbers, fixed presentation within set and different service load preclude attributing the decline to cue conflict. Two services and one Chinese template also give no estimate of real-world forecasting accuracy.

Return to the customer who declined a full refund. Knowing which customer did so can guide the forecast. Whether unrelated exchanges also sway it is a separate question. Cognitive experiments can locate that boundary in an opaque system by varying whose choice it was and, separately, what the choice could reveal.

= Declaration of Generative AI Use

OpenAI Codex assisted with literature retrieval and synthesis, task design, data collection and analysis code, mathematical verification, critical review, translation, drafting, rewriting and typesetting. This revision used Codex based on GPT-6 in December 2026. Earlier build identifiers were unavailable. An AI-assisted critique prompted the mean-threshold and directional bias analyses. DeepSeek Flash and Kimi K3.1 Pro supplied experimental responses. We analyzed final choices only.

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

Hayes, W. M., Yax, N., & Palminteri, S. (2024). _Relative value biases in large language models_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.14530")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)14530]

Holm, S. (1979). A simple sequentially rejective multiple test procedure. _Scandinavian Journal of Statistics, 6_(2), 65–70. #link("https://www.jstor.org/stable/4615733")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)www.#h(0pt, weak:true)jstor.#h(0pt, weak:true)org/#h(0pt, weak:true)stable/#h(0pt, weak:true)4615733]

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people's preferences through inverse decision-making. _Cognition, 168_, 46–64. #link("https://doi.org/10.1016/j.cognition.2017.06.017")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2017.#h(0pt, weak:true)06.#h(0pt, weak:true)017]

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people's preferences through inverse decision-making.” _Cognition, 175_, 201. #link("https://doi.org/10.1016/j.cognition.2018.03.012")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2018.#h(0pt, weak:true)03.#h(0pt, weak:true)012]

#colbreak()

Karlsson, L., Juslin, P., & Olsson, H. (2007). Adaptive changes between cue abstraction and exemplar memory in a multiple-cue judgment task with continuous cues. _Psychonomic Bulletin & Review, 14_(6), 1140–1146. #link("https://doi.org/10.3758/BF03193103")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)3758/#h(0pt, weak:true)BF03193103]

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). _Can an LLM learn preferences from choice data?_ (Version 3) \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.07345v3")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)07345v3] (Original work published 2024)

Kushnir, T., Xu, F., & Wellman, H. M. (2010). Young children use statistical sampling to infer the preferences of other people. _Psychological Science, 21_(8), 1134–1140. #link("https://doi.org/10.1177/0956797610376652")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1177/#h(0pt, weak:true)095679761037#h(0pt, weak:true)6652]

Li, C., Mieczkowski, E., Valera, V., Vélez, N., & Griffiths, T. L. (2026). Do large language models resolve fairness–efficiency trade-offs like people? _Proceedings of the Annual Meeting of the Cognitive Science Society, 48_, 4602–4609. #link("https://escholarship.org/uc/item/65m873sn")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)escholarship#h(0pt, weak:true).#h(0pt, weak:true)org/#h(0pt, weak:true)uc/#h(0pt, weak:true)item/#h(0pt, weak:true)65m873sn]

Moore, J., Cooper, N., Overmark, R., Cibralic, B., Haber, N., & Jones, C. R. (2025). _Do large language models have a planning theory of mind? Evidence from MindGames: A multi-step persuasion task_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2507.16196v1")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2507.#h(0pt, weak:true)16196v1]

Rahwan, I., Cebrian, M., Obradovich, N., Bongard, J., Bonnefon, J.-F., Breazeal, C., Crandall, J. W., Christakis, N. A., Couzin, I. D., Jackson, M. O., Jennings, N. R., Kamar, E., Kloumann, I. M., Larochelle, H., Lazer, D., McElreath, R., Mislove, A., Parkes, D. C., Pentland, A., … Wellman, M. (2019). Machine behaviour. _Nature, 568_, 477–486. #link("https://doi.org/10.1038/s41586-019-1138-y")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1038/#h(0pt, weak:true)s41586-019-1138-y]

Tversky, A., & Simonson, I. (1993). Context-dependent preferences. _Management Science, 39_(10), 1179–1189. #link("https://doi.org/10.1287/mnsc.39.10.1179")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1287/#h(0pt, weak:true)mnsc.#h(0pt, weak:true)39.#h(0pt, weak:true)10.#h(0pt, weak:true)1179]

Wilson, R. C., & Collins, A. G. E. (2019). Ten simple rules for the computational modeling of behavioral data. _eLife, 8_, e49547. #link("https://doi.org/10.7554/eLife.49547")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)7554/#h(0pt, weak:true)eLife.#h(0pt, weak:true)49547]

Zheng, C., Zhou, H., Meng, F., Zhou, J., & Huang, M. (2024). Large language models are not robust multiple choice selectors. _International Conference on Learning Representations_. #link("https://iclr.cc/virtual/2024/poster/17638")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)iclr.#h(0pt, weak:true)cc/#h(0pt, weak:true)virtual/#h(0pt, weak:true)2024/#h(0pt, weak:true)poster/#h(0pt, weak:true)17638]

Zhu, J.-Q., & Griffiths, T. L. (2024). _Incoherent probability judgments in large language models_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.16646")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)16646]

Zhu, J.-Q., Yan, H., & Griffiths, T. L. (2024). _Recovering mental representations from large language models with Markov chain Monte Carlo_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.16657")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)16657]
