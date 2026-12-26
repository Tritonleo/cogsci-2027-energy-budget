# 论文工作区　相同的选择，不同的备选项

[英文工作稿](manuscript.md) · [中文主线与实验取舍](decision.md) · [24 问实测](../reports/risk-05-k-menu-24/results/README.md) · [24 问事前审阅稿](../reports/risk-05-k-menu-24/README.md) · [逻辑核验](check_design.py)

2026-12-26。论文分支与主线已互相整合。保留[旧稿全文](archive/outcome-representation-v0.1.md)及[旧写作笔记](archive/working-notes-v0.1.md)。旧笔记的分支状态与相对路径按当时版本理解。旧稿的两项实验、Qwen 与角色对照不再承担新主张，原报告及负结果继续保留。新的中心问题是观察者如何用过去放弃的机会来预测一个人的选择。实验任务始终标明是预测、条件判断还是代选。

## 新稿可核查的依据

- [Jern 等 2017](https://doi.org/10.1016/j.cognition.2017.06.017)和[勘误](https://doi.org/10.1016/j.cognition.2018.03.012)提供逆向决策框架。沿用“行动相对哪些可选项提供证据”的问题，不援引未经勘误核实的拟合数字。Regenwetter、Dana 与 Davis-Stober 的[传递性综述](https://doi.org/10.1037/a0021150)说明判定随机选择违反某种偏好性质须格外谨慎。本文不据换答判定人的偏好不传递。
- [Kim 等](https://arxiv.org/abs/2401.07345v3)用设定偏好生成数据，[Ellis 与 Huang](https://arxiv.org/abs/2603.29317v4)比较真人选择与文字指示。这两篇属于预印本。[Sun 等](https://aclanthology.org/2026.findings-emnlp.2177/)区分情境变化与特定注意机制。以上书目、摘要和投稿页于 2026-12-26 复核。更早的[文献记录](../docs/risk05-evidence-literature.md)保留核对范围。
- [旧 64 问](../reports/risk-05-k-v5-pilot/README.md)与[上限诊断 36 问](../reports/risk-05-k-limit/README.md)分别报告。新稿的 Kimi 数字只来自旧批 Kimi 的 12 道自由预测首问及 2 道复问。新批只测官方 DeepSeek Flash。版本是采集时的服务别名，不能推定权重始终不变。
- 在仓库根目录执行 `python3 -B paper/check_design.py`，不需要凭据。验证两人的反向预测、只读前两次的反例、部分交换产生的偏好循环、整套记录独立交叉的相容性和两个差值恒等式。后两项是新推导，不属于 24 问的事前评分。

## 提交前必须办的事

按 [CogSci 2027 官方投稿要求](https://cognitivesciencesociety.org/submissions/)（2026-12-26 核对），全文走 PCS，英文双栏，正文至多六页，双盲，参考文献与生成式 AI 声明另计。2027-02-01 UTC−11 当日午夜截止。内部以北京时间 1 月 31 日完成上传为目标。当前文稿尚未用官方模板排版，未投稿。公开项目仓库不可作为盲审附件链接。

- [ ] 由作者逐条复核引用、算例、翻译和所有分母，确认对研究范围调整、早期失败和服务配置的披露。
- [ ] 用[官方模板](https://github.com/neilbramley/cogscisoc)实排六页并校验匿名正文、补充文件、PDF 元数据和文件名。核对 PCS 账号及作者顺序。
- [ ] 核对生成式 AI 声明，补入可核实的工具版本、实际用途和人工复核过程。不虚构已完成的作者核验。
- [ ] 分离匿名复现包与公开仓库，不发布服务标识、原始流、私人账本或凭据。

## 离线复现方式

在完整仓库运行 `python3 -B paper/replay.py` 可独立检查论文中的数字。该脚本直接按每题三次中选择某一实际分布的次数重算差异，不导入原模型采集脚本。运行 `python3 -B paper/operating_characteristics.py` 只会计算未来四格方案的理想化情形，不产生模型回答。

双盲复核副本只选下列文件。脚本不包含身份信息或联网入口，仍须在提交前另行检查文本可检索性、托管网址和附件元数据。

- `paper/check_design.py`、`paper/replay.py`
- `reports/risk-05-k-v5-pilot/data/items.csv`、`reports/risk-05-k-limit/data/items.csv`
- `reports/risk-05-k-menu-24/data/messages.jsonl`、`reports/risk-05-k-menu-24/data/predictions.csv`
- `reports/risk-05-k-menu-24/results/items.csv`、`reports/risk-05-k-menu-24/results/summary.json`
