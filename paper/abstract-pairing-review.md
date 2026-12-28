# 选择相同，预测为何不同？大语言模型如何利用一个人放弃过的选项

**Whose Choice Was It? How Large Language Models Use Forgone Alternatives to Predict Individual Choices**

## 中文摘要

两个人依次接下相同的工作，放弃过的工作清单也完全一样。仅仅改变他们在哪一次放弃了哪项工作，就能改变大语言模型对其下一次选择的预测。借鉴人类偏好推断研究，我们在 24 组收益分布中分别改变两人每次面对的备选工作。只改变被预测者的配对，DeepSeek Flash 和 Kimi K3.1 Pro 预测其选择高均值工作的比例分别下降 97.9 和 54.7 个百分点。只改变旁人的配对，降幅仅为 1.6 和 3.1 个百分点。我们证明，在全部原题上，一条均值阈值规则与一个偏好推断模型给出相同预测。在能区分这两种解释的新题上，DeepSeek 对被预测者记录的选择性减弱。探索性分析发现，重排备选项后，即使两类历史支持相反选择，预测仍一致向保底更高的工作偏移。合并两类历史，考虑两条缺失回答的所有可能取值，增幅为 37.5 至 39.1 个百分点。后续实验中，改变相反先例的归属未产生可靠影响。可见，两家模型都利用了两份清单无法保留的信息——谁在做出某次选择时放弃了什么。

## English abstract

Large language models forecast different choices for people who took the same jobs and declined the same alternatives. What mattered was which job each person declined on each occasion. Drawing on human preference inference research, we varied each worker’s pairings independently across 24 payoff sets. Rearranging the target’s alternatives reduced forecasts of the higher-mean job by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Rearranging the other worker’s alternatives reduced them by 1.6 and 3.1 points. We show that a mean threshold reproduces a preference model’s predictions on every original item. DeepSeek’s selectivity weakened when these accounts diverged. Exploratory analyses showed that rearranging alternatives shifted forecasts toward the higher minimum in both histories (37.5–39.1 points pooled across all missing-response assignments). Reassigning a counterexample had no reliable effect in a follow-up. Both models used information lost in separate lists of accepted and declined jobs.

## 本稿的论证顺序

1. **选择机会的归属。** 在动作、收益、拒绝清单固定时，分别改变两人的选择配对。原题证明了预测对被问者记录有选择性。模型没有见过真人后续选择，指标是预测变化。
2. **能否辨别所用证据。** 在原题的严格条件下，任何支持低均值方案的传递路径必有一次向上穿过高均值方案的均值。另一方向在原题上也没有误触发。对给定偏好类型、先验与相同失误假设，给阈值规则相应的翻转率能再现同一预测分布。这个结论针对两种解释的可区分性。
3. **能否迁移。** 用实验二把原先同向的线索拆开。选择性、换人检验未过。两种历史的同向下降是事后发现，重排在两类固定效用与独立同错误率下维持似然比。实验三两项归属检验未过，原样复问变化与方向变化分列。
4. **结论。** 模型的预测能区分同一行动背后的不同机会。要检验这种敏感性能否支撑跨情境偏好预测，关键在于让候选解释在新题上给出不同预言。

本页为供审阅的摘要。只包含已经取得的证据。本轮拟议的同批复现尚未实施，正文与原冻结判据未变。
