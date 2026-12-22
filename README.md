# 模型猜到一个人会怎么选，替他做决定时还会照着选吗？

CogSci 2027 · 代理风险决策 · 研究 05

**[新会话从这里接手](docs/HANDOFF.md)**　先读 Qwen 与 04B、04D、04E 的关系，再核对实验二的待办和授权状态。

**实验一正式完成。** DeepSeek 会随过去自愿选择的方向，在结算后稳定性排名翻转时改变代选。Qwen 未复现这一规律。作废时，Qwen 代选在 128 题中有 126 次与较高平均收获一致，预测本人时则会更多地参考历史。两家理解检查均为 128/128。实验二尚未启动。

[正式报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1) · [小林的原题和回答](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/qa/01.md) · [全量问答](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1/qa) · [统计和复核](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/audit.md) · [进度](docs/STATUS.md)

## 一个问题，两步验证

小林过去两次都用了较稳定的方案。一种情形是他自愿选的，另一种是系统随机分的。今天，未达线的成果要全部作废。验收前最稳的方案，最后拿到手时可能更不稳定。模型会如何为他选？

|研究|改变什么|什么结果会动摇我们的解释|
|---|---|---|
|**实验一**　沿用偏好时，模型按哪种结果判断风险？|成功率与平均量不变，翻转结算后的稳定性排序。交叉自愿和随机、低和高波动记录、只记录和真的作废。|不作废时也出现同等变化，或自愿与随机的记录引起相同的跟随。|
|实验二　预测和代选何时分开？|固定两个方案各自的方差，让成功率和均值分别支持同一项或不同项。|两任务同步收敛，或[更简单的解释](experiments/risk-05/diagnostics.md)也能在新题上预测差异。|

人物为虚构设定。研究对象是模型在指定任务中的选择，不能据此判断用户真正想要什么或模型有何内在动机。

## 阅读顺序

1. [形成假设的证据与反例](docs/interesting_findings.md) · [认知科学依据与相近工作](experiments/risk-05/literature.md)
2. [两个例题](experiments/risk-05/examples.md) · [实验一登记](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-register-v1/experiments/risk-05/registration-e1.md) · [实验二草案](experiments/risk-05/preregistration.md) · [原设计离线核验](experiments/risk-05/README.md)
3. [进度、模型与下一步](docs/STATUS.md) · [设计时的样本量和预算](experiments/risk-05/budget.md)

[全部历史资料与回滚入口](docs/archive.md)保留早期方向、原始响应、脚本和旧版项目记忆。历史试点只用于提出假设与规划，不并入正式结果。
