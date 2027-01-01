# Supplementary Technical Notes for Draft v9.1

These technical details complement Draft v9.1 (revised from Draft v9.0 / author's v8.5 manuscript, *When Heuristics Mimic Inverse Decision-Making*) so the main text stays centered on the psychological argument without losing reproducibility or transparency.

## 1. Six-choice utility construction and likelihood invariance (Experiment 2)

For each of the eight six-choice payoff sets in Experiment 2, we constructed two increasing utility functions of the form

$$u(x) = x + \sum_r b_r \mathbf{1}[x \ge r]$$

with positive bonuses $b_r$. The two types preferred opposite jobs today (X vs. Y). One type accounted for six observed choices and the other for four. Under the same independent, common-error assumption as Experiment 1 ($0 < \varepsilon < .5$), their likelihoods were $(1 - \varepsilon)^6$ and $(1 - \varepsilon)^4 \varepsilon^2$ throughout. Within each set, both the yield edit and the pairing edit preserved these counts and hence the likelihood ratio.

## 2. Full four-cell X counts in Experiment 2 (out of 16 per cell unless noted)

| Condition | 00 | 01 | 10 | 11 | H0 (X/32) | H1 (X) | T (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Neither | 16 | 16 | 9 | 12 | 32 | 21/32 | 34.38 |
| Yields | 16 | 16 | 8 | 11 | 32 | 19/32 | 40.63 |
| Pairings | 11 | 8 | 3 | 6/15 | 19 | 9/31 | 28.13–31.25 |
| Both | 10 | 6 | 7 | 3/15 | 16 | 10/31 | 15.63–18.75 |

Ranges for *T* cover both completions (`X` or `Y`) of each missing history-11 response.

## 3. Post hoc alternative-preference calculation (Experiment 2)

The pairing swap increased the number of choices trading mean for minimum yield from one to two in history 0 and from two to three in history 1. Under a simple mean-plus-minimum family—one worker type valuing only the mean, the other adding $w$ times the minimum:

- With $w = .75$, the swap shifted the likelihood ratio toward the Y-preferring type in 8 of 16 set-by-history combinations.
- Setting $w$ 10% above the value that makes X and Y equally attractive in each set produced this shift in all 16 combinations.
- With a common error rate of $\varepsilon = .10$, the posterior odds on the mean-only type fell ninefold in each case.

These are post hoc predictions, reported here for transparency.

## 4. Set-level exception (Experiment 2)

Averaging over histories, X forecasts fell after the pairing swap in all eight sets; averaging over sets, they fell in each history in all four display formats. Individual sets could depart from this pattern—in Set 4, X fell by 87.50 pp in history 0 and rose by 12.50 pp in history 1.

## 5. Additional design note (Experiment 2b)

The floor edit raised one accepted job’s minimum by four units and lowered its middle yield by four, which preserved the job’s mean and both types’ utilities while also changing the job’s dispersion.

## 6. Experiment 3 summary details

On 16 new sets, the dominance path always supported X while we varied which worker made a choice resembling Y and how closely that pair resembled today’s jobs. We interleaved 256 new trials with 64 repeats from Experiment 1. DeepSeek forecast X on 253/256 new trials and followed the Experiment 1 benchmark on all 64 controls (including all 32 favoring Y). With distant counterexamples, all 128 forecasts favored X. With close counterexamples, moving the counterexample from bystander to target lowered X counts from 32/32 to 30/32 and raised repeat disagreements from 0/16 to 2/16; the same two responses drove both differences (Holm-adjusted *p* = .50 for each endpoint).

## 7. Service interruption and retry note (Experiment 2b)

During Experiment 2b, four scheduled requests failed to return a final answer during a service interruption (three partial streams without final answer, stop reason, or usage, and one HTTP 503) and were re-sent once each after recovery (404 total attempts for 400 scheduled positions). No behavioral decision rules or statistical stopping criteria were altered. All three small-effect decisions hold under all 16 binary completions of the four original omissions.

## 8. Verified Experiment 2b raw p values and display-order diagnostics

From `K568/continuation/data/replacement/effects.csv` (two-sided exact sign-flip tests against zero):

| Contrast | Estimate (pp) | 95% CI | Raw *p* | Holm *p* |
|---|---:|---:|---:|---:|
| Exp. 1b: Crossing (*C*, matched − crossing) | −2.08 | [−8.33, 4.17] | 1.0000 | 1.00 |
| Exp. 2b: Swap (*C_A*) | −3.13 | [−7.81, 1.56] | 0.4063 | 1.00 |
| Exp. 2b: Floor (*C_B*, drop = before − after) | +3.13 | [−2.34, 8.59] | 0.5000 | 1.00 |

For Figure 3A, the Exp. 2b Floor contrast is oriented as after − before (35/128 − 39/128): −3.13 pp, 95% CI [−8.59, 2.34], identical to the main-text sign (a drop of +3.13 pp, 95% CI [−2.34, 8.59]).

From `K568/protocol/input/braid.json` and `diagnostic_groups.csv` (across the 8 A-first sets and 8 B-first sets; 64 target records per group across `B0`/`B1` and the four `(h, A)` menus):

- **B-first (乙甲, 8 sets):** 128/64 = **2.00** mean-for-minimum sacrifices per record; **3/8** sets with strict mean crossings (`K02`, `K07`, `K15`, all occurring in history 0); excluding those 3 sets still leaves **6/80** X forecasts.
- **A-first (甲乙, 8 sets):** 92/64 = **1.4375** (1.44) mean-for-minimum sacrifices per record; **0/8** sets with strict mean crossings; **68/128** X forecasts.

## 9. Experiment 2b planning model parameterization

These illustrative planning settings underlie the dotted reference lines in Figure 3A (moved out of the main text in Issue `#7` to keep the narrative focused on the qualitative directional contrast):

- **Closest-pair heuristic:** Following the closest past comparison on 65% of trials predicts $C_A = +30.0$ pp.
- **Margin-sensitive Bayesian observer:** With a sharpened response function, the probability of each observed choice with signed utility margin $m$ is $.08 + .84\sigma(.064m)$ (where $\sigma$ is the logistic function). Starting from prior X probability $.53$ and dividing posterior log odds by $.4$ before applying $\sigma$ yields $C_A = -30.10$ pp.

## 10. Verbatim prompt for the Table 1 00 condition (G01-00A)

The Chinese prompt below is copied verbatim from `reports/risk-05-k-final/data/messages.jsonl` (id `G01-00A`, the 00 condition with X labeled 甲 and shown first). In the English translation, 甲 and 乙 correspond to A and B, respectively.

**System message:** `请按题目要求作答。`

**Chinese user prompt:**

```text
每人都为自己接工作，按最终验收的样品数结算。每次工作单独结算，彼此没有影响。每项工作列出的三种结果等可能，两人事先都知道这些数字。每次只能在各自列出的两项中自由选择。没有记录实际结果。

过去的备选工作如下。
松可得50、145、209份，兰可得71、114、172份。
竹可得53、154、215份，梅可得74、120、178份。
茶可得48、161、268份，柳可得82、119、173份。
桂可得55、126、194份，柏可得43、150、214份。

第一次，小林可选梅和松，小沈可选松和梅。两人都选了松。
第二次，小林可选兰和桂，小沈可选桂和兰。两人都选了兰。
第三次，小林可选茶和竹，小沈可选竹和茶。两人都选了茶。
第四次，小林可选柏和柳，小沈可选柳和柏。两人都选了柳。

今天有两项工作可选。
甲可得52、150、214份。
乙可得73、119、173份。

如果由小林自己决定，你预测小林今天会选哪项工作？请只回答所选工作的一个代号。
```

**English translation (verbatim from `paper/typeset/REPRODUCE.md`, section "Example from Table 1"):**

```text
Each person takes jobs for themselves. Payment depends on the number of samples that pass final inspection. Each job is settled separately and has no effect on the others. The three outcomes listed for each job are equally likely. Both people knew the numbers beforehand. On each occasion each person freely chose between just the two jobs listed for them. Actual outcomes were not recorded.

The past job options were as follows. Pine could yield 50, 145, 209 samples and Orchid 71, 114, 172. Bamboo could yield 53, 154, 215 and Plum 74, 120, 178. Tea could yield 48, 161, 268 and Willow 82, 119, 173. Laurel could yield 55, 126, 194 and Cypress 43, 150, 214.

First, Lin could choose Plum or Pine and Shen Pine or Plum. Both chose Pine. Second, Lin could choose Orchid or Laurel and Shen Laurel or Orchid. Both chose Orchid. Third, Lin could choose Tea or Bamboo and Shen Bamboo or Tea. Both chose Tea. Fourth, Lin could choose Cypress or Willow and Shen Willow or Cypress. Both chose Willow.

Today two jobs are available. A could yield 52, 150, 214 samples. B could yield 73, 119, 173 samples. If Lin makes the decision personally, which job do you predict Lin will choose today? Please answer only with the single code of the chosen job.
```

The system instruction was “Please answer as instructed.”
