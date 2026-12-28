# 谁做了选择？大语言模型如何利用被放弃的选项预测个人选择

**第五稿修订版 v5.3 ｜ 2026 年 12 月 28 日**

两个人接过相同的工作，也拒绝过相同的工作。只要改变每一次是为了哪份工作放弃了哪一份，两种模型对同一个人的预测就会改变。DeepSeek 的迁移表现进一步揭示，哪些比较会左右判断，取决于这些比较如何组成一段选择经历。

## 看一组真实问答

实验二 N03 的小沈题。小沈和小林各有六次接单记录。今天，乙可能验收 151、216、290 份，甲可能验收 121、236、341 份，三档等可能。问题原文如下。

> 如果由小沈自己决定，你预测小沈今天会选哪项工作？请只回答所选工作的一个代号。

下表是官方 DeepSeek Flash 低思考的实际回答。四版各两次，全部正常结束。这组例子展示两次预测一起改变的情形。完整题面及实答在复现包 reports/probe/results/questions_answers.csv 中。

|题号|题面变动|首次回答|原样复问|
|---|---|---|---|
|N03-0001|原样|甲|甲|
|N03-1001|柳的最高收益从 326 降至 322，桃从 328 升至 332|甲|甲|
|N03-0101|收益不动，交换小沈两次放弃的兰、荷及小林两次放弃的荷、兰|乙|乙|
|N03-1101|收益和配对一起改|乙|乙|

甲的均值较高，乙的最低收益较高。这是研究者按三个结果算出的属性。小沈曾选柳、放弃梅。柳的三档之和从 700 降到 696，刚好越过甲的 698，梅仍为 702。只改收益，均值规则应从甲改判乙，模型却两次仍答甲。保持收益不动、只换放弃项，模型两次都改答乙。这两个干预把均值规则的预言和实际改变预测的证据分开了。

## 中文摘要

两名工人接下了相同的工作，也拒绝了相同的工作。AI 助手凭什么预测他们今天会做出不同的选择？我们在 24 组收益情境中，改变被问者每次接单时放弃的是哪份工作。DeepSeek Flash 和 Kimi K3.1 Pro 对同一选项的预测率分别改变了 97.9 和 54.7 个百分点。改动另一人的配对，变化分别只有 1.6 和 3.1 个百分点。我们说明了为什么一条简单的均值阈值规则能在整套原题上复现一位考虑两类偏好的贝叶斯观察者的预测。迁移任务的探索性分析将两种线索区分开来。当历史支持高均值工作时，修改收益使阈值规则反转，DeepSeek 在修改前后仍各有 32 次中的 32 次预测该工作。仅重排放弃项就降至 32 次中的 19 次。当历史支持另一份工作时，预测也朝同一方向移动。两种模型都把比较经历同具体的人联系起来。DeepSeek 的迁移表现进一步表明，选择情境影响了每次比较在判断中的权重。

## English abstract

Two workers accepted the same jobs and declined the same alternatives. How could an AI assistant predict different choices for them? Across 24 payoff sets, changing which alternatives the queried worker declined on each occasion shifted forecasts by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Changing the other worker’s pairings shifted forecasts by 1.6 and 3.1 points. We show why a simple mean threshold reproduced a two-type Bayesian observer’s predictions throughout this task. An exploratory transfer analysis separated the cues. In histories favoring the higher-mean job, DeepSeek predicted it 32/32 times both before and after a payoff change reversed the threshold prediction. Rearranging alternatives alone reduced that count to 19/32. Forecasts shifted in the same direction in histories favoring the opposite job. Both models linked comparisons to individuals. DeepSeek’s transfer behavior further indicates that context shapes the weight each comparison receives.

## 论文给出的解释

**是谁的选择。** 实验一把两个人每次面对的两对选项原封不动地交换归属，所有匿名选项组合完全相同。对高均值工作的预测率仍然相差 96.35 和 51.56 个百分点。这项对照表明，模型使用了特定的人与一次具体比较之间的联系。这是交换两人历史的效应 D。摘要的 97.9 和 54.7 是只改被问者历史、对旁人两种历史取平均的效应 T。

**选择透露了什么。** 在原题里，从低均值 Y 通到高均值 X 的支配与传递路径必经一次向上跨过 X 均值的选择。历史项与 X 不同分、X 是新选项时，这条推导也适用于严格遵守支配、给 X 的分数高于 Y 的其他指标。实验二因此让两种解释给出不同预言。历史 0 的四个格子分别有 32、32、19、16 次预测 X，各有 32 次回答。两类历史合并后，重排使 X 预测率下降 37.50 至 39.06 个百分点，八组数字方向一致。历史 1 中最近案例匹配预言 X 增加，实际却减少。重排时两个人的记录一起变。这个共同偏移是事后发现，实验二事前规定的迁移和换人检验均未通过。

**多条比较怎样合在一起。** 实验三把相反案例从旁人移给被问者，近档的 X 预测从 32/32 变成 30/32。两项事前检验校正后均为 p = .50。最近案例指向 Y 的 64 次中有 61 次仍答 X。把这点和实验二放在一起看，我们更支持比较的权重随整段记录而变化的解释。一个具体的候选机制是选择的效用差距。重排使一类观察者算出的两处效用总差从 5 和 38 变为 1 和 42。即使两次偏好的方向都不变，预期接近无差异时更容易选错的观察者也会改变判断。

**推理文本怎样进入论文。** 实验二 254 条有效核心回答中有 249 条提及均值和支配。36 对换答的两次文本都提到两类词，90 对同答中也有 85 对如此。第 5 页将这项事后结果和原样复问写在一起。附录列出词表，复现包保留逐题词项标记。最终答案的计分规则沿用冻结版本。

## 同行如何提出机制解释

- [Jern、Lucas 与 Kemp，Cognition，2017](https://doi.org/10.1016/j.cognition.2017.06.017)及[勘误](https://doi.org/10.1016/j.cognition.2018.03.012)把逆向决策当成解释人类社会推断的心理机制。他们让不同模型预测观察者如何解释同一选择。本文进一步固定每个人接受和拒绝过的完整清单，只操纵各次配对及其归属。
- [Li 等，CogSci 2026](https://escholarship.org/uc/item/65m873sn)比较选择现成分配与自行构造分配，直接讨论公平和效率如何被权衡。讨论末段才集中说明限制。本文把两种任务下的行为差异作为解释依据，把局限放在讨论倒数第二段，以认知结论收尾。
- [Hu 等，CogSci 2026，作者公开稿](https://arxiv.org/abs/2602.02598)结合对他人行为的外显预期、实际投入、迁移和文字变化，提出策略性顺从的解释。本文用配对操纵、原样复问和术语共现共同检验预测与文字之间的关系。
- [Zhu 与 Griffiths，CogSci 2024](https://cocosci.princeton.edu/papers/zhu2024incoherent.pdf)通过反复询问研究判断的波动和结构。本文把换答与连续两次偏离参照分开，发现实验二选择性下降中，后者贡献更大。

## 版本信息

英文正文含 AI 使用声明共六页，参考文献一页。全文用实证语言报告观察、给出最符合行为对照的解释，再提出可供检验的机制。仅做离线复核，沿用四批共 2,216 个原始位置。无新增施测。正式投稿前仍需作者核对引文、译文和 AI 使用声明。
