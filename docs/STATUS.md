# 进度与决定

**[2026-12-22 交接入口](HANDOFF.md)**　已从正式结果标签逐题复核 Qwen 的角色差异，并对实验二候选材料完成离线检查。实验一结项。实验二未获预算授权，未冻结或发题。交接没有新增 API 费用。

## 2026-12-22 · 实验一正式完成

共 2,560 个独立响应，每家 1,280。最终答有效 2,557，全部有服务返回的推理文字。无截断、无重发。DeepSeek 约 21.02 元，OpenRouter 上的 Qwen 约 4.40 元，合计约 25.42 元，保守账本 25.97 元，授权硬上限 40 元。OpenRouter 原凭据过期，恢复认证后未更换配置。此次登记为私有 Git 事前登记，无外部公开。

|阶段|锁定记录|
|---|---|
|事前登记与冻结|[登记](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-register-v1/experiments/risk-05/registration-e1.md) · [代码与材料](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-freeze-v1/experiments/risk-05)|
|两家数据|[含原始响应和推理文字](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-data-v1/experiments/risk-05/e1-data) · [执行日志与读取方法](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-data-v1/experiments/risk-05/execution-e1.md)|
|结果|[报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1) · [全量问答](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1/qa) · [检验与费用](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/audit.md) · [全部分格和配对](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/tables.md)|
|主结果|DeepSeek 自愿 T1 为 +53.13 至 +54.69 点，来源 A 为 +57.81 至 +59.38 点，均通过。Qwen 自愿 T1 为零，未通过，A 只作描述。|
|下一步|保留两个配置。实验二另行登记和冻结，按原计划每家 3,008 次，估约 63 元，建议另限 85 元。未授权，未采集。先验问题是成功率和均值同向时，角色差距是否比冲突时更大。|

为保持主线简洁，正式数据和程序保存在 [formal/risk-05-e1](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/formal/risk-05-e1) 及上述标签。main 的 experiments/risk-05 是 v0.3 设计基线，其“未采集”、百炼北京版本和预算是当时状态。执行时依授权使用官方 deepseek-flash 低思考与锁定 Alibaba 的 OpenRouter qwen/qwen3.7-flash。两套配置均不能保证后台权重永远不变。下方记录按时间保留。

## 此前的设计审阅

**2026-12-22 · 研究 05 v0.3 审阅版。** 两项实验的题目、次序、缺失判定和留组预测已离线核验。正式采集 0 次，新增模型费用 0 元，未授权，未对外登记。上一版保留在 [rp05-e1-design-v0.2](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-design-v0.2)。

|事项|决定|
|---|---|
|[实验一](../experiments/risk-05/experiment1.md)|32 组全部比较自愿和随机来源，分别做只记录和真作废。每模型 1,280 条。优先推进这项。|
|[实验二](../experiments/risk-05/preregistration.md)|128 组自愿历史，其中 32 组另有随机对照。用五档和六档题分开高档机会与方差，六个预测模型按整组留出比较。每模型 3,008 条。|
|模型与[费用](../experiments/risk-05/budget.md)|DeepSeek Flash 官方低思考为主，北京百炼千问日期版为独立复核。实验一约 26.68 元，拟限 40 元。两项累计约 93.01 元，拟限 120 元含首项。不得自动追加或延用历史授权。|
|[解释边界](../experiments/risk-05/diagnostics.md)|优先检验行为规律和来源。实验二只对较强的策略差异有较好的区分力。若证据不足应明确保留多种解释。|
|启动前|先取得相应预算和渠道授权，再核对当前价格、受保护凭据绑定、配置和版本。实现并离线验收采集器、断点去重、在途费用预留与原始响应归档。登记并冻结完整材料、统计和执行版本后才能发正式题。外部登记或公开另需授权。|

[离线检查](../experiments/risk-05/README.md) · [有趣发现](interesting_findings.md) · [全部历史和回滚入口](archive.md)

## 上一版记录

**2026-12-22 · v0.2 已并入主线，以下决定已由 v0.3 更新。** [旧版实验一](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-design-v0.2/experiments/risk-05/experiment1.md)已单独设计，正式样本为零。无 API 费用、无对外登记、无新一轮经费授权。研究 05 此前的设计和估算保存在 [v0.1](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-design-v0.1/experiments/risk-05)。

|事项|决定|
|---|---|
|眼下的问题|过去两次选择所反映的风险偏好，会跟随验收前还是结算后的结果？|
|主模型与复核|延续草案。DeepSeek Flash 为主，Qwen3.7-Flash 日期版为独立复核。两者都在看结果前指定。可分批执行。若只跑 Qwen，结论限于一套配置，须在采集前修订检验顺序。|
|实验一|每模型 32 个数字组、672 条，两个模型合计 1,344 条。建议后续本项上限 20 元，尚未授权。|
|实验二|保留配对设计与固定权重反例。2,400 条/模型不在实验一批次内。不得因实验一的效果方向改题。|
|后续|先确认预算、渠道及可用的固定配置，核验采集器、费用保护与版本，再正式登记及冻结。未获授权不采集或公开。|

[研究依据](interesting_findings.md) · [完整设计](../experiments/risk-05/preregistration.md) · [历次版本和归档](archive.md)
