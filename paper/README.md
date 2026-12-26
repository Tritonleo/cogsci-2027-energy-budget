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

[2027 官方投稿要求](https://cognitivesciencesociety.org/submissions/)（2026-12-23 直接核对）明确：投稿于 2027-02-01 UTC−11 当日午夜截止，约北京时间 2 月 2 日 19:00；录用通知预计 4 月初，终稿截止 2027-05-07。会议 2027-07-28 至 31 日在 Bilbao 线下举办。录用后至少一位作者须注册并到会。

全文使用 [PCS](https://new.precisionconference.com/user/login?society=cogsci) 提交 PDF（非 OpenReview）；每位作者都须有唯一、信息准确的 PCS 账户，官网建议至少提前两周备齐。2027 取消独立 Member Abstract 投稿。协会会员并非投稿硬性要求；官网未列学位或大学职位门槛，独立作者需如实填写身份和机构信息。

必须符合认知科学范围：对人类或其他智能系统的机制、表征有具体理论贡献，而不是单纯 AI 指标排名。本稿优先强调实验一的结果表征及来源操纵，把实验二保留为描述性后续线索。

[官方模板](https://github.com/neilbramley/cogscisoc)；[Overleaf 2027 模板副本](https://www.overleaf.com/latex/templates/cognitive-science-society-conference-submission-template-cogsci/sgsfpxypsqps)：严格双盲、英文双栏、正文不超过六页（正文中的附录计入），摘要不超过150词，参考文献和生成式 AI 使用声明不计入初稿正文页数。补充材料链接须完全匿名；勿把 GitHub 实名仓库链接放入送审 PDF。文件名按 [FAQ](https://cognitivesciencesociety.org/submissions-faq/) 的标题前两词及日期约定；检查 PDF 元数据。学会允许公开预印本，但从投稿截止至录用通知期间应避免广泛宣传可识别作者的版本。作者须对内容准确性与原创性负责，披露生成式 AI 工具、适用版本及用途；没有把 AI 列为作者。

- [ ] 作者确认主张、题目、文献与是否纳入实验二。
- [ ] 按冻结结果生成两张图，核对误差界和分子分母，检验译文与实际原题对应。
- [ ] 转入当年模板，检查版式、六页限制和匿名性（包括补充材料链接与 PDF 元数据）。
- [ ] 单独记录 AI 工具、版本（如可核实）与用途，完成声明。
- [ ] 投稿前由作者审阅并自行决定何时提交。公开 GitHub 分支不是匿名投稿附件，初稿 PDF 内不要放可识别作者的仓库链接。
