# 进度与决定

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
