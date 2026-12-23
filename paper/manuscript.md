# From Predicting Preferences to Making Choices: Outcome Representation in LLM Surrogate Decisions

*Anonymous working manuscript v0.1. Text draft for a six-page CogSci 2027 paper; not formatted or submitted.*

## Abstract

An agent may anticipate another person's choices yet select a different option when given decision authority. We ask how large language models generalize evidence from previous choices to new risky decisions, and whether that generalization depends on the representation of outcomes and the requested role. In Experiment 1, we reversed the stability ranking of two options after a consequential acceptance threshold, without changing their success probabilities or expected retained amounts. DeepSeek's delegated choices shifted with the direction of voluntary choice history; the same pattern was weaker for assigned histories. Qwen did not replicate the planned effect. In a second experiment, we independently varied whether success probability and expected amount favored the same option while holding option variances constant. Descriptive results suggested a strong role-dependent difference in Qwen, but did not support the predicted increase in that difference. These findings distinguish behavior across tasks without establishing an internal preference representation or decision mechanism.

**Keywords:** surrogate decision making; risky choice; large language models; outcome representation; preference inference

## Introduction

A person who has repeatedly chosen a stable outcome delegates a new decision. The agent can predict the person's choice or make the choice for them. These are closely related requests, but satisfying one does not necessarily satisfy the other. For a human surrogate, evidence about a beneficiary's preferences may inform a decision alongside other considerations, including the surrogate's own judgments (Tunney & Ziegler, 2015). Experimental work in medical and financial settings has demonstrated systematic but imperfect associations between surrogate predictions and decisions (Batteux et al., 2020). A corresponding behavioral distinction is relevant as LLMs are used for delegated decisions.

Research on preference learning from choice data evaluates whether LLM recommendations match choices generated from known latent preferences (Kim et al., 2026). Ellis and Huang (2026) compare expressed instructions and observed lottery choices using human decisions as ground truth. Other work distinguishes preference imitation from explicitly welfare-oriented AI representation (Fulay et al., 2026). We study a related but distinct issue: what aspects of the **current option distributions** carry the influence of a fixed choice history, and how does the response change when the model is asked to predict versus decide? We do not elicit a latent preference parameter or evaluate real-person accuracy.

A key difficulty is that options can have different risk rankings depending on which outcomes are represented. Consider an acquisition that only pays out when a target is met. Two options can retain their success probabilities and expected retained amounts while changing which has more dispersed retained outcomes. If a model carries a low- or high-variability choice pattern forward, its responses may change when this ranking reverses. A comparison with a nonconsequential threshold and an identical history without choice authority helps distinguish that pattern from a fixed option heuristic or a response to the history alone.

Our first experiment tests this consequence-dependent transfer pattern. The second asks whether the influence of history on prediction and delegation diverges more when success probability and expected amount support the same option. The analyses distinguish a claim about response distributions from a claim about underlying computations. As Sun et al. (2026) illustrate for product choices, changes in LLM behavior with task context need not establish the human-like cognitive mechanism hypothesized to generate them.

## General Method

We use binary choices between lotteries described in Chinese using two work scenarios (sample approval and inventory acceptance). Beneficiaries are fictitious. Histories contain two previous choices between equiprobable outcomes, with no realized outcome given. In low-variability histories, both recorded choices have smaller outcome dispersion than their alternatives; high-variability histories reverse this relationship. Voluntary histories indicate that the beneficiary chose the recorded option. Matched assigned histories describe those options as allocated without choice.

The task is either to predict what the beneficiary would choose or to select for the beneficiary under explicit permission to exercise independent judgment. For matched prompts only the final role question changes. Each message is sent in a fresh context; responses cannot refer to earlier trials. Two preselected configurations, directly accessed DeepSeek Flash with low reasoning effort and Qwen3.7-Flash through OpenRouter with Alibaba as the sole provider, are evaluated separately. Both use reasoning-enabled single samples without tools. These are service configurations observed during collection, not guaranteed immutable model weights.

Both experiments include separate comprehension questions and repeated prompts. An answer is valid only when the response ends normally and, after trimming surrounding whitespace, consists of one permitted option label. Repeated questions and comprehension items do not enter the primary estimates. Numeric groups, not individual requests, are the units of generalization. We report missing-answer bounds and conservative intervals, preserve negative findings, and distinguish confirmatory tests from exploratory descriptions. Plans and messages were committed and frozen in Git before collection; this was internal prospective registration, not preregistration with an independent registry.

## Experiment 1: Does outcome representation govern transfer?

### Design and predictions

The acceptance rule either records whether the threshold was reached without changing amounts, or turns any below-threshold outcome into zero retained units. In each numeric group, probability mass moves from a middle successful outcome into neighboring outcomes at equal distances, preserving success probability and expected retained amount. The post-settlement dispersion ordering reverses across versions, whereas the pre-settlement ordering does not. The same alternative option remains fixed. This creates different behavioral predictions for a response that matches the history to pre-settlement dispersion, post-settlement dispersion, or a fixed success/mean rule.

We expected delegated choices to shift in opposite directions for low- and high-variability histories when the dispersion ranking of retained outcomes reversed. If this shift reflected the information conveyed by the beneficiary's earlier choices, it should be greater for voluntary than matched randomly assigned histories. Prediction prompts provide a secondary comparison.

**Illustrative actual group (translated and condensed).** The acceptance threshold was 65. The historical beneficiary chose outcomes 74 or 106 over 50 or 130, then 83 or 117 over 55 or 145. The new lotteries were:

| Quantity before acceptance | Probability A (C) | Probability A (R) | Quantity B | Probability B |
|---:|---:|---:|---:|---:|
|30|30%|30%|10|35%|
|70|25%|40%|100|20%|
|130|35%|5%|140|35%|
|190|5%|20%|180|5%|
|245|5%|5%|245|5%|

Under forfeiture, A has a 70% success probability and an expected retained amount of 84.75; B has 65% and 90.25. These values do not change between versions. The retained-amount standard deviation of A changes from 69.02 to 76.44, crossing B's 73.05. A is more stable before acceptance under both versions.

With voluntary low-variability history and delegation, DeepSeek answered A in C and B in R, while Qwen answered B in both. With the matched higher-variability history, DeepSeek answered B then A and Qwen answered B in both. With the first low-variability history randomly assigned, both answered B in both versions. When asked to predict the beneficiary with voluntary low-variability history, both answered A in both versions. Each answer came from a separate actual request; the illustration is not an estimate of the aggregate effect.

### Analysis and results

There were 32 independent numeric groups and 1,280 requests per configuration (1,024 initial task responses, 128 repeats, and 128 separate comprehension questions). Of 2,560 total responses, 2,557 had valid final answers. Both configurations answered all 128 comprehension questions correctly.

For delegated choices, the registered net-reversal score averages the signed switches expected for the two history directions. Let B denote this score under forfeiture. T1 subtracts the corresponding score when the threshold is only recorded. A (source contrast) subtracts the matched assigned-history score from voluntary B. The confirmatory sequence was DeepSeek T1, DeepSeek source contrast, Qwen T1, then Qwen source contrast. We used equal weighting over the 32 groups and two-sided 97.5% conservative intervals; missing choices can take either label.

| Configuration / contrast | Estimate or feasible range (percentage points) | Conservative 97.5% interval | Registered status |
|---|---:|---:|---|
| DeepSeek T1 | +53.13 to +54.69 | +36.27 to +71.54 | passed |
| DeepSeek source | +57.81 to +59.38 | +39.09 to +78.10 | passed |
| Qwen T1 | 0.00 | −11.83 to +11.83 | not passed |
| Qwen source | +1.56 | −4.88 to +8.01 | descriptive only |

The DeepSeek pattern was bidirectional. With a voluntary low-variability history and forfeiture, 19 matched groups switched away from the higher-success option, none switched toward it, 12 were unchanged, and one was missing. For the high-variability history the corresponding counts were zero, 17, and 15. Under the nonconsequential threshold these net switches reduced to zero and two. The pattern is consistent with transfer that depends on the distribution of retained outcomes and on whether the history was chosen. It is not evidence of unique computation of variance: response heuristics, the framing of choice authority and other distribution statistics remain possible explanations.

Qwen did not replicate T1. An exploratory comparison instead found that, under forfeiture and voluntary low-variability history, Qwen chose the higher-success option in 39/64 prediction prompts but 1/64 delegated prompts. In 38 matched cases the response changed toward the higher expected retained amount, with no changes in the reverse direction. Across both voluntary histories, Qwen delegation matched the high-mean rule in 126/128 responses. In this experiment, that rule also coincides with several other distribution statistics; thus we cannot identify the decision criterion from this concordance alone.

**Figure 1 (to prepare).** Panel A: the two actual lottery versions and pre-/post-settlement dispersion rankings. Panel B: registered T1 and source contrast with missing-answer bounds and group-level conservative intervals for both configurations. Mark the stopped confirmatory sequence.

## Experiment 2: When does the role difference widen?

### Design and predictions

We hold the retained-amount variance of each option constant across four versions in each of 128 numeric groups. Two versions align the success-probability and expected-amount leaders, and two put them in conflict. For each version, the two voluntary history directions and the two role questions are crossed. In 32 groups matched assigned histories provide an additional control. Five- and six-outcome formats vary the relationship between high-outcome probability and dispersion.

Let W be the difference in the probability of choosing the higher-variance option between high- and low-variability histories. The role gap is W(prediction) minus W(delegation). T2 compares that gap in aligned versus conflicting versions. The hypothesis was a positive T2, not merely a role gap. A fixed scoring rule followed by a nonlinear choice function may yield different probability contrasts near the probability limits. Accordingly, the registered diagnostics use six candidate predictors and leave entire groups out for evaluation.

### Results (descriptive)

Each configuration had 3,008 original planned requests (2,048 voluntary initial responses, 512 assigned initial responses, 128 comprehension checks, and 320 repeats). DeepSeek had 2,914 valid original answers and Qwen had 3,003. Both passed all 128 comprehension checks. The registered DeepSeek voluntary missingness limit was 40/2,048; 75 were missing. The confirmatory sequence therefore did not begin, including Qwen's planned test. Twenty-four additional one-time attempts on unresolved DeepSeek requests are separate from the original missing positions and used only for sensitivity analysis.

| Configuration | Role gap, aligned | Role gap, conflict | T2 feasible range | 97.5% conservative interval |
|---|---:|---:|---:|---:|
| DeepSeek | +3.13 to +14.45 | −6.25 to +11.72 | −8.59 to +20.70 | −22.71 to +34.82 |
| Qwen | +42.19 to +43.36 | +48.44 to +49.22 | −7.03 to −5.08 | −20.07 to +7.96 |

All entries are percentage points. The preregistered positive direction was not supported. Qwen's gap was numerically smaller in aligned items, largely because W declined more for prediction than delegation. The conservative interval crosses zero, so the descriptive direction does not establish a reproducible reversed effect. The DeepSeek missing-data bounds do not determine the direction.

We also examined what the delegated selections matched. Qwen selected the higher unconditional expected amount in 502/510 valid aligned voluntary prompts and 462/512 conflict prompts (964/1,022 overall). In every aligned numeric cell, the success-conditioned expected-amount rule predicts the opposite choice to the unconditional rule; in every conflict cell, the success-probability rule predicts the opposite choice. Thus neither of those latter rules alone describes the high concordance, and the unconditional-mean rule itself has exceptions. These are rule concordances, not measured utilities.

On 123 complete Qwen groups, a model with shared role-dependent structure and distribution inputs had mean held-out log loss 0.3312, whereas allowing the historical influence to vary separately by role gave 0.3323; a more flexible account did not improve the predictive criterion. DeepSeek had only 70 complete groups and did not meet the prespecified eligibility threshold for these comparisons. Random assignment of otherwise identical histories also influenced prediction, weakening an exclusively preference-inference-based interpretation.

**Figure 2 (to prepare).** Display W by role and alignment and the registered T2 bounds; distinguish this second experiment visually as descriptive. Show the unconditional-mean concordance as a small separate panel, not as another confirmatory hypothesis test.

## General Discussion

The strongest evidence is the first experiment's model-specific, consequence-dependent transfer effect. DeepSeek's delegated decisions followed changes in the stability of retained outcomes when the history was voluntary, and this pattern was not replicated by Qwen. This result adds a representation manipulation and matched choice-origin control to the problem of surrogate choice. It does not support the claim that every LLM represents risk in the same way as a human.

Experiment 2 motivates a different question about predictive and delegated roles. Qwen often selected a higher expected amount when choosing for a beneficiary, even where prediction was responsive to history. But the specific hypothesis that the role difference would increase when the objective metrics aligned did not receive support. Moreover, the descriptive models do not identify separate internal weight systems. The evidence is compatible with role-triggered heuristics, contextual framing, or a nonlinear response to several fixed inputs; it does not show that the system first infers what a person wants and then knowingly overrides it.

The observed effects are limited to two service configurations, Chinese prompts, fictitious beneficiaries, particular lottery distributions and the independent-decision authorization used here. Comprehension checks are separate observations, not guarantees of the computations performed on every choice. We cannot evaluate accuracy against a real person's held-out behavior, the welfare consequences of the decisions, or the generality of the behavior across models and languages. The second experiment's missingness precludes confirmatory claims; selecting only complete cases would change the question and may introduce selection bias.

One useful follow-up is a counterbalanced within-menu test crossing scenario and wording while preserving the exact numerical alternatives. A post hoc subgroup in Experiment 2 differed markedly from others; scenario, phrasing and numeric group were not fully crossed. A subsequent design could separately vary the diagnostic value of nonbinding preference evidence and the presence of an explicit instruction for the present decision. Ellis and Huang (2026) motivate distinguishing the informativeness of choice samples from the number of those samples. Binding instructions should not be treated as merely stronger evidence of a preference: complying with a directive and inferring a person's likely behavior are different observable tasks. These are proposals for new data, not conclusions obtained in the present study.

## Declaration of Generative AI Use (working, incomplete)

Generative AI (ChatGPT) assisted with organization, literature finding and initial manuscript drafting. Exact version details and all additional tools and purposes used for experimental development, analysis and editing must be reconciled with the research log before submission. The manuscript authors must verify the evidence, citations and text; the two study configurations and their experimental use are described in the methodology.

## References

Batteux, E., Ferguson, E., & Tunney, R. J. (2020). Do we make decisions for other people based on our predictions of their preferences? Evidence from financial and medical scenarios involving risk. *Thinking & Reasoning, 26*(2), 188–217. https://doi.org/10.1080/13546783.2019.1592779

Ellis, K., & Huang, W. (2026). *Should I state or should I show? Aligning AI with human preferences* (arXiv:2603.29317v4) [Preprint]. https://arxiv.org/abs/2603.29317v4

Fulay, S., Zhu, J., & Bakker, M. A. (2026). From delegates to trustees: How optimizing for long-term interests shapes bias and alignment in LLMs. *Proceedings of the 19th Conference of the European Chapter of the Association for Computational Linguistics*, 5171–5194. https://doi.org/10.18653/v1/2026.eacl-long.239

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). *Can an LLM learn preferences from choice data?* (arXiv:2401.07345v3) [Preprint]. https://arxiv.org/abs/2401.07345v3

Sun, J., Shleifer, A., & Belinkov, Y. (2026). Do LLMs choose like humans? Using cognitive theory to evaluate LLM decision-making. *Findings of the Association for Computational Linguistics: EMNLP 2026*, 46552–46569. https://doi.org/10.18653/2026.findings-emnlp.2177

Tunney, R. J., & Ziegler, F. V. (2015). Toward a psychology of surrogate decision making. *Perspectives on Psychological Science, 10*(6). https://doi.org/10.1177/1745691615598508
