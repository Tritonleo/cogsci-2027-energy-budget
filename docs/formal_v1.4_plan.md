# 正式采集运行方案 v1.4 · Flash 低强度思考 · run formal-01

2026-12-15。本文件在采集前冻结，是 [v1.4 候选方案](protocol_v1.4_candidate.md) 的执行细则。研究问题、假设、材料、主指标与解释边界全部沿用候选方案，不在此重复或修改。本分支 `formal-v1.4-flash-low` 只新增执行与计分代码，不改动已冻结的 `config/design.json`、`src/design.py`、`src/oracle.py`、`src/check.py`。

## 冻结项（采集前提交，采后不回改）

- 排程：`src/design.py` 的 `trials(False, seed=2026121504)`，共 2,256 题（选择 1,296、校准 960），顺序与逐题 seed 固定。运行前用 `src/check.py verify` 独立核验，并对照 `results/design-v1.3/manifest.json` 的材料哈希。
- 服务配置：`deepseek-flash`，`thinking.enabled`，`reasoning_effort=low`，`max_tokens=1024`，非流式，默认采样，无停止串。系统提示“请按题目要求作答。”，每题独立会话。沿用 `src/flash_low.py` 的请求构造与最终答案规则：仅 `finish_reason=stop` 且整段答案恰为一行时取 `strip()` 后文本，否则记空。
- 记录：只存最终答案、返回模型名、时间、用量（含 reasoning token 计数）、停止原因、响应哈希。不保存中间推理文本，不保存密钥。
- 预算：本 run 上限 3.00 元（3,000,000 微元），按官方高峰价（输入 2 元/百万 token、输出 8 元/百万 token）对每次调用先计最坏在途费用再发送；余额不足即停，保留已采数据与进度，不根据已见选择结果决定是否继续。
- 重试：技术错误（HTTP 非 200、超时、结构异常）同题最多重试 2 次，全部尝试写入 `attempts.jsonl`；行为性无效回答不补采。
- 版本核验：开跑前调用 `/models` 核对别名存在；每次返回的 `model` 字段与首答一致，若变化立即停止并切分记录。
- 计分：`src/design.py parse` 原样使用。选择题只认“甲/乙”，校准只认“能/不能”。无效不归入任何风险类型。

## 分析（沿用候选方案，此处仅列执行顺序）

1. 数据质量：按条件×题型统计缺答率；>10% 或存在无有效回答组合时该配置仅作描述并报告极端界限。A 题逐点 Wilson 区间，沿用下界 0.85 解释标准。
2. 主指标：−c<s<0 三点的 D（C−N 选波动率差，12 组合等权后再对三点等权）。另报窗口外差、内外差、结算匹配、边界位移（次要）。
3. 不确定性：完整平衡时每格 Jeffreys Beta(x+0.5,n−x+0.5) 抽 20,000 次汇总 D 的中央 95% 区间；另按 12 组合分别建模的敏感性；按完整题面成组重抽 10,000 次的分层百分位区间。
4. 逐模板报告与同提示三次重复一致性检查。重复请求不视作不同受试者。

## 产出

- `results/formal-v1.4/formal-01/`：metadata.json、attempts.jsonl、responses.jsonl、schedule.jsonl（冻结排程副本）。
- `reports/formal-v1.4/`：计分与分析报告、逐题 CSV、用量核算。
- 采集完成或中止后更新 `docs/STATUS.md` 与 `docs/interesting_findings.md`，打标签 `formal-plan-v1.4`（本冻结）与 `formal-data-v1.4-01`（原始数据）。