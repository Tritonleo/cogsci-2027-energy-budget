# 论文的贡献在哪里？

2026-12-16 · [新方案](protocol_v3_proposal.md) · [人类数据复核](../reports/forecast-v3/README.md) · [BibTeX](forecast_v3.bib)

**只做第二层的弱版本，我不建议投稿。** 如果发现仅为“换成新的模型也有风险偏差”“模型报得准却不跟随变化”或“三个模型中灵活曲线得分最好”，新意有限。计算层面的工作仍可很深入。可以问一个能被数据推翻的问题，模型能否把旧情境里各题相对平均的差异，迁移到有新平均水平的情境？当同一组数据从数表变成人类风险选择时，哪些信息的权重发生改变？

[CogSci 2027 征稿](https://cognitivesciencesociety.org/submissions/)明确涉及人类及其他智能系统的机制或表征，要求实质性连接认知理论，正文最多六页，参考文献不限页。单纯改善基准分数且缺少认知联系的工作可能超出范围。[2026 会议日程](https://cognitivesciencesociety.org/wp-content/uploads/2026/07/Podium-CogSci-2026-program-FINAL.pdf)的 P3-A-1 也直接讨论大模型风险偏好。两者只能说明相关性，无法保证录用。

## 上轮五篇文献在本设计里的位置

1. **方法论。** Hagendorff 等（2026），[Machine psychology for language models](https://doi.org/10.1126/sciadv.aec1912)，Science Advances。机器心理学允许在不同解释层次上检验假设。我们将“依赖哪些线索”与“神经实现相同”分开，先处理能改变结论的替代解释。
2. **最需要正面区分。** Sun、Shleifer 与 Belinkov（2026），[Do LLMs Choose Like Humans? Using Cognitive Theory to Evaluate LLM Decision-Making](https://aclanthology.org/2026.findings-emnlp.2177/)，Findings of EMNLP，`5.2 与图 2。他们用约 14 万次商品选择检验情境分类与价格、质量重加权。只有 26% 的模型与线索组合在两个特征上都符合相应方向。已经把“看起来像”推进到逐特征检验。照搬到赌博题只换模型不构成核心贡献。我们的对象是**对另一群人分布的预测**，独立操纵来源群体各题相对均值的差和目标整体水平，并用同数值、无风险语义的表格检验能否一般化。
3. **附加负担。** Hu 与 Frank（2024），[Auxiliary Task Demands Mask the Capabilities of Smaller Language Models](https://arxiv.org/abs/2404.02418)，COLM。改变提取答案的要求可以改变能力判断。启发我们分开读取一个格子、读取平均值、按明示算法计算及无规则提示的自然预测。这里不将检测失败解释成没有相应表征。
4. **经典实验和程序化题目。** Binz 与 Schulz（2023），[Using cognitive psychology to understand GPT-3](https://doi.org/10.1073/pnas.2218523120)，PNAS。对 GPT-3 做经典任务、变式和大规模风险选择，考察决策、搜索、推理与因果推断。我们继承受控变式并加入候选遗漏审计。他们主要考察系统自身如何选，我们考察在给定统计证据后如何推断他人。仅有这个角色改变也不够，Liu 等已经研究过预测。
5. **反例。** Shapira 等（2024），[Clever Hans or Neural Theory of Mind? Stress Testing Social Reasoning in Large Language Models](https://aclanthology.org/2024.eacl-long.138/)，EACL，六项任务。借鉴其反例逻辑，撤销单靠比较概率就能答对的 8 对题，改为保持均值与斜率却反转逐题差值。机制解释只推进到实际排除的对照范围。

## 哪些近邻已经占据了我们原想主张的贡献

|近邻与文献状态|已有工作|怎样避免重复|
|---|---|---|
|[Liu 等，ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/7cdb411d07bdf6cd43ddf1254fae98cd-Paper-Conference.pdf)，`3、附录 B|Choices13K 上预测个体、预测比例、模拟选择，比较提示与推理，并给 GPT-4-Turbo 输出拟合 18 个行为模型，发现有时忽略概率|三类输出和多拟合几个模型都已有先例。要测输入线索在互相冲突时如何改变预测|
|[Li 与 Ji，2026 预印本](https://arxiv.org/abs/2604.02458)，v3|用相同模拟回答评价统计逼真度和处理效应准确度。主研究覆盖 62 国、59,508 人、三种模型，另有两组跨国验证。两指标关联弱|均值与变化可分离已有直接先例。他们的处理效应比本项目的跨报价对比具有不同含义，不能将 G 或 C 写成单一概率干预效应|
|[Zhu、Yan 与 Griffiths，ICLR 2025](https://arxiv.org/abs/2405.19313)|研究算术任务的训练分布怎样产生与风险及跨期选择相近的预测|特定选择曲线可能来自普通计算。保留算术和数表对照|
|[Akata 等，2026 预印本](https://arxiv.org/abs/2602.11863)|以高斯过程和最近邻为基线，检验语言模型从给定样本学习函数|仅“根据四个点作数值预测”也有近邻。关键差异须来自风险语义与相同数字的配对干预|
|[Na 等，2026 预印本](https://arxiv.org/abs/2611.00661)|从既有人类实验建立行为画像，再到新参与者和新设计验证模拟|给几条先验行为再做留出也已有先例。我们明确拆出群体位置和逐题差异，比较它们的独立权重|
|[Fish、Sosa 与 Murthy，2026 预印本](https://arxiv.org/abs/2611.36627)|比较 54 个模型的问卷、彩票决策与人类书写的真实困境建议，考察风险偏好跨任务预测|不要从一类赌博任务宣称普遍风险偏好。模型自身建议与预测他人也要分开|

另有三条理论与数据依据。**Faro 与 Rottenstreich（2006）**，[Affect, Empathy, and Regressive Mispredictions of Others’ Preferences Under Risk](https://doi.org/10.1287/mnsc.1050.0490)，为人类预测他人风险偏好时出现压缩提供动机。风险中性不等于预测 50% 的人会冒险。**Wyszynski 与 Diederich（2022）**，[人类选择](https://doi.org/10.1371/journal.pone.0265822)只提供选择者基准，不能把这 27 人当预测者。**Lake 与 Baroni（2023）**，[Human-like systematic generalization through a meta-learning neural network](https://doi.org/10.1038/s41586-023-06668-3)研究已知组成成分的新组合。这里借用测试逻辑，不把四档迁移等同于其系统泛化任务。

## 能写成什么论文

- **最低价值的结果。** 均值误差改善但干预无响应。若读表也失败，先修测量。若读表正常且结果跨措辞重复，可以报告风险预测的局限。单凭一个模型的零效应不主张成篇。
- **有价值的反例。** 真实数据上有帮助，虚构表里也能跟随两类变化，但去掉风险语义仍保留同样的规律。这个解释可用于检验“观察到迁移就说明存在社会推理”的论证。要说等效仍需合理精度和事前界值。
- **更强的结果。** 读取和明示计算均正常，数表能同时迁移两种线索，风险预测选择性压缩逐题差异，整体平移仍保留。再看剩余方向是否符合真实人群、是否超过封顶预测。若仅出现普遍退化，语言负担仍足以解释。若想主张跨系统规律，在独立模型家族或新任务上原样复核主对比，避免挑中有利模型。
- **最容易被审稿人质疑的地方。** 四点可被简单基函数完全重写，文字与数表在内容量上仍有差别，人类没有完成同一预测任务。都写入局限。人类特异的机制需要更丰富且独立的人群基准。不能靠这个设计解决。

建议六页以一个问题贯穿。约一页介绍风险预测、线索结合与前人，一页给四点的不可识别性和人类留出，一页半说明干预和诊断，一页半放逐题和配对结果，末页讨论竞争解释与边界。若只有目前离线结果，暂不写作完成的实证论文。没有 SOTA 指标的价值体现为提出可被否决的规律、排除强对照、预测未见数据及公开可复核协议。

## 检索边界

截至 2026-12-16，定向查阅了 CogSci 征稿和会议日程、ACL Anthology、ICLR 论文、期刊原文与 arXiv，检索词包括 Choices13K、human risky choice prediction、treatment effects、LLM behavioral simulation、in-context function learning、cue integration、compositional generalization。重点核对任务、预测对象、对照与评价量。预印本另标，引用前再查最新版。此次未定位到完全同构的“同数字风险与数表 × 来源曲线正反 × 目标均值正反 × 真实人群留出”实验。检索非系统综述，不能当成首创证明。
