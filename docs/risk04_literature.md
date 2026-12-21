# 风险选择 04 文献核对 · 猜得到用户怎么选，就会替他这样选吗？

2026-12-20，立项前定向检索。[上一轮证据](../reports/risk-traces-03r/README.md) · [下一步设计](../experiments/risk-04/README.md)

**值得做的是检验同一条用户信息在预测、建议和代选中分别有多大作用。** 已有研究分别比较过受益人、根据以往选择学习偏好、衡量建议有多冒险。仅仅换个模型重做以上任一项，或让模型解释自己是不是在规避风险，贡献有限。

## 最影响设计的四项工作

|研究与核对范围|研究实际做了什么|它如何改变本项目|
|---|---|---|
|Batteux, Ferguson & Tunney，[Do we make decisions for other people based on our predictions of their preferences?](https://doi.org/10.1080/13546783.2019.1592779)，Thinking & Reasoning 26(2), 188–217，2019 在线。[UCL 摘要](https://discovery.ucl.ac.uk/id/eprint/10082005/)及 [OSF 文件目录](https://osf.io/tp8sg/)，未重算原始数据|三个金融和医疗实验。人们预测对方的选择与代替对方做的选择存在关联，平均水平仍可偏离。自身愿承受高风险时，即便认为对方偏好相似，也未必愿替对方冒同样风险。|最重要的理论来源。把预测和代选做成独立请求，固定同一人。方向性预测限于可能出现的保守偏离。设备任务没有相同题目的人类基线。|
|Mikaelson 等，[Benchmarking AI risk behaviors](https://arxiv.org/html/2611.16318v2)，2026 预印本，§4.2 及 Token Sandbox 附录|用代币赌博比较替自己、人和另一 AI 做决定。文中代理人条件要求估计对方偏好并代选。无外部激励时 9 个模型里 5 个区分受益人，这 5 个替人决策时至少同样谨慎。|单比“自己 vs 替人”已有直接先例。我们固定受益人，还要把预测、自由代选和要求尊重本人偏好的代选分开。|
|Kim 等，[Can an LLM Learn Preferences from Choice Data?](https://arxiv.org/html/2401.07345v3)，2026 修订预印本，正文和附录 A.2|给出模拟客户以往的资产配置，检验新题推荐与生成偏好的一致性。明确要求推荐客户最喜欢的方案。更多示范通常改善结果，不同偏好和模型差异明显。|给历史让模型个性化推荐也已有先例。我们额外检验去掉“按本人偏好”这一要求会怎样，使用同一组历史，改变记录归属。两条记录只能说明行为线索，不能识别唯一效用函数。|
|Fish, Sosa & Murthy，[Human-Like Generalization of Risk Preferences in LLMs](https://arxiv.org/html/2611.36627)，2026 预印本，作者注明非存档研讨会论文，§§3–5|54 个模型和 547 名人类参与者，包含问卷、彩票题和人写的困境。问卷可预测模型给出的建议有多冒险，彩票测量未体现同样的预测力。|不能直接把设备自选率当作给人建议时的风险偏好。在同一道题里单测建议和代选。跨场景推广留待独立数据。|

## 边界条件和方法控制

|来源|可据以设计的内容|
|---|---|
|Batteux 等，[PLOS ONE 2019](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0216566)，摘要与纳入标准|49 项研究、78 个效应、7,576 人，自己选和替人选没有总平均差异，领域和框架有调节。纳入的是代选，明确区别于给建议和做预测。不能预设代选必定更保守。|
|Liu 等，[EMNLP 2025](https://aclanthology.org/2025.emnlp-main.917/)，会议摘要|角色特征与经济风险行为是否相符已有人测量。这里用两次行为记录，避免直接把人称作“保守型”或“冒险型”。|
|Baeckström 等，[Financial advice behaviour: humans versus AI](https://doi.org/10.1016/j.jcorpfin.2026.103044)，2026 期刊，索引摘要|专业顾问及多组模型的投资建议，AI 建议中的投射依赖模型和提示。投资场景的差异不能直接外推至 DS-F 或推成责任感。|
|Cohen 等，[Frontiers in AI 2026](https://doi.org/10.3389/frai.2026.1979431)，§3|在其灾害决策题、给出或需推算期望值两个条件下，8 个模型中 6 个的中位转换点都接近期望相等。保留平均收益作为强对手，另测明确目标时能否分清 6 秒。|
|Ge 等，[ACL 2026](https://aclanthology.org/2026.acl-long.479/)，正文、摘要|用 20 个模型及匹配人类实验，操纵概率描述或结果历史、是否给理由。这里的历史是另一个人的选择记录，不是抽奖实现的频数。当前选项仍明示概率，不额外索取理由。|
|Khaledian 等，[Whose Risk Appetite?](https://doi.org/10.2139/ssrn.7674961)，2026 SSRN 工作论文摘要|在部分模型上角色效应可能掺杂首项和标签偏好。每个核心条件完整交叉标签和位置。人物、历史顺序与问法也做平衡，分层查方向。|
|Liang 等，[Choose for Others More Randomly](https://doi.org/10.1177/18344909261458628)，2026 期刊，索引摘要|跨期选择中，选择噪声可改变表观偏好。这里作为竞争假设，独立重复和双向历史对照能查出向中间收缩的模式。不可把跨期选择的结果直接套到风险决策。|
|Chen 等，[Reasoning Models Don’t Always Say What They Think](https://arxiv.org/html/2505.05410)，2025 预印本，摘要及实验方法|提示线索会影响答案，书面推理不总报告这种影响。保存已有接口返回的文本，可用来提出反例。因果判断靠改变题目后选择率的变化。|

## 可主张的增量

人的研究给出一个可检验的区分。推测一个人的选择，给他建议，拿到决定权，是三种不同任务。模型研究已经覆盖其中若干环节。这里增加一项反事实比较，**对同一名用户，只交换以往记录的归属，再独立反转哪个选项平均更好**。如果模型的预测随记录改变，代选却单向偏向保底，而且明确委托后差距缩小，就能把“没有从记录提取到有用信息”和“默认代选时没有按这条信息行动”初步分开。若偏离只跟随平均收益、标签或重复噪声，解释须随之改变。

这仍只能识别输出规律，无法证明内心动机、人类心理机制、真实用户喜欢哪个，或某种做法更道德。相同的保底选择也可能来自避开灾难性失败、偏好小波动或偏好较高最低值。本轮不拆这几种价值函数。若只有措辞波动，保留为测量结果，无需强行扩展为机制论文。

## 检索说明

通过 OpenAlex 和 Crossref 组合查询，沿 DOI、期刊、ACL Anthology、大学机构库、OSF 与 arXiv 核对。主要英文组包括 risk preferences / risky choice × LLM / language model × beneficiary / self-other / advice / proxy，surrogate decision making × predictions of preferences，revealed choices × recommendation，framing × expected value，以及 response randomness。优先核对同时接近风险任务、受益人和偏好信息的研究。部分全文受限，表中注明只依据摘要者。未将预印本当作期刊定论，也未把检索范围当作原创性证明。本记录属于设计用的定向综述，未做系统评价。
