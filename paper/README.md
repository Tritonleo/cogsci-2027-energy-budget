# 论文工作区　同样的选择，谁的机会改变了预测？

[英文稿](manuscript.md) · [中文主线](decision.md) · [正式实验报告](../reports/risk-05-k-final/RESULTS.md) · [逐题记录](../reports/risk-05-k-final/tables/questions_answers.csv)

2026-12-27。工作稿使用独立正式实验和旧试点的完整记录。旧 24 问未过门槛，正式实验通过两级判据。两批的多项差别不能用于识别某一项改动的效果。历史文本按当时相对路径理解，原版见标签 rp05-cogsci-menu-draft-v1，另保留[旧试点稿](archive/paired-menus-24-v0.2.md)和[初稿](archive/outcome-representation-v0.1.md)。当前没有新采集授权。

## 同题复核

[最新 Kimi 复核](../reports/risk-05-k-final-kimi/RESULTS.md) · [两家按组复核](../reports/risk-05-k-final-kimi/tables/group_comparison.csv) · [仅有首批时的稿件](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-cogsci-k-draft-v1/paper/manuscript.md)。首批结果之后决定做第二种配置，沿用相同材料，分开计分。稿中加入 [Rieskamp 2008](https://doi.org/10.1037/a0013646) 对变动的理论动机，仅用于区分总体规律与同题重复性。两家配置的差异不宜归因于内部算法。

在仓库根目录执行 `python3 -B experiments/risk-05/menu_c/kfinal_kimi/archive_kimi.py` 复核第二批费用及全部判据，再执行 `python3 -B experiments/risk-05/menu_c/kfinal_kimi/compare.py` 对照两家的题本、逐组效应和规则冲突。首批冻结材料不改，历史稿件不代表当前研究进度。

## 新稿可核查的依据

- [Jern 等 2017](https://doi.org/10.1016/j.cognition.2017.06.017)和[勘误](https://doi.org/10.1016/j.cognition.2018.03.012)提供逆向决策框架。沿用“行动相对哪些可选项提供证据”的问题，不援引未经勘误核实的拟合数字。Regenwetter、Dana 与 Davis-Stober 的[传递性综述](https://doi.org/10.1037/a0021150)说明判定随机选择违反某种偏好性质须格外谨慎。本文不据换答判定人的偏好不传递。
- [Kim 等](https://arxiv.org/abs/2401.07345v3)用设定偏好生成数据，[Ellis 与 Huang](https://arxiv.org/abs/2603.29317v4)比较真人选择与文字指示。这两篇属于预印本。[Sun 等](https://aclanthology.org/2026.findings-emnlp.2177/)区分情境变化与特定注意机制。[Zheng 等](https://arxiv.org/abs/2309.03882v4)讨论选择题代号偏差。相关研究摘要于 2026-12-27 复核。更早的[文献记录](../docs/risk05-evidence-literature.md)保留核对范围。
- [旧 64 问](../reports/risk-05-k-v5-pilot/README.md)与[上限诊断 36 问](../reports/risk-05-k-limit/README.md)分别报告。另有[旧 24 问](../reports/risk-05-k-menu-24/results/README.md)未过预设门槛。首批正式 800 问只测官方 DeepSeek Flash，随后另行冻结国内官方 Kimi K3.1 Pro 的同题复核。版本是采集时的服务别名，不能推定权重始终不变。
- 在仓库根目录执行 `python3 -B paper/check_design.py`，不需要凭据。验证两人的反向预测、只读前两次的反例、部分交换产生的偏好循环、整套记录独立交叉的相容性和两个差值恒等式。这些分析针对旧 24 问。新四格实验以单独冻结的材料及判据为准。

## 提交前必须办的事

按 [CogSci 2027 官方投稿要求](https://cognitivesciencesociety.org/submissions/)（2026-12-26 核对），全文走 PCS，英文双栏，正文至多六页，双盲，参考文献与生成式 AI 声明另计。2027-02-01 UTC−11 当日午夜截止。内部以北京时间 1 月 31 日完成上传为目标。当前文稿尚未用官方模板排版，未投稿。公开项目仓库不可作为盲审附件链接。

- [ ] 由作者逐条复核引用、算例、翻译和所有分母，确认对研究范围调整、早期失败和服务配置的披露。
- [ ] 用[官方模板](https://github.com/neilbramley/cogscisoc)实排六页并校验匿名正文、补充文件、PDF 元数据和文件名。核对 PCS 账号及作者顺序。
- [ ] 核对生成式 AI 声明，补入可核实的工具版本、实际用途和人工复核过程。不虚构已完成的作者核验。
- [ ] 分离匿名复现包与公开仓库，不发布服务标识、原始流、私人账本或凭据。

## 离线复现方式

运行 `python3 -B experiments/risk-05/menu_c/kfinal/crosscheck.py --complete` 和 `python3 -B experiments/risk-05/menu_c/kfinal/verify_report.py` 复核正式实验。完整方法见[复现说明](../reports/risk-05-k-final/tables/README.md)。在完整仓库运行 `python3 -B paper/replay.py` 可独立检查旧试点数字。该脚本直接按每题三次中选择某一实际分布的次数重算差异，不导入原模型采集脚本。运行 `python3 -B paper/operating_characteristics.py` 只计算设计阶段四格方案的理想化情形，不产生模型回答。

正式数据的最小独立复核使用同层次目录下的 `experiments/risk-05/menu_c/kfinal/crosscheck.py`、`reports/risk-05-k-final/data/` 和 `reports/risk-05-k-final/records/` 中的 JSON、JSONL 及 CSV。运行 crosscheck.py 加 --complete 复核。请勿在盲审包带入采集脚本、Git 元数据、公开项目地址或私有原始回包。旧试点另需以下资料，仍需检查材料的可检索性和附件元数据。

- `paper/check_design.py`、`paper/replay.py`
- `reports/risk-05-k-v5-pilot/data/items.csv`、`reports/risk-05-k-limit/data/items.csv`
- `reports/risk-05-k-menu-24/data/messages.jsonl`、`reports/risk-05-k-menu-24/data/predictions.csv`
- `reports/risk-05-k-menu-24/results/items.csv`、`reports/risk-05-k-menu-24/results/summary.json`
