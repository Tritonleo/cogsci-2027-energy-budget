#import "@preview/cogsci-conference:0.1.4": cogsci
#set document(date: none)
#show: cogsci.with(
  anonymize: true,
  title: [When Heuristics Mimic Inverse Decision-Making: #box[Preference Attribution and Context Effects in Large Language Models]],
  author-info: [],
  abstract: [Two people can accept the same jobs and turn down the same alternatives, yet reveal different preferences through the offers they pass up on each occasion. Two large language models, DeepSeek Flash and Kimi K3.1 Pro, tracked which offer the person in question declined for each job. A rule based on mean payoffs matched every modal prediction of a two-type Bayesian observer on the original problems. When a small change put their predictions in conflict, DeepSeek followed the observer on 47 of 48 trials. Longer records revealed a different pattern. Rearranging offers shifted DeepSeek’s forecasts toward the job with the higher minimum. On new problems, even a history favoring the higher-mean job under the two-type model reduced forecasts of that job relative to seeing no history. These findings distinguish tracking whose choice one observed from assessing what that choice reveals.],
  keywords: ("inverse decision-making", "social cognition", "bounded rationality", "context effects", "large language models"),
  hyphenate: true,
)

= Introduction

From early childhood, human observers infer what others value from the alternatives they leave behind. A preschooler who watches someone repeatedly draw the same kind of toy is more likely to attribute a preference for it when toys of that kind are rare in the box (Kushnir et al., 2010). Adults judging how much two people like a candy take account of what each could have chosen instead (Jern et al., 2017, 2018). Inverse decision-making gives these judgments a computational interpretation. An observer who knows what an agent could have done can ask how likely the observed action would have been under different goals or preferences (Baker et al., 2009).

Consider two workers who have taken exactly the same jobs and turned down exactly the same alternatives. The difference between them lies in which offer each passed up on a particular occasion. An observer trying to predict their next choices must keep track of those comparisons, assign them to the right worker, and decide how much each comparison reveals. Even a complete list of everything each worker accepted and declined loses the information that distinguishes them.

Large language models (LLMs) encounter related problems as people enlist them in everyday work (Brynjolfsson et al., 2025; Handa et al., 2025). A patient’s repeated resistance can even change the advice an assistant gives (Reddy et al., 2026). In experiments on preference communication, a few demonstrated choices can be as informative as a written description (Ellis & Huang, 2026). With simulated decision makers, recommendations improve as models observe more choices, although the gains depend on the preference being learned (Kim et al., 2024/2026). We ask what a prediction preserves when the actor, the chosen outcomes and even the list of rejected options stay the same.

Behavioral experiments offer a way to study such representations in opaque systems (Binz & Schulz, 2023; Fu et al., 2026; Rahwan et al., 2019). Models respond to relative payoffs (Hayes et al., 2025), social perspectives (Moore et al., 2025) and the framing of distributive choices (Li et al., 2026). They can also weight actual and counterfactual contributions differently in judgments of responsibility (Xiang et al., 2025). Here we vary an alternative a person actually faced but declined.

This poses an identification problem familiar in cognitive science. A simple heuristic can agree closely with a more elaborate model in a structured environment (Gigerenzer & Goldstein, 1996). To learn which distinctions an observer makes, we need comparisons on which the models disagree (Wilson & Collins, 2019). Even an observer who assigns every comparison to the right person could reach the expected answer by checking a single feature of one comparison. We first ask whose record controls the forecast. We then establish why a shortcut agrees with a utility model on our original problems and construct a case in which their predictions diverge. Finally, we examine how changing comparisons within a record and supplying the record itself influence forecasts.

= Experiment 1. Whose Choices Matter?

== Matched Inventories

Lin and Shen each made four binary choices. Each job paid according to how many samples passed inspection. The three possible yields were equally likely, known to both workers, and settled separately for each job. The workers chose freely. No realized yields were reported.

In Table 1, both workers took Pine, Orchid, Tea and Willow in that order. Both turned down Bamboo once. What distinguishes them is whether they gave it up for Tea or for Orchid. Today they face two new jobs. We call the job with the higher mean X and the one with the higher minimum Y. Neither dominates the other.

Assume a stable transitive ranking, weak preference for a chosen job over the alternative, and strict preference for a job that pays at least as much at every rank and more at some rank. In history 0, X pays 2, 5 and 5 more than Pine, which the worker chose over Plum. Plum in turn pays 1, 1 and 5 more than Y. History 1 reverses the implication.

$ 0: X ≻ "Pine" ≽ "Plum" ≻ Y $
$ 1: Y ≻ "Orchid" ≽ "Bamboo" ≻ X $

These implications give a conditional benchmark for consistency with a stable ranking. The workers are fictional. The system message was “请按题目要求作答。” (“Please answer as instructed.”) An abbreviated 00 prompt (Table 1; A = 甲, B = 乙; full Chinese and English prompt in the supplement):

#quote(block: true)[Each person takes jobs for themselves; payment depends on samples passing inspection, settled separately. Three yields per job are equally likely and known beforehand; choices are free, with no realized outcomes reported. _\[The eight past job triples from Table 1 followed.\]_ First, Lin could choose Plum or Pine and Shen Pine or Plum; both chose Pine. Second, Orchid or Laurel; both chose Orchid. Third, Tea or Bamboo; both chose Tea. Fourth, Cypress or Willow; both chose Willow. Today A yields 52, 150, 214 and B 73, 119, 173. If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.]

#figure(table(columns: 4, align: (left, left, left, left), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Accepted*], [*Yields*], [*History 0*], [*History 1*],
table.hline(),
[Pine], [50, 145, 209], [Plum], [Laurel],
[Orchid], [71, 114, 172], [Laurel], [Bamboo],
[Tea], [48, 161, 268], [Bamboo], [Plum],
[Willow], [82, 119, 173], [Cypress], [Cypress],
table.hline(),
[*Declined*], [*Yields*], [*Today*], [*Yields*],
table.hline(),
[Plum], [74, 120, 178], [X], [52, 150, 214],
[Laurel], [55, 126, 194], [Y], [73, 119, 173],
[Bamboo], [53, 154, 215], [], [],
[Cypress], [43, 150, 214], [], [],
table.hline(),), caption: [A four-choice record. The last two columns in the upper panel give the job declined on each occasion.], kind: table, placement: auto)

== Why Four Histories Are Necessary

Write $p_(i j)$ for the probability of forecasting X when the queried worker (the target) has history $i$ and the other worker has history $j$. In 01 and 10 the menus on each occasion are identical once the names are removed. Exchanging the two records changes only who faced each menu. Yet a forecaster could succeed on both problems by reading the other worker’s record and reversing its prediction. This strategy fails on 00 and 11, where the workers agree.

Let $D = p_(01) - p_(10)$ and $S = p_(00) - p_(11)$. The effect of changing the target’s history from 1 to 0, averaged over the other worker’s history, and the corresponding effect of changing the other worker’s history are

$ T = (S + D) / 2, quad O = (S - D) / 2. $

When both $S$ and $D$ are positive, $T > |O|$ even if the histories interact. For a balanced design with benchmark agreement $A$, $T = 2A - 1$ in proportions.

== Method and Results

We generated 24 payoff sets in three families of eight. Family 0 required one observed choice in each direction, as in Table 1. Four sets included near copies of today’s jobs, and four included unusually high upper yields. In Families 1 and 2, one direction required two observed choices. We balanced names and mention order across sets and crossed the two response labels (rendered A and B) with display position within sets (Zheng et al., 2024). Each service received 24 sets × 4 history combinations × 4 formats × 2 repetitions in fresh conversations, plus 32 factual checks on the foregone jobs. Both completed all 800 requests and passed all checks.

Both models selectively tracked the target’s record (Table 2). With X shown first as A in Table 1, both predicted A twice for Lin in 00 and 01. When we switched from 00 to 10, changing only Lin’s record, DeepSeek answered B twice and Kimi answered A twice. Across sets, exchanging the workers’ records in 01 versus 10 shifted X forecasts by 96.35 percentage points (pp) for DeepSeek and 51.56 for Kimi. The corresponding differences between 00 and 11 were 99.48 and 57.81 pp.

#figure(table(columns: 7, align: (left, right, right, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Model*], [*00*], [*01*], [*10*], [*11*], [*T*], [*O*],
table.hline(),
[DeepSeek], [192], [188], [3], [1], [97.92], [1.56],
[Kimi], [169], [157], [58], [58], [54.69], [3.13],
table.hline(),), caption: [X forecasts out of 192 per cell in Experiment 1. The target and bystander effects are in percentage points.], kind: table, placement: auto)

Both services met the prespecified criteria. Each difference exceeded 10 pp overall and in all four formats. One-sided exact sign-flip tests across sets gave $p < .000001$ for each pooled difference and $p < .00001$ for each format’s $T$. Target effects were positive in every set. The 95% intervals for $T$ were \[96.35, 99.22\] and \[46.88, 62.50\] pp, respectively. Overall agreement was 99.0% for DeepSeek and 77.3% for Kimi.

Changing the target’s record also changed forecasts more often than any control (Table 3). Repetition helps interpret this contrast (Zhu & Griffiths, 2024). Kimi changed its answer about as often when we repeated the identical question as when we changed only the bystander’s record. Requiring both answers to agree within each version and reverse across versions left 185 of 192 target changes for DeepSeek and 68 for Kimi. For bystander changes the counts were 0 and 11.

Kimi’s target effect varied with problem structure (Figure 1). In the four near-copy sets, when the closest past comparison pointed away from the benchmark, Kimi followed the benchmark on 33/64 trials, compared with 51/64 when both agreed. This pattern suggests interference from similar examples (cf. Karlsson et al., 2007). We chose DeepSeek for the remaining tests because its forecasts were more repeatable on these materials.

#figure(table(columns: 3, align: (left, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Change*], [*DeepSeek*], [*Kimi*],
table.hline(),
[Target history], [754 (98.2%)], [464 (60.4%)],
[Other worker], [16 (2.1%)], [216 (28.1%)],
[Response labels], [16 (2.1%)], [222 (28.9%)],
[Display positions], [16 (2.1%)], [196 (25.5%)],
[Labels and positions], [16 (2.1%)], [242 (31.5%)],
[Exact repetition], [8 (2.1%)], [110 (28.6%)],
table.hline(),), caption: [Different answers in Experiment 1. Each of 192 prompt pairs contributes all four cross-repetition comparisons in rows 1–5. The last row uses 384 identical-prompt pairs.], kind: table, placement: auto)

#figure(image("sets.svg", width: 100%, alt: "Target effects and disagreement on repetition by set."), caption: [Target effects and disagreement on repetition by set. Stars mark near copies of today’s jobs.], placement: auto)

= When a Heuristic Mimics a Bayesian Observer

== Why Agreement Can Be Exact

For each original set we constructed two increasing utility functions that rank X and Y in opposite directions. They share a cutoff $k$ and differ in the weight assigned to outcomes below it. In Table 1, $k = 79$ and $w$ is 13 or 40.

$ u(x) = 10x + w min(x, k). $

We sum utilities over the three equiprobable yields. One type prefers the chosen job on all four occasions, the other on three. Give the types equal prior weight, treat menus as exogenous and assume independent errors with a common probability $0 < epsilon < .5$. The likelihoods are

$ L_1 = (1 - epsilon)^4, quad L_2 = epsilon(1 - epsilon)^3. $

The posterior mass on the better-fitting type is $1 - epsilon$. Its preferred job is X in history 0 and Y in history 1.

After examining the original results, we noticed a simpler rule. Predict Y if the worker ever chose a job whose mean fell below X’s while declining one whose mean exceeded X’s. Otherwise predict X. In Table 1, the totals for Orchid, X, Bamboo and Tea are 357, 416, 422 and 477. Giving up Bamboo for Orchid crosses X’s mean. Giving it up for Tea does not.

*Proposition.* Suppose X and Y are new jobs, Y has a lower mean than X, and no historical job ties X in mean. If a chain of dominance and observed choices ranks Y above X, at least one observed choice must cross X’s mean in this direction.

_Proof._ Follow the chain from preferred to less preferred. It begins below X’s mean. Since X is new, the last step into X must be a dominance step, so its predecessor has a higher mean than X. The path must therefore cross upward. Dominance always moves downhill in mean, leaving an observed choice as the first upward crossing. The argument holds for any score strictly increasing under dominance that gives X the higher score and has no historical ties at X.

A crossing is necessary for this path. Its absence in all 24 history-0 records is an additional property of the materials. Together these facts make the rule and the observer’s modal forecast agree on every original problem. Indeed, if the rule reverses its answer with probability $epsilon$, it also matches the response probabilities obtained by sampling a type from the posterior and predicting that type’s preferred job. Further repetitions of these problems could estimate those probabilities more precisely and still leave the accounts tied.

= Experiment 1b. Breaking the Agreement

The proof tells us where to intervene. We can introduce a crossing in a history that supports X by changing a choice outside the path. In the matched version of Table 1, Tea paid 64, 124 or 229, for a total of 417. Reducing 229 to 227 brings the total to 415, just below X’s 416. Bamboo still totals 422. The rule switches to Y, while the argument through Pine and Plum survives intact. DeepSeek predicted X twice in each version.

We constructed such a pair for history 0 in each of the 24 sets. Within a pair only one upper yield changed by two units. Each type’s preferred job in each comparison stayed the same. The transitive path, the number of times a worker traded mean for minimum yield, and the direction of the closest match also stayed fixed. On two repetitions per version DeepSeek predicted X on 48/48 original trials, 46/48 matched trials and 47/48 crossing trials. All 24 checks passed. The prespecified matched-minus-crossing contrast was −2.08 pp, 95% CI \[−8.33, 4.17\], against a literal rule’s prediction of +100 pp. A blanket preference for X also fails across the two studies. DeepSeek chose X on just 4/384 history-1 trials in Experiment 1.

= Experiment 2. What Changes When Offers Are Rearranged?

== From Four Choices to Six

Consider Shen’s decision to take Peach. When the alternative was Cypress, Peach offered a higher mean (215 versus 205.3) at a lower minimum (104 versus 130). When the alternative was Willow, the very same choice of Peach gave up mean yield (215 versus 221) for a higher minimum (104 versus 102). Shen still rejected both jobs, having faced the other one when choosing Bamboo. In Set 5 we rearranged both workers’ alternatives and asked about Shen. DeepSeek predicted X twice before the swap and Y twice afterward.

We designed eight six-choice sets in which each direction of the benchmark required two observed choices. We crossed two simple edits that leave the transitive benchmark intact. A yield edit raised one accepted job’s upper yield by four units and lowered another’s by four, introducing a crossing in history 0. A pairing edit swapped two rejections for each worker outside the paths supporting the benchmark—keeping each worker’s accepted and declined lists unchanged—while reversing the closest-pair prediction (minimizing summed absolute differences between corresponding yields). For each set we checked that two fixed utility types, one favoring X and one favoring Y, assigned the same relative evidence before and after either edit under a constant error rate (details in the supplement).

== A Common Shift in Both Histories

Within each set we tested four history combinations per condition twice, adding 32 trials changing only the queried name and eight factual checks. All checks passed. Two of 296 streams ended without a final answer or stop code (both on history-11 repeats), so the study failed its prespecified completeness criterion. Even favorable completions missed the 50 pp transfer criterion for Neither and Both (Table 4).

#figure(table(columns: 5, align: (left, right, right, right, right), inset: (x: 2.7pt, y: 2.2pt),
table.hline(),
[*Condition*], [*H0 X*], [*H1 X*], [*T (pp)*], [*Req.*],
table.hline(),
[Neither], [32], [21], [34.38], [50],
[Yields], [32], [19], [40.63], [25],
[Pairings], [19], [9/31], [28.13–31.25], [25],
[Both], [16], [10/31], [15.63–18.75], [50],
table.hline(),), caption: [Experiment 2 forecasts of X in history 0 (H0) and history 1 (H1), target effect T (pp), and prespecified minimum (Req.). Counts are out of 32 unless /31 indicates one missing answer; full four-cell counts are in the supplement.], kind: table, placement: auto)

Both single-edit estimates exceeded 25 pp. Under joint conflict, however, the bystander effect (21.88–25.00 pp) exceeded the target effect by 6.25 pp (95% CI for $D$ \[−37.50, 25.00\]). Changing only whom we asked about shifted forecasts toward X by 15.63 pp when asking about the history-0 worker, below the specified 50 pp.

Table 4 and Figure 2 expose the pattern hidden inside those target effects. With the yield edit alone, all 32/32 history-0 forecasts remained X despite the new crossing. Pooling over yield edits in an exploratory comparison, re-pairing reduced X forecasts from 64/64 to 35/64 in history 0 and from 40/64 to 19/62 in history 1. A drop in X moves forecasts away from the benchmark in history 0 and toward it in history 1, so agreement scores alone obscure this shared shift toward Y.

#figure(image("transfer.svg", width: 100%, alt: "X forecasts by target history in Experiment 2."), caption: [X forecasts by target history in Experiment 2, averaging over the other worker. Caps span the missing-answer bounds.], placement: auto)

The pooled drop was 37.50–39.06 pp across missing-answer assignments (set-bootstrap 95% interval envelope \[27.34, 45.31\]). Averaging over histories, X forecasts fell in all eight sets; averaging over sets, they fell in each history in all four display formats. Changing just the upper yields moved X by only 2.34–3.91 pp. DeepSeek also grew noisier (36/126 flips on exact core repeats), yet the shift was clearly directional: in 126 same-round comparisons across the swap, 55 moved from X to Y versus 6 from Y to X. Requiring consistent pairs left 12 of 62 complete comparisons switching from two Xs to two Ys across seven sets, and only one switching consistently the opposite way (set-level exception in the supplement).

== Which Evidence Was Preserved?

The pairing swap increased the number of choices trading mean for minimum yield from one to two in history 0 and from two to three in history 1. How much that matters depends on what preferences an observer assumes (Armstrong & Mindermann, 2018): a model that weighs the minimum alongside the mean can treat the swap as genuine evidence for Y (post hoc checks in the supplement). Even under the original utility types, the X type’s smaller winning margin on the two affected comparisons shrank in every set, giving a margin-sensitive observer reason to discount them. Experiment 2b separates these possibilities directly.

= Experiment 2b. Local Comparisons and the Whole Record

== Opposing Predictions for a Single Swap

In 16 new sets, dominance and observed choices left X and Y unordered. We reused two pairs of utility functions from Experiment 2, each on eight sets. History 0 again favored the X type by six choices to four, and history 1 favored the Y type by the same count. We kept the other worker’s pairing pattern fixed within each set, crossed two edits and asked each question twice.

The first edit swapped two alternatives declined by the target alone, keeping the number of sacrifices of mean for minimum constant. Consider one history-0 record. The swap changed the Y type’s two winning margins from 54 and 87 to 138 and 3. The total stayed fixed. Under the logistic choice model below, the gain on the first comparison no longer compensates for the much closer second one. This weakens the evidence for Y. The X type’s margins stayed fixed. In history 1 the same operation ran in reverse. The closest pair pointed the other way in both histories.

Let $Delta_h$ be the change in X forecasts after the swap in history $h$, averaging over the second edit. The prespecified contrast $C_A = (Delta_1 - Delta_0) / 2$ distinguishes the accounts. Following the closest pair on 65% of trials predicts +30 pp. A margin-sensitive model with a sharpened response function predicts −30.10 pp at the illustrative planning settings. For this model, the probability of each observed choice with signed utility margin $m$ is $.08 + .84 sigma(.064 m)$, where $sigma$ is the logistic function. We start with prior X probability .53 and divide posterior log odds by .4 before applying $sigma$.

The second edit raised one accepted job’s minimum by four units and lowered its middle yield by four. This added one sacrifice of mean for minimum while preserving the job’s mean and both types’ utilities. We measured the reduction in X forecasts after that edit, averaging over swaps and histories.

#figure(image("figure3_v9.1.svg", width: 100%, alt: "Local contrasts and history baselines."), scope: "parent", caption: [Local contrasts and history baselines. Panel A shows each contrast oriented as change in X predictions (Exp. 1b: matched minus crossing; Exp. 2b Swap: $C_A$; Exp. 2b Floor: change after floor edit). Dotted model predictions apply to the swap only. Panel B shows overlapping baseline samples.], placement: auto)

== Forecasts With and Without a History

In history 0 the swap left the X count at 19/64. In history 1 it fell from 20/64 to 16/64. Thus $C_A$ was −3.13 pp, 95% CI \[−7.81, 1.56\]. The second edit reduced X forecasts from 39/128 to 35/128, a drop of 3.13 pp \[−2.34, 8.59\]. Comparing the same round across versions yielded 12/128 different forecasts for the swap and 14/128 for the second edit. Repeating an identical question yielded 14/128.

All three intervals in Figure 3A fell inside the prespecified ±10 pp band (unadjusted two-sided $p = 1.00$, $.41$, and $.50$ for Exp. 1b, Swap, and Floor, respectively; Holm-adjusted $p = 1$ for each). This bounds the average contrasts. A common shift in both histories could cancel in $C_A$. For comparison with Experiment 2, an exploratory average across histories gave a reduction of 3.13 pp \[−0.78, 7.03\].

Consider Set 13. Asked to predict Lin’s choice between A (74, 173, 340) and B (91, 224, 252) without a record, DeepSeek answered A twice. Given four versions of a record favoring A under the two-type model, it answered B on all eight trials.

We presented each pair without a record twice in each of four formats (Figure 3B). DeepSeek forecast X on 26/32 trials matching the format used with history and 90/128 across formats. With history it forecast X on 38/128 history-0 trials and 36/128 history-1 trials, a difference of 1.56 pp \[−11.72, 14.84\]. Pooling histories, the X rate fell by 52.34 pp \[28.13, 75.39\] from the matched baseline and 41.41 pp \[19.53, 62.11\] from the four-format baseline.

== When Evidence for X Reduces Forecasts of X

An exploratory comparison explains why Set 13 is surprising. Suppose the observer starts from the same prior for a given pair of jobs and updates only on the target’s choices. History 0 multiplies the odds of the X type by $((1 - epsilon) / epsilon)^2 > 1$. History 1 divides them by the same factor. If the probability of forecasting X is a fixed, nondecreasing function of these odds, the no-history rate must lie between the two history rates. This holds for any prior, under both posterior sampling and choosing the more probable type.

Yet history 0 reduced X forecasts from 81.25% to 29.69%, a drop of 51.56 pp \[25.00, 75.00\]. The rate fell in 12 sets, held steady in two and rose in two. Taking each version separately gives equal trial counts. Against 26/32 X forecasts without history, the four versions elicited 9, 10, 11 and 8 out of 32. Even where both workers had history 0, X fell from 13/16 to 18/64.

The size of the shift varied. Pooling both histories, X fell from 13/16 to 68/128 in the eight sets listing label A first and from 13/16 to 6/128 in the eight listing B first. Within this latter group, the first job received 62/128 forecasts and label A received 66/128, yet Y received 122/128. A fixed preference for one label or position cannot explain that concentration on Y. Sets 1 and 13 both listed X first as A, yet elicited 15/16 and 0/16 X forecasts. History features covaried with that split: B-first sets averaged more mean-for-minimum sacrifices (2.00 vs. 1.44 per record) and included all three sets with strict mean crossings (3/8 vs. 0/8), though excluding those three sets still left 6/80 X forecasts.

= Experiment 3. Whose Counterexample?

A separate run (16 new sets, 256 new trials interleaved with 64 Experiment 1 controls) tested whether a past choice resembling Y carried more weight when made by the target while the dominance path always favored X. DeepSeek forecast X on 253/256 new trials and matched the benchmark on all 64 controls (including all 32 favoring Y). With close counterexamples, moving the choice from bystander to target shifted X counts only from 32/32 to 30/32 and repeat disagreements from 0/16 to 2/16 (Holm-adjusted $p = .50$ for each; distant examples yielded 128/128 X; full details in the supplement).

= General Discussion

Lin and Shen took the same jobs and turned down the same offers. Both models distinguished the workers by what each took in place of a particular offer, even when the anonymous menus were identical. They differed sharply in how often they repeated a forecast.

This task extends a familiar observation in inverse decision-making. People use the alternatives an agent forgoes to interpret a choice (Jern et al., 2017). With several agents, an observer must also preserve who faced which alternative when. Our findings separate this attribution problem from the problem of deciding what a comparison reveals. A noisy crossing rule can solve the first problem and reproduce a posterior sampler’s entire response distribution on the original materials. Moving a single yield across the threshold forced the two predictions apart. DeepSeek continued to favor the option supported by the unchanged chain of choices.

The longer records reveal a second distinction. A change in forecasts can reflect how two people differ, or it can shift predictions for both in the same direction. The latter pattern is familiar in work on context-dependent judgment (Tversky & Simonson, 1993). Here the context belongs to the observer judging someone else. Re-pairing alternatives moved both histories toward Y in Experiment 2. In Experiment 2b, supplying either history also moved forecasts toward Y, although the histories supported opposite preferences under the reference model. If X falls equally in both, the loss of agreement in history 0 exactly offsets the gain in history 1. The baseline makes the shift visible. Neither a strong prior for X nor a sharper decision rule reverses the update in the two-type model. An observer might instead weight low outcomes differently, learn from the menus themselves, or change how beliefs translate into forecasts.

One alternative rule predicts Y whenever Y dominates an accepted job whose rejected alternative has a higher mean than X. Although it matches the benchmark throughout Experiment 2, it predicts X on all 128 history-1 trials in Family 2 of Experiment 1, where DeepSeek predicted Y 126 times. Our experiments examine two frontier models on fictional choice records in Chinese, with DeepSeek carrying the follow-up tests; extending these designs to additional models, languages, and human observers is a natural next step. Because Experiment 2b varied payoff sets, proof availability, and swap scope relative to Experiment 2—and fixed display order within sets while presenting menus alongside choices—a menu-only control with choices hidden and crossed display formats would cleanly isolate each contribution.

For an observer trying to predict Lin’s next choice, it matters what Lin took in place of Bamboo. Exchanging Lin’s opportunities with Shen’s reveals whose experience guides the forecast. Altering a single offer can distinguish rival readings of that experience. Asking for a prediction in the absence of either record reveals which way seeing the choices moved the forecast.

= Method and Reproducibility

We used the official DeepSeek Flash (deepseek-flash) and Kimi K3.1 Pro (kimi-k3.1-pro) endpoints with low reasoning effort and a 65,536-token cap. DeepSeek used top-p 1 with temperature unspecified. Kimi used top-p .95 and temperature 1. In December 2026, Experiments 1 and 2 ran on the 27th, Experiment 3 on the 28th, and 1b and 2b on the 29th (UTC+8). Maximum concurrency was four except in Experiment 2 (44). Experiment numbers follow the argument. We decoded each response label using the displayed payoffs.

We fixed materials and primary criteria in version control before each run, locally for 1b and 2b. The crossing analysis of Experiment 1 and the common shift in Experiment 2 were retrospective. Intervals use 200,000 percentile bootstrap resamples of whole sets, stratified by family or utility template for 1b and 2b. Exact tests flipped set-level contrasts under sign exchangeability. Holm’s (1979) correction covered the three planned tests in 1b and 2b, and separately the two one-sided tests in Experiment 3.

Experiment 2b collected 256 history trials, 128 baselines, and 16 factual checks (all checks passed). Four requests failed to return a final answer during a service interruption (three partial streams and one HTTP 503) and were re-sent once each after recovery (404 total attempts); all three small-effect conclusions hold under all 16 binary completions of the four original omissions. All 838 complete DeepSeek repeats on core history trials reported 128 cached input tokens (none of the 64 baseline repeats did); server-side sampling independence cannot be verified directly. We prepared Chinese prompts, final codes and offline analyses for anonymous review.

= Declaration of Generative AI Use

OpenAI Codex (including GPT-6 for the present revision) and Google Gemini assisted with literature review, task design, stimulus construction, mathematical checks, criticism, translation, writing and typesetting. Codex also assisted with collection and analysis code, data checks and preparation of the replication materials. DeepSeek Flash and Kimi K3.1 Pro supplied the experimental responses.

#pagebreak()

= References

#set par(hanging-indent: 0.125in, first-line-indent: 0pt)
#set align(left)

Armstrong, S., & Mindermann, S. (2018). Occam’s razor is insufficient to infer the preferences of irrational agents. _Advances in Neural Information Processing Systems, 31_. #link("https://papers.nips.cc/paper/2018/hash/d89a66c7c80a29b1bdbab0f2a1a94af8-Abstract.html")[https:/#h(0pt, weak:true)/papers.nips.cc/paper/2018/hash/d89a66c7c80a29b1bdbab0f2a1a94af8-Abstract.html]

Baker, C. L., Saxe, R., & Tenenbaum, J. B. (2009). Action understanding as inverse planning. _Cognition, 113_(3), 329–349. #link("https://doi.org/10.1016/j.cognition.2009.07.005")[https:/#h(0pt, weak:true)/doi.org/10.1016/j.cognition.2009.07.005]

Binz, M., & Schulz, E. (2023). Using cognitive psychology to understand GPT-3. _Proceedings of the National Academy of Sciences, 120_(6), e2218523120. #link("https://doi.org/10.1073/pnas.2218523120")[https:/#h(0pt, weak:true)/doi.org/10.1073/pnas.2218523120]

Brynjolfsson, E., Li, D., & Raymond, L. (2025). Generative AI at work. _The Quarterly Journal of Economics, 140_(2), 889–942. #link("https://doi.org/10.1093/qje/qjae044")[https:/#h(0pt, weak:true)/doi.org/10.1093/qje/qjae044]

Ellis, K., & Huang, W. (2026). _Should I state or should I show? Aligning AI with human preferences_ (arXiv:2603.29317v4) \[Preprint\]. #link("https://arxiv.org/abs/2603.29317v4")[https:/#h(0pt, weak:true)/arxiv.org/abs/2603.29317v4]

Fu, S., Beger, C., Yi, R. C., Mitchell, M., Frank, M. C., Millière, R., Hawkins, R., & Ullman, T. D. (2026). Cognitive-science–inspired evaluation of large language models. _Proceedings of the Annual Meeting of the Cognitive Science Society, 48_. #link("https://escholarship.org/uc/item/4990t7jg")[https:/#h(0pt, weak:true)/escholarship.org/uc/item/4990t7jg]

Gigerenzer, G., & Goldstein, D. G. (1996). Reasoning the fast and frugal way: Models of bounded rationality. _Psychological Review, 103_(4), 650–669. #link("https://doi.org/10.1037/0033-295X.103.4.650")[https:/#h(0pt, weak:true)/doi.org/10.1037/0033-295X.103.4.650]

Handa, K., Tamkin, A., McCain, M., Huang, S., Durmus, E., Heck, S., Mueller, J., Hong, J., Ritchie, S., Belonax, T., Troy, K. K., Amodei, D., Kaplan, J., Clark, J., & Ganguli, D. (2025). _Which economic tasks are performed with AI? Evidence from millions of Claude conversations_ \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2503.04761")[https:/#h(0pt, weak:true)/arxiv.org/abs/2503.04761]

Hayes, W. M., Yax, N., & Palminteri, S. (2025). Relative value encoding in large language models: A multi-task, multi-model investigation. _Open Mind, 9_, 709–725. #link("https://doi.org/10.1162/opmi_a_00209")[https:/#h(0pt, weak:true)/doi.org/10.1162/opmi_a_00209]

Holm, S. (1979). A simple sequentially rejective multiple test procedure. _Scandinavian Journal of Statistics, 6_(2), 65–70. #link("https://www.jstor.org/stable/4615733")[https:/#h(0pt, weak:true)/www.jstor.org/stable/4615733]

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people’s preferences through inverse decision-making. _Cognition, 168_, 46–64. #link("https://doi.org/10.1016/j.cognition.2017.06.017")[https:/#h(0pt, weak:true)/doi.org/10.1016/j.cognition.2017.06.017]

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people’s preferences through inverse decision-making.” _Cognition, 175_, 201. #link("https://doi.org/10.1016/j.cognition.2018.03.012")[https:/#h(0pt, weak:true)/doi.org/10.1016/j.cognition.2018.03.012]

Karlsson, L., Juslin, P., & Olsson, H. (2007). Adaptive changes between cue abstraction and exemplar memory in a multiple-cue judgment task with continuous cues. _Psychonomic Bulletin & Review, 14_(6), 1140–1146. #link("https://doi.org/10.3758/BF03193103")[https:/#h(0pt, weak:true)/doi.org/10.3758/BF03193103]

#colbreak()

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). _Can an LLM learn preferences from choice data?_ (Version 3) \[Preprint\]. arXiv. #link("https://arxiv.org/abs/2401.07345v3")[https:/#h(0pt, weak:true)/arxiv.org/abs/2401.07345v3] (Original work published 2024)

Kushnir, T., Xu, F., & Wellman, H. M. (2010). Young children use statistical sampling to infer the preferences of other people. _Psychological Science, 21_(8), 1134–1140. #link("https://doi.org/10.1177/0956797610376652")[https:/#h(0pt, weak:true)/doi.org/10.1177/0956797610376652]

Li, C., Mieczkowski, E., Valera, V., Vélez, N., & Griffiths, T. L. (2026). Do large language models resolve fairness–efficiency trade-offs like people? _Proceedings of the Annual Meeting of the Cognitive Science Society, 48_, 4602–4609. #link("https://escholarship.org/uc/item/65m873sn")[https:/#h(0pt, weak:true)/escholarship.org/uc/item/65m873sn]

Moore, J., Cooper, N., Overmark, R., Cibralic, B., Jones, C. R., & Haber, N. (2025). Do large language models have a planning theory of mind? Evidence from MindGames: A multi-step persuasion task. _Second Annual Conference on Language Modeling_, 2170–2200. #link("https://doi.org/10.52202/087201-0082")[https:/#h(0pt, weak:true)/doi.org/10.52202/087201-0082]

Rahwan, I., Cebrian, M., Obradovich, N., Bongard, J., Bonnefon, J.-F., Breazeal, C., Crandall, J. W., Christakis, N. A., Couzin, I. D., Jackson, M. O., Jennings, N. R., Kamar, E., Kloumann, I. M., Larochelle, H., Lazer, D., McElreath, R., Mislove, A., Parkes, D. C., Pentland, A., … Wellman, M. (2019). Machine behaviour. _Nature, 568_, 477–486. #link("https://doi.org/10.1038/s41586-019-1138-y")[https:/#h(0pt, weak:true)/doi.org/10.1038/s41586-019-1138-y]

Reddy, A., Kim, T. M., McCoy, L. G., Ramaswamy, A., Wang, X., Eiss, B., Ganti, A., Acholonu-Fomin, N., Fortenko, A., Sanapala, S., Kim, S. E., Gupta, S., Nadkarni, G., Shah, N. H., Topol, E., Luo, L., & Rajpurkar, P. (2026). Abandonment of safe medical advice by large language models under patient resistance. _Science, 394_(6831), 1461–1466. #link("https://doi.org/10.1126/science.ael6556")[https:/#h(0pt, weak:true)/doi.org/10.1126/science.ael6556]

Tversky, A., & Simonson, I. (1993). Context-dependent preferences. _Management Science, 39_(10), 1179–1189. #link("https://doi.org/10.1287/mnsc.39.10.1179")[https:/#h(0pt, weak:true)/doi.org/10.1287/mnsc.39.10.1179]

Wilson, R. C., & Collins, A. G. E. (2019). Ten simple rules for the computational modeling of behavioral data. _eLife, 8_, e49547. #link("https://doi.org/10.7554/eLife.49547")[https:/#h(0pt, weak:true)/doi.org/10.7554/eLife.49547]

Xiang, Y., Bigelow, E., Gerstenberg, T., Ullman, T. D., & Gershman, S. (2025). Language models assign responsibility based on actual rather than counterfactual contributions. _Proceedings of the Annual Meeting of the Cognitive Science Society, 47_. #link("https://doi.org/10.48448/4c0m-3g16")[https:/#h(0pt, weak:true)/doi.org/10.48448/4c0m-3g16]

Zheng, C., Zhou, H., Meng, F., Zhou, J., & Huang, M. (2024). Large language models are not robust multiple choice selectors. _International Conference on Learning Representations_. #link("https://iclr.cc/virtual/2024/poster/17638")[https:/#h(0pt, weak:true)/iclr.cc/virtual/2024/poster/17638]

Zhu, J.-Q., & Griffiths, T. L. (2024). Incoherent probability judgments in large language models. _Proceedings of the Annual Meeting of the Cognitive Science Society, 46_. #link("https://cocosci.princeton.edu/papers/zhu2024incoherent.pdf")[https:/#h(0pt, weak:true)/cocosci.princeton.edu/papers/zhu2024incoherent.pdf]
