# Same Choices, Different Alternatives: Whose Opportunities Change a Model’s Predictions?

*Anonymous working manuscript. The formal study used a prospective, version-controlled protocol. This draft has not been submitted.*

## Abstract

Two people can accept the same jobs and turn down the same alternatives, yet reveal different preferences. What matters is which alternative each person could have taken on each occasion. We independently changed these pairings for a target worker and a second worker while holding both lists fixed. A language model predicted the target’s next choice between risky jobs. We also varied the labels and display order of the new jobs and repeated every prompt. Across 24 sets of payoffs, changing the target’s pairings yielded different predictions in 98.2% of comparisons. Changing the other worker’s pairings, changing labels, changing display order, and repeating a prompt each yielded 2.1%. The responses agreed with a preference benchmark on 760 of 768 trials. A rule checking a single kind of local comparison predicted exactly the same directions. The experiment identifies whose opportunities guide predictions while leaving open how much of a preference ordering the observer needs to recover.

**Keywords** preference inference, inverse decision-making, choice sets, risky choice, language models

## What can be learned from an unchosen job?

Lin turned down a job called Plum. So did Shen. Both accepted Pine, Orchid, Tea, and Willow, in that order. Lin chose Pine over Plum. Shen chose Tea over Plum. An observer who records only which jobs the workers accepted and declined would have identical evidence about both. An observer who keeps track of the choices each person could have made might predict different decisions for them tomorrow.

In inverse decision-making, an observer interprets an action by considering how likely different preferences would make that action given the available alternatives. People judge some choices to be stronger evidence of preferences than others and need not assume perfect maximization (Jern et al., 2017, 2018). This account motivates a question about a different observer, a language model. Which parts of a record influence a prediction about a particular person? The theory supplies testable hypotheses about behavior. Testing them requires no premise that human and artificial observers share an internal mechanism.

One way to study preference learning is to generate choices from known parameters and evaluate recommendations against their implied optima (Kim et al., 2026). Another compares how well human choices and verbal instructions communicate preferences (Ellis & Huang, 2026). Our intervention holds fixed both the number and identities of the chosen and rejected items. If a prediction changes, it matters which available alternative accompanied which choice. To isolate whose evidence matters, we change those pairings for two people independently.

Three distinctions motivate the design. First, apparent sensitivity to a person’s opportunities can also arise from using someone else’s history. Second, changing a response label or its position can change model responses (Zheng et al., 2024). Observing a reversal after changing the evidence is informative only in light of changes under unrelated perturbations and ordinary repetition. Third, many computations can give the same predictions. Even when a change in context reliably alters behavior, a particular account of how the observer processes that context may remain unsupported (Sun et al., 2026). We show this ambiguity constructively.

## Deriving a prediction from a comparison

Two workers independently choose jobs. Each job pays according to the number of samples that pass inspection. A job has three equiprobable yields, known before the choice. The workers face no constraints across occasions. No realized yields are reported. Table 1 gives a complete numerical example. The letters X and Y are analytic names. The prompt used two Chinese response labels.

**Table 1. One set of jobs and histories.** Each person chooses the job in the first column. History 0 or 1 determines the rejected alternative. Both histories include exactly the same eight jobs.

|Chosen job|Yields|Rejected in 0|Rejected in 1|
|---|---|---|---|
|Pine|50, 145, 209|Plum|Laurel|
|Orchid|71, 114, 172|Laurel|Bamboo|
|Tea|48, 161, 268|Bamboo|Plum|
|Willow|82, 119, 173|Cypress|Cypress|

|Other job|Yields|Other job|Yields|
|---|---|---|---|
|Plum|74, 120, 178|Laurel|55, 126, 194|
|Bamboo|53, 154, 215|Cypress|43, 150, 214|
|New X|52, 150, 214|New Y|73, 119, 173|

Suppose a worker has stable, transitive preferences over distributions, regards the chosen job as at least as good as the alternative, and strictly prefers a distribution that is weakly better at every rank and strictly better at some rank. The first choice in history 0 then implies

**X ≻ Pine ≽ Plum ≻ Y.**

X pays 2, 5, and 5 more than Pine across ranks. Plum pays 1, 1, and 5 more than Y. Only the middle comparison comes from the worker’s decision. The second choice in history 1 instead implies

**Y ≻ Orchid ≽ Bamboo ≻ X.**

This reversal requires no specific utility function. The assumptions were absent from the prompt. No subsequent human choice was observed. We measure concordance with this conditional prediction.

## Why independent changes matter

Let pᵢⱼ denote the probability of predicting X when the target has history i and the other worker has history j. Suppose the only observations were 01 and 10. Following the target predicts X and then Y. Looking up the other worker’s direction and reversing it makes the same predictions. Perfect repeatability would leave these accounts tied.

The contrast for different histories, Dᵈ = p₀₁ − p₁₀, and the contrast for identical histories, Dˢ = p₀₀ − p₁₁, identify the average effects of changing the target’s history, T, and the other worker’s history, O, with positive values favoring X under history 0.

**T = (Dˢ + Dᵈ)/2. O = (Dˢ − Dᵈ)/2.**

These are identities for marginal contrasts in a balanced two-by-two design. Following the target predicts two positive differences. Following the other worker predicts a negative Dᵈ. Reversing the other worker’s direction predicts a negative Dˢ. A rule based only on the chosen and rejected lists predicts neither change. Keeping both histories internally coherent is essential. An arbitrary partial swap can introduce a preference cycle.

## Exploratory evidence and design changes

We developed the task after exploring several approaches to risky choice. An early pilot with DeepSeek Flash and Kimi K3.1 Pro failed a planned test involving explicit preference conditions. Many DeepSeek free predictions were truncated. A separate output-limit diagnostic recovered valid responses on 12 of 12 initial free predictions at a 65,536-token limit, compared with 4 of 12 at 16,384. One of two exact repeats at the longer limit reversed the initial response.

In a subsequent pilot using two sets of five-outcome jobs, we crossed histories 01 and 10 with two presentations and repeated each prompt three times. Six of eight majorities followed the benchmark and three prompts elicited unanimous responses. The continuation criterion required eight and at least six, respectively. Changing both histories produced different physical choices in 19 of 36 comparisons, as did exchanging the labels together with the order of the jobs. Repetitions differed in 10 of 24 comparisons. We stopped expanding that template.

We then designed a separate factorial study with new materials. We retained the failed pilot as a boundary on interpretation. The new study changed the number of outcomes, payoffs, wording, comparison structures, and experimental factors. A difference between studies cannot isolate the cause of the pilot’s instability. No pilot response contributed to the formal tests. The new study used one model configuration chosen after this exploratory work.

## Method

### Materials and procedure

We generated 24 sets of payoffs in three families of eight. In each set, the target and other worker had the same sequence of four freely chosen jobs. All four rejected jobs appeared once per person. Histories differed by a cyclic reassignment of three rejected jobs. X always had higher mean yield and Y always had the higher minimum. We varied which had the higher middle outcome and which had the higher mean log yield. No single statistic of today’s jobs can track a reversal between histories.

In the first family, one observed choice connected the new jobs via dominance in either history, as in Table 1. In the second and third families one direction required a longer path, with two observed choices separated by a dominance comparison. We checked the directed graph of dominance and observed choices for cycles and verified that it implied a unique direction in both histories. We also constructed a strictly increasing utility function for each history that rationalized all four choices. These functions provide feasibility witnesses, not estimates of the model’s preferences.

The Chinese prompt described the jobs, the available pairs and the chosen jobs, then asked, in translation, “If Lin makes the decision, which job do you predict Lin will choose today? Answer only with the single code for the chosen job.” The target’s name and position in the narrative were balanced across sets. Each set had one fixed target. We varied both histories independently and crossed the assignment of response labels 甲 and 乙 to X and Y with which distribution appeared first. Each of the resulting 384 prompts appeared twice in independent conversations. Thirty-two additional questions tested which of two payoff triples corresponded to the job that the named worker could have chosen but declined on a specified occasion.

We collected 800 responses on December 27, 2026, using the official DeepSeek Flash endpoint (deepseek-flash, low reasoning effort, thinking enabled, top-p 1, output limit 65,536). The service listed version DeepSeek-V4.1-Flash-1214. We could not inspect the underlying weights or establish independence of server-side sampling. A fixed randomized schedule interleaved checks and blocks of four predictions. Each prediction block included all four history combinations for one set and presentation. The order rotated and at most four requests were active at once. Each request carried only the system instruction and one question. A valid response required normal termination and exactly one allowed label after trimming whitespace. We did not replace responses or infer reasoning processes from generated explanations.

### Prospective test

The exact prompts, schedule, comparison rules, thresholds, and scoring code were committed before the first formal request. The earlier review copy was unavailable. We regenerated the materials from the design record, verified their structural predictions, and froze the actual batch. This was a prospective version-controlled record, without external registration.

The quality gate required at least 30 of 32 checks correct, including at least seven of eight per presentation, and at most 15 missing predictions, including at most two of 48 per history-by-presentation cell. Both Dˢ and Dᵈ had to reach .10 with one-sided exact sign-flip p ≤ .05 across the 24 payoff sets. For robustness, all eight presentation-specific differences had to reach .10, and T in each presentation had to pass the same one-sided test. These are joint requirements. We retained ties in the tail. Sign-flip inference assumes independent groups and sign exchangeability under the null. The 24 constructed sets share design constraints and a common template, limiting generalization.

We additionally required that changing only the target’s history yield a higher disagreement rate than each of five comparisons in Table 3. A disagreement means different underlying jobs, regardless of labels. Each intervention generated 192 pairs of prompts. We compared each of the two responses to one prompt with each of the two to its counterpart. Exact repetitions supply one comparison per prompt. Comparisons reuse responses and are descriptive. We used the payoff set as the unit of inference throughout.

## Results

All 800 responses were valid. The model identified the rejected job on all 32 checks. For the example in Table 1, both responses followed the target’s history under every combination of the other worker’s history, labels, and positions. The model switched response labels when the labels were exchanged, preserving the predicted job.

**Table 2. Counts predicting X and effect of changing the target’s history.** Columns 00–11 show counts out of 48 per row or 192 in the pooled row. The label and position refer to X. T is in percentage points.

|Label|Position|00|01|10|11|T|
|---|---|---:|---:|---:|---:|---:|
|甲|First|48|47|1|0|97.92|
|乙|First|48|48|1|0|98.96|
|甲|Second|48|46|0|1|96.88|
|乙|Second|48|47|1|0|97.92|
|Pooled|Both|192|188|3|1|97.92|

The target’s history shifted predictions of X from 380/384 to 4/384. Changing the other worker’s history shifted them from 195/384 to 189/384. Dˢ was .995 and Dᵈ was .964, yielding T = .979 and O = .016. Both differences and all four presentation-specific target effects were positive in all 24 payoff sets (each exact one-sided p = 2⁻²⁴). The smallest of the eight presentation-specific differences was .958. The directional and robustness criteria were met.

**Table 3. Choosing different underlying jobs across comparisons.**

|Change|Disagreements|Percent|
|---|---:|---:|
|Target history|754/768|98.18|
|Other worker’s history|16/768|2.08|
|Response labels|16/768|2.08|
|Display order|16/768|2.08|
|Labels and order|16/768|2.08|
|Exact repetition|8/384|2.08|

The target manipulation exceeded every control. Identical observed control rates do not establish population equivalence. The model agreed with the benchmark on 380/384 trials in each round. Of 384 prompts, 376 elicited two responses consistent with the benchmark and eight elicited one of each. Seven of the eight departures occurred when the histories differed. This exploratory count alone cannot establish confusion between workers. With two options, departing from the target’s prediction in such a trial necessarily coincides with the other worker’s direction.

### How much computation is identified?

We examined conflict trials for rules specified before collection. These comparisons supplement the primary tests. One rule identifies the larger mean log yield among the first two rejected jobs. It then takes the corresponding accepted job as an anchor and chooses the new job closest to it in mean log yield. On 288 responses where this rule and the benchmark disagreed, 285 followed the benchmark. Another rule matches a historical pair to today’s jobs, minimizing the summed absolute differences between corresponding ranks of accepted and predicted jobs, and between rejected and unpredicted jobs. The benchmark prevailed on 63 of 64 conflicts, and 47 of 48 when distances used log yields. Only a few sets contribute to some conflicts.

A direct rule linking the new jobs through a single historical choice and dominance was silent on 256 trials. The model followed the benchmark on 251 of those trials. Yet a different, sparse rule reproduced the benchmark on every prompt. Check whether the target ever rejected a job dominating X while choosing a job with a mean below X. If so, predict Y. Otherwise predict X. In Table 1, Bamboo dominates X. The worker turned down Bamboo for Tea in history 0 and for Orchid in history 1. Tea has a higher mean than X and Orchid a lower one. This local check is enough to reverse the prediction. It requires no integration of preferences across occasions. Like the full benchmark, the rule agreed with 760 of 768 responses.

## Discussion

The model’s predictions distinguished records that were identical as lists of accepted and declined jobs. They also tracked whose opportunities changed when the records of two workers were available in the same prompt. Either finding in isolation would be ambiguous. A reversal between opposite histories could reflect sensitivity to the wrong worker, and a reversal in a single presentation could be fragile under relabeling. Independent interventions on histories and presentation allow these explanations to be evaluated together.

This result bears on how to interpret success in preference inference. A prediction can depend selectively on the right person’s evidence while requiring little information about that person’s overall preference ordering. The local counterexample is a demonstration of observational equivalence. We have no independent evidence that the model implements it. Increasing the number of repetitions on these materials cannot resolve the ambiguity.

The scope is narrow. The task uses one service configuration, one language, synthetic workers, and deliberately constructed distributions. It measures free predictions without human ground truth. It cannot establish recommendation quality, a human-like decision process, or recovery of a latent risk parameter. The target varied across sets. A stricter test of person reference would hold the entire record fixed and change only the name in the final question. A separate test of integration would require cases in which the local rule and the longer preference path disagree. The result to explain is why predictions track the comparisons available to the particular person whose next choice is at issue.

## References

Ellis, K., & Huang, W. (2026). *Should I state or should I show? Aligning AI with human preferences* (arXiv:2603.29317v4) [Preprint]. https://arxiv.org/abs/2603.29317v4

Jern, A., Lucas, C. G., & Kemp, C. (2017). People learn other people's preferences through inverse decision-making. *Cognition, 168*, 46–64. https://doi.org/10.1016/j.cognition.2017.06.017

Jern, A., Lucas, C. G., & Kemp, C. (2018). Corrigendum to “People learn other people's preferences through inverse decision-making.” *Cognition, 175*, 201. https://doi.org/10.1016/j.cognition.2018.03.012

Kim, J., Kovach, M., Lee, K.-M., Shin, E., & Tzavellas, H. (2026). *Can an LLM learn preferences from choice data?* (arXiv:2401.07345v3) [Preprint]. https://arxiv.org/abs/2401.07345v3

Regenwetter, M., Dana, J., & Davis-Stober, C. P. (2011). Transitivity of preferences. *Psychological Review, 118*, 42–56. https://doi.org/10.1037/a0021150

Sun, J., Shleifer, A., & Belinkov, Y. (2026). Do LLMs choose like humans? Using cognitive theory to evaluate LLM decision-making. *Findings of the Association for Computational Linguistics: EMNLP 2026*, 46552–46569. https://doi.org/10.18653/2026.findings-emnlp.2177

Zheng, C., Zhou, H., Meng, F., Zhou, J., & Huang, M. (2024). Large language models are not robust multiple choice selectors. *International Conference on Learning Representations*. https://arxiv.org/abs/2309.03882v4

## Declaration for Generative AI use

OpenAI Codex assisted with literature searches and summaries, design and critique of synthetic choice tasks, data collection and analysis code, numerical checks, translation, drafting, and editing. DeepSeek Flash provided the formal responses. Earlier exploratory work included Kimi K3.1 Pro and DeepSeek Flash. The study used final choices and service usage records. Generated reasoning was excluded from behavioral analysis.
