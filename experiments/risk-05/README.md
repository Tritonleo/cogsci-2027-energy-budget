# 研究 05｜模型预测一个人会怎么选，替他做决定时还会照着选吗？

**正式研究设计 v0.2 · 私有草案 · 尚未登记或采集。** 以 [04F 的结果](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04f-report/reports/risk-04f/README.md)提出两个可分别检验的问题。两者均不预设模型具有人的心理机制。

- [当前的第一次正式实验设计](experiment1.md) · [独立排程和评分](experiment1.py)。每模型 672 条，独立于实验二执行。
- **先看[两对完整题目](examples.md)**。改变成功后拿到多少，让“更容易成功”和“拿到的成果更稳”分开。再把波动固定，改变成功率和平均量能否同时提高。
- [相近研究和认知科学依据](literature.md)说明人类代理决策、偏好学习和模型委托研究已做过什么。
- [可登记的方案](preregistration.md)列出假设、计算、反例、缺失、误差控制和停止规则。
- [模型、功效和预算](budget.md)推荐 DS Flash 与通义千问 3.7 Flash 日期版，每模型 3,072 条，合计基准约 66.45 元。后续建议硬上限 100 元，未获本轮调用授权。

实验一在作废条件下预期出现相反方向的选择变化。先前求稳的人随最终更稳定的一方走，先前冒险的人反向。实验二预期当成功率和平均量都支持一方时，模型替人做决定对过去行为的依赖会比预测本人时减弱更多。固定权重的简单模型也可能产生同样的差距，所以预设了单独的预测比较。

## 审阅和离线复核

[数字组](menus.jsonl) · [逐条候选提示](draft.jsonl) · [采集前核对值](manifest.sha256)。清单较大，建议下载后逐行阅读。每一行均有题号、系统和用户文本。检查题的 correct 字段只供判分。没有采集器，所有脚本只做本地运算。

在仓库根目录下，使用 Python 3、NumPy 和 SciPy 运行。重建仅改写本目录的候选输入，若只核验已有输入可跳过第一行 Python 命令。

```bash
cd experiments/risk-05
python stimuli.py
python verify.py
python experiment1.py
python -m unittest test_experiment1
python score.py
python challenge.py
python planning.py
sha256sum -c manifest.sha256
```

[生成器](stimuli.py) · [独立验算](verify.py) · [主判分及合成例子](score.py) · [次要预测比较](challenge.py) · [规划模拟](planning.py)。直接运行判分脚本只会创建内存中的假想答案来检验程序。固定甲、固定首项、只选高成功率、只选高均值的两个主对比均为零。按最终波动匹配两种历史的规则只在第一项得到正值。在测试的规则里，当代选在两指标一致时改随共同优势、预测仍随历史，两项均为正。这些是程序测试，未收到任何正式模型回答。

下一步如获同意，先确认材料与配置、完整采集和判分版本并作正式登记。此分支不代表已经完成预注册。试点数据永不并入正式样本。
