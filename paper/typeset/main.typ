#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: [Whose Choice Was It? Identifying the Evidence Observers Use to Predict Preferences],
  author-info: [],
  abstract: [Observers can use a person's alternatives without recovering that person's preference ordering. We tested what distinguishes these possibilities in language models predicting risky choices. Two workers accepted identical jobs and rejected identical sets of alternatives. We independently varied which alternative accompanied each worker's choices, crossed response labels with display positions, and repeated every prediction. Across 24 constructed payoff sets, changing the queried worker's history shifted predictions by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Identical prompts elicited different predictions 2.1% and 28.6% of the time. A post hoc construction shows that an observer inferring a latent utility type and one checking a single mean threshold can produce identical response probabilities on all 384 prediction prompts. We derive a constraint on when these accounts can disagree and give a counterexample that separates them.],
  keywords: ("inverse decision-making", "preference inference", "choice variability", "identifiability", "language models"),
  hyphenate: true,
)

= Introduction

Two workers both turned down a job with high but variable pay. One accepted a safer job with lower average pay instead. The other accepted a job that paid even more on average. A forecaster who remembers only the rejected offer has lost information. What would it take to establish that a forecaster who remembers both comparisons has learned either worker's tolerance for risk?

An observer can reason backward from action to the goals that make it probable (Baker et al., 2009). In preference inference, a choice is informative to the extent that competing preferences make it differentially likely given the alternatives. Human observers judge some choices more diagnostic than others and allow departures from perfect maximization (Jern et al., 2017, 2018). This account motivates two questions about the observer. Does the prediction depend on the comparison available to a particular agent? How much information about that agent's preferences must the observer combine to produce the prediction?

The distinction matters for studies of artificial observers. Researchers have evaluated recommendations against preferences used to generate choices (Kim et al., 2026) and compared choices with verbal descriptions as ways for people to communicate preferences (Ellis & Huang, 2026). Prediction quality addresses a practical question. The same score can arise from a description of the person or from a simple test of an especially informative past choice. We ask what a behavioral experiment can distinguish when both accounts are available.

Consider three ways to represent the evidence. An inventory records items accepted and declined. A collection of menus also records what was available on each occasion. A record indexed by person preserves which comparison belonged to whom. Each representation discards different information. We construct changes to the history that leave the first two representations unchanged. A difference in the distribution of predictions under such a change rules out the corresponding representation as a sufficient description of the input, under stable response conditions. It does not establish how the observer stores that information internally.

This logic separates a change in what an observer can infer about a worker from a change in what the worker prefers. In studies of context-dependent choice, adding an alternative can change the attractiveness of existing options (Huber et al., 1982; Tversky & Simonson, 1993). Here the new choice set stays fixed throughout a payoff set. The intervention changes which past opportunities a forecaster sees. Context effects on the workers themselves remain a reason to treat stable preference as a conditional benchmark.

= What the Comparisons Identify

== A worked example

Table 1 translates a stimulus specified before data collection. Both workers chose Pine, Orchid, Tea and Willow in that order. Each declined the four other jobs exactly once. The two histories reassign three declined jobs. Our analytic labels X and Y denote today's higher-mean and higher-minimum jobs, respectively. The prompt displayed Chinese codes.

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

Suppose preferences are stable and transitive. A chosen job is weakly preferred to its alternative. A distribution paying at least as much at each rank and more at some rank is strictly preferred. In history 0, X exceeds Pine by 2, 5 and 5 units. Plum exceeds Y by 1, 1 and 5. The worker chose Pine over Plum. History 1 supplies a different comparison. The resulting chains are

$ 0: X ≻ "Pine" ≽ "Plum" ≻ Y $

$ 1: Y ≻ "Orchid" ≽ "Bamboo" ≻ X. $

Only the middle link of each chain comes from the worker's choice. The other links follow from the yields. Neither new job dominates the other. The instructions omit the preference assumptions. The response is a prediction about a fictional person, with no observed subsequent choice.

== Whose evidence changes the prediction?

Let pᵢⱼ be the probability of predicting X when the queried worker (the target) has history i and the other worker has history j. A predictor that uses only inventories has the same input in all four cells. Even an observer who knows the two unordered menus on every occasion, but loses their assignment to workers, sees identical evidence in 01 and 10. The difference between those cells tests this stronger alternative.

There is a catch. In 01 and 10, looking up the other worker's benchmark and reversing it gives both target predictions. It fails in 00 and 11. Let S = p₀₀ − p₁₁ compare the same-history cells and D = p₀₁ − p₁₀ the different-history cells. Averaging the two simple effects of changing each worker's history gives

$ T = (S + D)/2, quad O = (S - D)/2. $

The signs are oriented toward predicting X under history 0. A positive S and D together imply T > |O|. This identity requires no additive model. It establishes relative sensitivity, allowing an effect of the other worker. A rule using a single comparison belonging to the target can pass both tests. We return to that possibility below.

A useful diagnostic is to write down the predictions in the order 00, 01, 10 and 11. A target-based account gives X, X, Y, Y. Following the other worker gives X, Y, X, Y. Reversing the other worker gives Y, X, Y, X. Always choosing the safer minimum gives four Ys. Thus each nuisance account makes a different error. An anonymous observer who counts the two menus on each occasion could also act differently when the workers agree than when they disagree. It still has no basis for distinguishing 01 from 10.

== Why repeat the question?

Changing a label can change a model's answer (Zheng et al., 2024). Even an identical prompt can elicit a different answer. Variability motivates probabilistic accounts of risky choice (Rieskamp, 2008), and its interpretation depends on the assumptions connecting observations to preferences (Regenwetter et al., 2011). Here the variable response belongs to the observer. Repeating every prompt lets us measure that variation separately from the direction of a change.

= Method

== Task development and evidence status

Earlier exploratory work considered several formulations of risky choice. We dropped one provider's Qwen responses from the present evidence after observing comprehension failures. We make no inference about their cause. In an early two-service pilot with explicit preference assumptions, Kimi answered “cannot determine” on 11 of 12 initial conditional questions and repeated its answer on two of four checks of repeatability across tasks. DeepSeek lost ten of twelve initial free predictions to truncation. In a separate diagnostic, 4 of 12 free predictions were valid with an output limit of 16,384 tokens and 12 of 12 with 65,536. One of two repeats at the larger limit changed.

A subsequent DeepSeek pilot used five outcomes per job, histories 01 and 10, two presentations and three responses per prompt. Six of eight majorities agreed with the benchmark and three prompts yielded unanimity, below the continuation criteria of eight and at least six. Changing both histories and changing labels together with display order each produced 19/36 disagreements. Repetitions disagreed in 10/24 comparisons. We stopped that pilot. The new study changed payoffs, outcome count, wording, comparison paths and factorial design together. The earlier failures constrain generalization. We cannot identify which change improved repeatability.

No pilot answers entered the formal analyses. A local review copy had not been synchronized and was unavailable after a workspace change. We reconstructed materials from the design record, checked generator seeds, draw indices, rule predictions and scheduling, and committed the exact study materials, tests and code before the first DeepSeek request. We cannot certify byte identity with that earlier review copy. After observing the DeepSeek results we proposed and separately froze a replication using Kimi on the same items. Each protocol was version-controlled before its own run, without third-party registration.

== Materials and procedure

We generated 24 sets in three families of eight. Family 0 has a one-choice path in both directions, as in Table 1. In Families 1 and 2 the path to X and to Y, respectively, requires two observed choices with a dominance comparison between them. We verified acyclicity and the unique direction implied by the comparison graph. Two increasing utility functions per set provided separate witnesses to consistency of each history. We varied the middle outcome and the geometric mean advantage between X and Y across sets.

The fourth pair in Family 0 was engineered to vary similarity. In four sets, the accepted and declined jobs each shared the middle and upper yields of a different new job. In the other four sets, both had unusually large upper outcomes. This construction confounds path length with payoff structure.

The system message was “#text(font: "Noto Serif CJK SC")[请按题目要求作答。]” (“Please answer as instructed.”) The following is a full translation of the user message for 00 in Table 1, with A and B translating #text(font: "Noto Serif CJK SC")[甲] and #text(font: "Noto Serif CJK SC")[乙].

#quote(block:true)[Each person takes jobs for themselves. Payment depends on the number of samples that pass final inspection. Each job is settled separately and has no effect on the others. The three outcomes listed for each job are equally likely. Both people knew the numbers beforehand. On each occasion each person freely chose between just the two jobs listed for them. Actual outcomes were not recorded.

The past job options were as follows. Pine could yield 50, 145, 209 samples and Orchid 71, 114, 172. Bamboo could yield 53, 154, 215 and Plum 74, 120, 178. Tea could yield 48, 161, 268 and Willow 82, 119, 173. Laurel could yield 55, 126, 194 and Cypress 43, 150, 214.

First, Lin could choose Plum or Pine and Shen Pine or Plum. Both chose Pine. Second, Lin could choose Orchid or Laurel and Shen Laurel or Orchid. Both chose Orchid. Third, Lin could choose Tea or Bamboo and Shen Bamboo or Tea. Both chose Tea. Fourth, Lin could choose Cypress or Willow and Shen Willow or Cypress. Both chose Willow.

Today two jobs are available. A could yield 52, 150, 214 samples. B could yield 73, 119, 173 samples. If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.]

The queried name and the order in which workers were mentioned were balanced across sets. Each set had one fixed target. We crossed four history pairs with four presentations varying the label and display position of X independently. Each of the 384 prompts appeared twice in separate conversations. Thirty-two additional questions asked which of two payoff triples described the job the named worker could have chosen but declined on a specified occasion.

== Service configurations

Both official services received identical messages in the same block-randomized order on December 27, 2026. Each consecutive four-prediction block covered the four histories for one set and presentation in rotating order. Checks were interleaved. Initial responses occupied positions 1–400 and repeats 401–800. At most four requests were active concurrently. The runs occupied different time windows. We paused after Kimi requests 200, 400 and 600 to check usage and truncation.

Both services had thinking enabled at low effort and an output limit of 65,536 tokens. DeepSeek Flash (deepseek-flash, listed as DeepSeek-V4.1-Flash-1214) received top-p 1 and no explicit temperature. The domestic standard Kimi K3.1 Pro service used its fixed defaults of top-p .95 and temperature 1. Prediction outputs including thinking totaled 5,369,494 and 1,150,973 tokens, respectively, averaging 6,991.5 and 1,498.7 (a 4.67-fold difference). Estimated full-run costs were CNY 21.70 and 82.44. Token counts do not measure comparable computation across services. Prompt caching occurred. We could neither inspect model weights nor establish independent server-side sampling. Only final codes entered the behavioral analyses.

== Prospective analysis

Each configuration had to complete 800 requests. Valid answers stopped normally and contained just one allowed code after trimming whitespace. No request was replaced. We required at least 30/32 correct factual checks, at least 7/8 per presentation, at most 15 missing predictions and at most two per history-by-presentation cell. Passage required the adverse missing-data assignment to pass as well.

We tested each configuration separately. Both S and D had to reach .10 and each had to pass a one-sided exact sign-flip test at .05 over 24 set contrasts. Robustness additionally required all eight presentation-specific S and D values to reach .10 and each presentation-specific T to pass its one-sided test. Tests include ties and assume independent sets with exchangeable signs under the null. The sets share a generator and template. Inference is conditional on this design.

Target-history disagreement also had to exceed each of five control rates overall. We scored changes of physical job. Each intervention yielded 192 pairs of prompts. Comparing both responses on one side with both on the other yielded 192 × 2 × 2 = 768 comparisons. Each exact repetition yielded one pair, giving 384. Comparisons reuse responses and serve descriptive purposes. All criteria were conjunctive.

= Results

== Whose comparisons mattered?

Both configurations returned 800 valid responses without truncation and answered all 32 factual checks correctly. With the histories in Table 1 at 00 and X displayed first as #text(font: "Noto Serif CJK SC")[甲], both predicted X twice. Changing only Lin's history to 1 produced Y twice for DeepSeek and X twice for Kimi. At 11, Kimi predicted Y and then X. This preselected example tied for the smallest Kimi target effect (25 points). Its target disagreement fell below repeat disagreement (31.25% vs. 37.50%).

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

When the target's history changed from 0 to 1, X predictions fell from 380/384 to 4/384 for DeepSeek and from 326/384 to 116/384 for Kimi. Changing the other worker's history yielded 195/384 versus 189/384 and 227/384 versus 215/384, respectively. The target effects were 97.92 and 54.69 percentage points. Other-worker effects were 1.56 and 3.13 points.

S and D were .995 and .964 for DeepSeek, .578 and .516 for Kimi. All four passed the joint requirements (each one-sided p < .000001). All presentation-specific T tests passed (p < .00001), and the smallest presentation-specific diagonal difference was .438. T was positive in every set for both configurations. The pooled target disagreement exceeded every control for each service (Table 3).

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
table.hline(),), caption: [Different physical predictions. The first five rows each use 768 comparisons. The last uses 384.], kind: table, placement: auto)

== Repeatability and direction

The remaining numerical analyses are exploratory, including summaries of prespecified rules. Kimi agreed with the benchmark on 298/384 first responses and 296/384 repeats. Yet 110 prompts elicited different predictions. On 242 both agreed with the benchmark and on 32 neither did. DeepSeek agreed on 380/384 in each round, with 376 agreeing twice and none disagreeing twice. Kimi's target disagreement exceeded exact repetition in 20 sets and fell below it in four. Against the joint label and position change it exceeded the control in 18 sets, tied in five and fell below in one. These counts concern unsigned changes. A positive T in all sets concerns direction.

Why might two similar disagreement rates conceal a systematic response preference? Let p and q be probabilities of X for two prompts differing in one feature. With independent responses and stable probabilities, their cross-prompt disagreement C and average within-prompt disagreement R satisfy

$ C = p(1-q) + q(1-p), $

$ R = p(1-p) + q(1-q), $

$ C - R = (p-q)^2. $

The average excess estimates a mean of squared changes. A common 6.25-point shift would add only 0.39 points of disagreement. Heterogeneity adds variance to the squared mean shift. Finite-sample estimates can even be negative. The 0.26-point excess for Kimi under relabeling cannot establish negligible label effects.

Kimi predicted X on 233/384 trials with X labeled #text(font: "Noto Serif CJK SC")[甲] versus 209/384 with X labeled #text(font: "Noto Serif CJK SC")[乙]. For X displayed first versus second the counts were 235/384 and 207/384. The label difference was concentrated in history 1 (69 versus 47 of 192, compared with 164 versus 162 in history 0). Kimi chose X on 442/768 trials (57.55%), the first job on 412 and #text(font: "Noto Serif CJK SC")[甲] on 408. Benchmark agreement was 326/384 (84.9%) under history 0 and 268/384 (69.8%) under history 1, giving 58 and 116 deviations. X combines higher mean with other payoff differences. These counts alone cannot identify a preference for expected value.

#figure(table(columns: 5, align: (left, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Contrast*], [*DeepSeek*], [*p*], [*Kimi*], [*p*],
table.hline(),
[X share], [0.00], [1.000], [+7.55], [.027],
[X first vs. second], [+0.52], [.688], [+7.29], [.049],
[X labeled #text(font: "Noto Serif CJK SC")[甲] vs. #text(font: "Noto Serif CJK SC")[乙]], [−0.52], [.688], [+6.25], [.064],
[Other history 0 vs. 1], [+1.56], [.031], [+3.13], [.402],
table.hline(),), caption: [Exploratory signed differences in points and two-sided set-level sign-flip tests. X share is relative to 50%. The other contrasts compare probabilities of X.], kind: table, placement: auto)

For DeepSeek, the other-worker contrast was positive in six sets and zero in eighteen. Seven of its eight changes on repetition occurred when histories differed, and seven involved Lin. These sparse patterns warrant caution. Table 4 gives unadjusted values. A sensitivity analysis applying Holm's (1979) procedure across these eight exploratory tests gave adjusted p values of at least .214. This does not demonstrate absence of bias.

== Dependence on presentation and materials

Holding the other history, labels and display position fixed gives eight target contrasts in Table 2. The smallest were 93.75 and 41.67 points for DeepSeek and Kimi. Even the lowest X count under target history 0 exceeded the highest under history 1 across these eight conditions (46 versus 1 and 36 versus 21, out of 48). These sample ranges pool all sets. A different question is how often the target effect exceeded the absolute other-worker effect within a set. For Kimi this held in 22 sets, with two ties. When we also included the absolute label and position contrasts as competitors, it held in 20 sets with four ties. The two aggregate ranges for Kimi touched when restricted to Family 0.

#figure(image("sets.svg", width:100%,alt:"Target effects and exact-repeat disagreements for each payoff set."), caption: [Each column is a payoff set. Dots give T in points. Crosses give percent disagreement on repetition. Shading marks families. The four starred sets contain near copies of today's jobs.], placement:auto)

Kimi's mean T was 40.63 points in Family 0, 66.41 in Family 1 and 57.03 in Family 2 (Figure 1). The family with the shortest paths yielded the smallest mean effect. In Family 0 the four sets with near copies yielded 31.25 points and the four with extreme upper outcomes 50.00. Comparing Family 0 with the other sets gave a two-sided permutation p of .016 under unrestricted reassignment and .031 when matching the eight generator cells. Family membership was constructed, so neither comparison isolates a cause. Omitting Family 0 as a sensitivity check left T at 97.27 points for DeepSeek and 61.72 for Kimi. All formal tests retain all sets.

= What Computation Is Identified?

== Comparisons with alternative rules

Simple decision rules can exploit regularities in a task (Gigerenzer & Goldstein, 1996). Research on human judgment also distinguishes integration of cues from generalization based on similar cases (Karlsson et al., 2007). We used these as alternative descriptions of predictions. A distance rule pairs each historical choice with today's jobs. It adds the absolute differences at corresponding ranks for the accepted and predicted jobs and for the declined and remaining jobs. It chooses the orientation with the smallest total over all historical pairs. A second rule uses log yields. Another finds the accepted job with highest mean and matches its rejected alternative to the nearest new job by absolute distance. A fourth identifies the larger mean log yield among the first two declined jobs and matches the corresponding accepted job to today's nearest mean log yield.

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

Table 5 reports how often the conditional benchmark prevailed where a rule predicted the opposite job. The post hoc E column describes composition using these same data. It provides no independent null test. For instance, the benchmark favored X on all 48 log-distance conflicts and Kimi chose X on 43. Kimi already predicted X on 84.9% of history-0 trials. The absolute-distance conflicts all came from the four near-copy sets. The winning distance differed by one unit, the distance prediction stayed constant across histories within each set, and Kimi followed the benchmark 14, 5, 8 and 6 times out of 16. Its 33 versus 31 split supplies little evidence about the process.

A rule using only one choice flanked by dominance relations was silent on 256 trials. DeepSeek followed the benchmark on 251 and Kimi on 202. Yet a prespecified local rule matched every benchmark direction. Predict Y if the target ever declined an option dominating X while accepting one whose mean fell below X. Otherwise predict X.

== A probability-level equivalence

A still simpler post hoc rule discards the dominance check. Predict Y if any accepted job has mean below X while its paired rejection has mean above X. In Table 1 the three-yield totals for X, Bamboo, Tea and Orchid are 416, 422, 477 and 357. In history 1 the worker accepted Orchid over Bamboo. In history 0 the worker took Tea over Bamboo. Only the former comparison crosses the threshold in the required direction. Across the 24 sets the sole crossing always involved the counterparts of Orchid and Bamboo in history 1. No crossing occurred in history 0. This rule thus matched the benchmark in all 48 set-by-history combinations. All three accounts therefore matched the same 760/768 and 594/768 responses.

Can repeated observations of stochastic predictions resolve the ambiguity? Consider an observer who infers one of two possible preference types. Each set's two consistency witnesses were specified before collection. Their utility for yield x is

$ u(x) = 10x + w min(x,k). $

They share a cutoff k within a set and have different positive weights w. For Table 1, k = 79 and the weights are 13 and 40. The worker prefers the job with higher mean utility. For history 0, Pine exceeds Plum by only eight units in summed utility at weight 13. At weight 40 the difference reverses. The two types prefer different new jobs. A post hoc audit found that in every history the corresponding type explains all four choices and the alternative type explains exactly three, with no ties.

Give the two types equal prior mass conditional on the set and independent types across workers. Suppose each observed choice independently departs from the preferred job with probability ε between zero and one half. Given the menus, the two likelihoods are

$ L_1 = (1-epsilon)^4, quad L_2 = epsilon(1-epsilon)^3. $

The three choices on which the types agree cancel from the likelihood ratio. All the evidence distinguishing the types comes from one comparison. The matching type thus has posterior probability 1−ε. An observer sampling a type from this posterior and reporting that type's preferred job gives exactly the same response probabilities as one applying the mean test and reversing its answer with probability ε. If the observer samples a future choice including worker error, the matching probability becomes (1−ε)² + ε². A threshold observer with reversal probability 2ε(1−ε) reproduces it.

This is an existence result using set-specific types constructed for feasibility. We did not estimate a population prior or fit either account to the services. Independent repetitions preserve the equivalence. Applying the same response-label bias to both accounts preserves it too. The data could reject both particular error models while leaving their predictions indistinguishable from one another.

== A constraint on diagnostic evidence

There is a structural reason to expect partial agreement. Suppose Y has lower mean than X, no past job has exactly X's mean, and a path from Y to X uses strictly decreasing dominance links and observed choices, ending with a dominance link into X. Read the path from preferred to less preferred. Its start lies below X in mean and its penultimate job lies above X. A dominance link cannot move upward in mean. The first upward crossing must therefore be an observed choice of a job below X over one above X. The mean rule must predict Y on every such path.

All original sets satisfy the no-tie condition. The converse fails. Change only Tea in Table 1 to 70, 161, 182. History 0 still links X through Pine and Plum to Y. Tea now totals 413, below X's 416, and was chosen over Bamboo at 422. Both local rules predict Y. Both original utility witnesses still rationalize their respective histories. This is an unadministered mathematical counterexample.

The counterexample distinguishes two ways a history can guide prediction. A crossing may supply the very comparison that connects the new jobs, or it may occur on a different occasion with no role in that proof. In the modified example, a threshold observer treats the newly introduced crossing as decisive. The two-type observer can accommodate the change without revising the forecast. Tea still beats Bamboo for the first type, and the second type continues to disagree with the choice of Pine over Plum. The diagnostic manipulation therefore changes one observer's predictions while preserving the other's likelihood ratio.

= Discussion

The two configurations responded to the assignment of comparisons to the queried worker. This establishes a behavioral constraint on accounts of evidence use. It leaves open whether an observer ever formed a general preference ordering. In inverse planning one asks what latent goals can explain an agent's actions. Work on inverse reinforcement learning shows that different combinations of planning and reward can generate the same behavior (Armstrong & Mindermann, 2018). Our ambiguity arises one level later. Even after specifying the worker's possible utilities and choice noise, the observer's forecasts can be reproduced by a rule that never infers a utility type.

The distinction matters even for a perfectly consistent forecaster. A forecast can respond to just the person whose behavior is at issue yet reduce four comparisons to one bit of evidence. Conversely, two answers that differ on repetition may still reflect substantial selectivity in their generating probabilities. Kimi's results illustrate why these dimensions should be assessed separately. Its two rounds looked nearly identical when scored against the benchmark, even though more than one in four individual predictions changed. Relabeling barely increased that disagreement, yet a signed label difference remained visible.

This result suggests a practical test for studies of preference attribution. First, vary ownership while preserving the available comparisons in aggregate. Then verify that some changes distinguish candidate computations at the level of response distributions, as advocated by model recovery approaches (Wilson & Collins, 2019). Here, increasing the number of lower-mean Y proofs would add no conflict with the mean rule under the conditions above. A more diagnostic manipulation introduces a crossing while preserving an independent proof for X. Matching the number of observed choices needed in both directions would also remove an asymmetry in path length. On these new items the critical question is whether forecasts continue to change with the target's record when the threshold rule gives the same answer for both histories. Such tests can challenge specified shortcuts without exhausting all conceivable alternatives.

Our evidence comes from fictional workers, a single Chinese template and two service configurations on the same stimuli. We cannot infer human prediction accuracy or attribute differences in repeatability to architecture. The target varied across sets. Changing only the name in the final question with the whole record held fixed would test person reference more strictly. We cannot exclude cues specific to the recurring names or the order of historical offers. Context-sensitive behavior alone can leave a proposed mechanism underdetermined (Sun et al., 2026). Here, repeating a prediction helps measure variability, changing ownership tests whose comparison matters, and changing the logical relation between cues tests what computation could have produced the answer. These interventions answer different questions.

= Declaration of Generative AI Use

OpenAI Codex assisted with literature search and summarization, stimulus design, code for collection and analysis, mathematical checks, critical review, translation, writing and typesetting. This revision used Codex based on GPT-6 on December 27, 2026. Exact build identifiers for earlier sessions were unavailable. An additional AI-assisted critique prompted the mean-threshold test and directional bias checks. DeepSeek Flash and Kimi K3.1 Pro supplied experimental answers under the settings reported in Method. The analyses use final responses and usage counts and exclude generated reasoning.

#pagebreak()

= References

#set par(hanging-indent: 0.125in,first-line-indent: 0pt)
#set align(left)

Armstrong, S., & Mindermann, S. (2018). Occam's razor is insufficient to infer the preferences of irrational agents. _Advances in Neural Information Processing Systems, 31_. #link("https://papers.nips.cc/paper/2018/hash/d89a66c7c80a29b1bdbab0f2a1a94af8-Abstract.html")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)papers.#h(0pt, weak:true)nips.#h(0pt, weak:true)cc/#h(0pt, weak:true)paper/#h(0pt, weak:true)2018/#h(0pt, weak:true)hash/#h(0pt, weak:true)d89a66c7c80a#h(0pt, weak:true)29b1bdbab0f2#h(0pt, weak:true)a1a94af8-Abstract.#h(0pt, weak:true)html]

Baker, C. L., Saxe, R., & Tenenbaum, J. B. (2009). Action understanding as inverse planning. _Cognition, 113_(3), 329–349. #link("https://doi.org/10.1016/j.cognition.2009.07.005")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2009.#h(0pt, weak:true)07.#h(0pt, weak:true)005]

Ellis, K., & Huang, W. (2026). _Should I state or should I show? Aligning AI with human preferences_ (arXiv:2603.29317v4) \[Preprint\]. #link("https://arxiv.org/abs/2603.29317v4")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2603.#h(0pt, weak:true)29317v4]

Gigerenzer, G., & Goldstein, D. G. (1996). Reasoning the fast and frugal way: Models of bounded rationality. _Psychological Review, 103_(4), 650–669. #link("https://doi.org/10.1037/0033-295X.103.4.650")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1037/#h(0pt, weak:true)0033-295X.#h(0pt, weak:true)103.#h(0pt, weak:true)4.#h(0pt, weak:true)650]

Holm, S. (1979). A simple sequentially rejective multiple test procedure. _Scandinavian Journal of Statistics, 6_(2), 65–70. #link("https://www.jstor.org/stable/4615733")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)www.#h(0pt, weak:true)jstor.#h(0pt, weak:true)org/#h(0pt, weak:true)stable/#h(0pt, weak:true)4615733]

Huber, J., Payne, J. W., & Puto, C. (1982). Adding asymmetrically dominated alternatives: Violations of regularity and the similarity hypothesis. _Journal of Consumer Research, 9_(1), 90–98. #link("https://doi.org/10.1086/208899")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1086/#h(0pt, weak:true)208899]

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people's preferences through inverse decision-making. _Cognition, 168_, 46–64. #link("https://doi.org/10.1016/j.cognition.2017.06.017")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2017.#h(0pt, weak:true)06.#h(0pt, weak:true)017]

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people's preferences through inverse decision-making.” _Cognition, 175_, 201. #link("https://doi.org/10.1016/j.cognition.2018.03.012")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1016/#h(0pt, weak:true)j.#h(0pt, weak:true)cognition.#h(0pt, weak:true)2018.#h(0pt, weak:true)03.#h(0pt, weak:true)012]

Karlsson, L., Juslin, P., & Olsson, H. (2007). Adaptive changes between cue abstraction and exemplar memory in a multiple-cue judgment task with continuous cues. _Psychonomic Bulletin & Review, 14_(6), 1140–1146. #link("https://doi.org/10.3758/BF03193103")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)3758/#h(0pt, weak:true)BF03193103]

#colbreak()

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). _Can an LLM learn preferences from choice data?_ (Version 3) \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.07345v3")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)arxiv.#h(0pt, weak:true)org/#h(0pt, weak:true)abs/#h(0pt, weak:true)2401.#h(0pt, weak:true)07345v3] (Original work published 2024)

Regenwetter, M., Dana, J., & Davis-Stober, C. P. (2011). Transitivity of preferences. _Psychological Review, 118_(1), 42–56. #link("https://doi.org/10.1037/a0021150")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1037/#h(0pt, weak:true)a0021150]

Rieskamp, J. (2008). The probabilistic nature of preferential choice. _Journal of Experimental Psychology: Learning, Memory, and Cognition, 34_(6), 1446–1465. #link("https://doi.org/10.1037/a0013646")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1037/#h(0pt, weak:true)a0013646]

Sun, J., Shleifer, A., & Belinkov, Y. (2026). Do LLMs choose like humans? Using cognitive theory to evaluate LLM decision-making. _Findings of the Association for Computational Linguistics: EMNLP 2026_, 46552–46569. #link("https://aclanthology.org/2026.findings-emnlp.2177/")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)aclanthology#h(0pt, weak:true).#h(0pt, weak:true)org/#h(0pt, weak:true)2026.#h(0pt, weak:true)findings-emnlp.#h(0pt, weak:true)2177/#h(0pt, weak:true)]

Tversky, A., & Simonson, I. (1993). Context-dependent preferences. _Management Science, 39_(10), 1179–1189. #link("https://doi.org/10.1287/mnsc.39.10.1179")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)1287/#h(0pt, weak:true)mnsc.#h(0pt, weak:true)39.#h(0pt, weak:true)10.#h(0pt, weak:true)1179]

Wilson, R. C., & Collins, A. G. E. (2019). Ten simple rules for the computational modeling of behavioral data. _eLife, 8_, e49547. #link("https://doi.org/10.7554/eLife.49547")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)doi.#h(0pt, weak:true)org/#h(0pt, weak:true)10.#h(0pt, weak:true)7554/#h(0pt, weak:true)eLife.#h(0pt, weak:true)49547]

Zheng, C., Zhou, H., Meng, F., Zhou, J., & Huang, M. (2024). Large language models are not robust multiple choice selectors. _International Conference on Learning Representations_. #link("https://iclr.cc/virtual/2024/poster/17638")[https:/#h(0pt, weak:true)/#h(0pt, weak:true)iclr.#h(0pt, weak:true)cc/#h(0pt, weak:true)virtual/#h(0pt, weak:true)2024/#h(0pt, weak:true)poster/#h(0pt, weak:true)17638]
