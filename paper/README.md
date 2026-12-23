# CogSci 2027 论文工作分支

2026-12-23。这里只写论文与文献笔记，不运行采集，不修改实验冻结材料，不自动合并 main 或实验成果 PR。

- [英文正文 v0.1](manuscript.md)：可编辑工作稿，非投稿版，尚未排版为六页。
- [既有研究定位](../experiments/risk-05/literature.md)：文献与两项实验的设计依据。
- 证据基线：[实验一正式报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1)（冻结标签）；[实验二报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/36c70c597bae3088555f96f0d91f2592d39553d5/reports/risk-05-e2/README.md)（固定提交，[PR #4](https://github.com/Tritonleo/cogsci-2027-energy-budget/pull/4) 尚未合并）。不复制原始回包和日志。
- 核心主张：实验一的确认性证据支持 DeepSeek 的结果表征与历史迁移规律，Qwen 未复现；实验二两家均是描述性数据，原预测不获支持，保留角色差距作为待验证线索，不宣称内在机制或稳定反向效应。

## 最新文献核对（2026-12-23）

1. Ellis & Huang (2026), [Should I State or Should I Show? Aligning AI with Human Preferences](https://arxiv.org/abs/2603.29317v4)，12 月 8 日修订预印本。用真实受试者的风险选择和自写指令比较代理预测表现。结果提示有诊断性的少量历史选择就可能提供不弱于文字指令的信息；不能把历史样本数量直接视为证据强度。我们的虚构人物实验不测真人预测准确率，独立贡献需来自同题预测/代选对照和结果表征操纵。若做实验三，把非约束性证据与本次明确指令拆开。
2. Sun, Shleifer & Belinkov (2026), [Do LLMs Choose Like Humans? Using Cognitive Theory to Evaluate LLM Decision-Making](https://aclanthology.org/2026.findings-emnlp.2177/)，Findings of EMNLP 2026。产品选择研究的情境变化能造成分类和选择变化，却没有可靠得到人类理论预测的属性注意权重重配。这加强了本研究不从行为交互直接推断认知机制的限制。

## 投稿要求和下一步

学会 [11 月 24 日公告镜像](https://objkt.com/social/cogscisociety.bsky.social/3n33b3r6tdk2x) 宣布截止日期为 2027-02-01；具体时刻与时区待当年官方投稿门户复核。[2027 LaTeX 模板（Overleaf 上的官方模板副本）](https://www.overleaf.com/latex/templates/cognitive-science-society-conference-submission-template-cogsci/sgsfpxypsqps) 要求初稿双盲，正文六页，参考文献与生成式 AI 使用声明不计入初稿正文页数。正式提交前核对官网完整规则。

- [ ] 作者确认主张、题目、文献与是否纳入实验二。
- [ ] 按冻结结果生成两张图，核对误差界和分子分母，检验译文与实际原题对应。
- [ ] 转入当年模板，检查版式、六页限制和匿名性（包括补充材料链接与 PDF 元数据）。
- [ ] 单独记录 AI 工具、版本（如可核实）与用途，完成声明。
- [ ] 投稿前由作者审阅并自行决定何时提交。公开 GitHub 分支不是匿名投稿附件，初稿 PDF 内不要放可识别作者的仓库链接。
