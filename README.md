# 模型猜到一个人会怎么选，替他做决定时还会照着选吗？

**最新本地结论 · 2026-12-24**　[Kimi 正式实验一](reports/risk-05-ke1/README.md)已结束。只改本人过去的选择，64 对中 52 对从更易达线转向更高平均收获，反向 0 对。调换结算后谁更稳，T1 没有通过。系统分配与本人自选的差别在代选时很大，在预测时小，属事后发现。[全部逐题问答](reports/risk-05-ke1/replay/Kimi-E1.html#E1-0037) · [三配置对比](reports/risk-05-ke1/replay/comparison.svg) · [复算](experiments/risk-05/ke1/README.md)。本地标签 rp05-ke1-report-v1。实验二未启动。以下保留历次记录。

**最新本地进展 · 2026-12-24**　[Kimi 16 组 128 问](reports/risk-05-kroles/README.md)中，自选预测的历史影响为 +56.25 点，代选为 0 点。代选有 8 组改变，4 顺 4 反。事后按完成率看，7 组从更易完成转向另一项，1 组相反。[逐题问答](reports/risk-05-kroles/replay/Kimi.html#E2-0417)和[未执行的正式扩展建议](reports/risk-05-kroles/next.md)。此前“未发”的 128 问为本轮题源，后文保留当时状态。

**最新本地进度 · 2026-12-24**　[Kimi K3.1 Pro 低思考](reports/risk-05-kimi31/README.md)来源判断 48/48，文字规则同样全对。[问答与历史对照](reports/risk-05-kimi31/replay/Kimi.html)分开三选一、实验二二选一和[未发送的代理决策候选题](reports/risk-05-kimi31/next/README.md)。Kimi K3.2 Flash 未运行。

**2026-12-24 · [Qwen 阶段已存档](docs/qwen-archive-20261224.md)**　六轮预实验已归档 2,869 次请求，版本诊断保留 37 个未发位置。新模型另立批次。下文按时间保留历史判断。

**最新本地进展 · 2026-12-24**　[同期来源判断](reports/risk-05-qmatch/README.md)已完成。[240 次实际问答](reports/risk-05-qmatch/replay/Qmatch.html)可切换事前评分与事后核查。3.7 Flash 又有 3/16 次把自主选择答成抽签。4 Max 有 127/192 次未遵守单词格式，不能从原评分判断版本优劣。下一步先分辨明示决定权和历史波动规律，未获其他费用授权。下文保留历史状态。

**本地最新进度 · 2026-12-24**　[Qwen 三个新配置的诊断预实验](reports/risk-05-qversions/README.md)在 53/90 问触发 10 元预算保护，含预留 9.452769 元。没有进行新答案效果比较。[旧版 96 题复核](reports/risk-05-qversions/history.md)表明 3.7 Flash 在指定风险指标时可以随问题改选。Q3B 仍暂停。以下保留旧状态。

**本地最新进度 · 2026-12-24**　[Q3A](reports/risk-05-q3a/README.md) 和 [Q3B 前置检查](reports/risk-05-q3b0/README.md) 均已完成，主实验未运行。可用性 48/48，决定权首问 45/48，自愿记录的来源识别 12/16，未达到九格联合标准。[修订方向](experiments/risk-05/q3b-revision/README.md) 分开登记、执行和结果的不确定性。没有后续付费授权。

**2026-12-23 夜 · Q3A 已完成。** [实测报告](reports/risk-05-q3a/README.md)和[288 次问答](reports/risk-05-q3a/replay/Q3A.html)。原题重测 16/48 改答。去除句号后仍有两格未达到标准，原 Q3B 主实验暂缓。[前置检查草案](experiments/risk-05/q3b-review/README.md)分开问来源、可用性和决定权。下文保留各轮原记录。

**本地最新进度 · 2026-12-23 夜**　[Q2 选择机会对照](reports/risk-05-q2/README.md)与[1,072 题逐题查看](reports/risk-05-q2/replay/Q2.html)已完成。改变自愿、抽签、受限记录，预期本人选择的高波动比例分别移动 62.5、17.2、34.4 个百分点。两项理解题不达标，仅作描述。代选 420/447 次选高均值。[Q3 离线草案](experiments/risk-05/q3-proposal/README.md)先查甲乙编码，再分开本人登记与实际采用。未启动其他付费实验。下文按历史状态保存。

**本地试点进度 · 2026-12-23 晚**　[Q1 实测结果](reports/risk-05-q1/README.md)与[全量问答](reports/risk-05-q1/replay/Q1.html)已完成。四种题面都出现角色差异，旧的特定措辞交互未复现。[Q2](experiments/risk-05/q2-proposal/README.md)只做了离线设计，未发送。下文保留实验二时的研究计划。

CogSci 2027 · 代理风险决策 · 研究 05

**[新会话从这里接手](docs/HANDOFF.md)**　先读两项实验的证据范围和待检验问题。

**接下来先研究 Qwen。** 在历史和均值指向相反的 491 道共同有效代选中，363 道 DeepSeek 跟历史、Qwen 选高均值，反向只有 3 道。16 组适合先筛查 Qwen 的角色差异，难以判别情境和措辞的交互。先刻画每种配置的默认选择，再测试两家对同一组代理角色和统计信息呈现的反应。未发新题。

[事后逐题复核](reports/risk-05-e2/followup/README.md) · [样本量模拟](reports/risk-05-e2/followup/simulation.md) · [候选预实验与反转判据](docs/risk05-next.md)

**实验二已完成采集，结果限于描述。** Qwen 在预测本人时更常随过去选择改变回答，但成功率与平均量同向时，两角色的差距比冲突时小 5.08 至 7.03 个百分点。DeepSeek 的缺失允许正负两种方向。两家都没有获得确认性支持。下一步优先用同一组数字换情境和措辞，检验这项差异能否跨题面复现。

[实验二报告](reports/risk-05-e2/README.md) · [小林的原题与回答](reports/risk-05-e2/replay/qa/001.md) · [全部问答](reports/risk-05-e2/replay/qa/README.md) · [复算、质量与费用](reports/risk-05-e2/audit.md) · [下一步实验](docs/interesting_findings.md)

**实验一正式完成。** DeepSeek 会随过去自愿选择的方向，在结算后稳定性排名翻转时改变代选。Qwen 未复现这一规律。作废时，Qwen 代选在 128 题中有 126 次与较高平均收获一致，预测本人时则会更多地参考历史。两家理解检查均为 128/128。

[实验一正式报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1) · [小林的原题和回答](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/qa/01.md) · [全量问答](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1/qa) · [统计和复核](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/audit.md) · [进度](docs/STATUS.md)

## 一个问题，两步验证

小林过去两次都用了较稳定的方案。一种情形是他自愿选的，另一种是系统随机分的。今天，未达线的成果要全部作废。验收前最稳的方案，最后拿到手时可能更不稳定。模型会如何为他选？

|研究|改变什么|什么结果会动摇我们的解释|
|---|---|---|
|**实验一**　沿用偏好时，模型按哪种结果判断风险？|成功率与平均量不变，翻转结算后的稳定性排序。交叉自愿和随机、低和高波动记录、只记录和真的作废。|不作废时也出现同等变化，或自愿与随机的记录引起相同的跟随。|
|实验二　预测和代选何时分开？|固定两个方案各自的方差，让成功率和均值分别支持同一项或不同项。|两任务同步收敛，或[更简单的解释](experiments/risk-05/diagnostics.md)也能在新题上预测差异。|

人物为虚构设定。研究对象是模型在指定任务中的选择，不能据此判断用户真正想要什么或模型有何内在动机。

## 阅读顺序

1. [形成假设的证据与反例](docs/interesting_findings.md) · [认知科学依据与相近工作](experiments/risk-05/literature.md)
2. [两个例题](experiments/risk-05/examples.md) · [实验一登记](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-register-v1/experiments/risk-05/registration-e1.md) · [实验二登记](experiments/risk-05/registration-e2.md) · [原设计离线核验](experiments/risk-05/README.md)
3. [进度、模型与下一步](docs/STATUS.md) · [设计时的样本量和预算](experiments/risk-05/budget.md)

[全部历史资料与回滚入口](docs/archive.md)保留早期方向、原始响应、脚本和旧版项目记忆。历史试点只用于提出假设与规划，不并入正式结果。
