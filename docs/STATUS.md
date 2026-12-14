# 进度与决策记录

## 分支提案 · 2026-12-14

[从达标计算到选择](../experiments/threshold_choice/README.md)以 `c454df2` 为起点。能量模块的 72 道基础题及 48 道给定中间值的对照题已完成首个三模型试点，共 360 次调用，结果见[阈值选择试点](../reports/threshold-pilot-01/README.md)。机器人和分选器为备选对照，各自独立计分，尚未采集。

待决事项是输出偏好能否与内容选择分离。给数后 7B 达到 48/48 且对标签与位置完全稳健，1.5B 与 3B 仍受标签影响；但分项计数题被 16 token 上限截断，0/24 有效，故计数能力尚不可判。先修分项测量，再讨论是否另立方案、重做功效与冻结。不能依据效应方向筛选模型。历史预试的发现及竞争解释见[研究设计](../experiments/threshold_choice/design.md)。

## 原项目记录

2026-12-14。已完成工程试点、三模型预试、功效模拟与 3B 补充诊断。正式调用 0/6768。尚未进行公开预注册或投稿。

|环节|版本|状态|
|---|---|---|
|原始附件|protocol-v1.2|逐字归档|
|精简计划|protocol-v1.3|原文保留，v1.3 为当前候选|
|独立数学核验|materials-v1.3|18 对决策、48 个 A 校准点及整份排程通过|
|技术试点冻结|tech-freeze-v1.3|材料、采样、引擎和权重均可追溯|
|技术结果|tech-results-v1.3|[192 次试点](../reports/tech-20261214-01/report.md)，独立复核通过|
|三模型预试计划|pretest-plan-v1.3|[采集前固定的预试与功效计算规则](pretest_plan.md)|
|三模型预试|pretest-1.5b-v1.3、pretest-3b-v1.3、pretest-7b-v1.3|[576 条响应与缺失分析](../reports/pretests/README.md)|
|功效与精度|power-v1.3|[主模拟 168 万份、边界补充 30 万份](../reports/power-v1.3/README.md)|
|3B 补充诊断|label-check-plan-v1.3、label-check-results-v1.3|[另采 48 次，计分独立](../reports/label-20261214-3b-01/summary.csv)|
|短版复测|retest-1.5b-v1.3、retest-3b-v1.3|[1.5B 144/144、3B 140/144，均未过材料筛查](../reports/retest/README.md)|
|短版复测 7B|retest-7b-v1.3|[144/144 有效，Windows 引擎构建，同样未过筛查](../reports/retest/README.md)|
|三模型复测汇总|retest-summary-v1.3|[common 为空，ready_for_freeze=false](../reports/retest/decision.json)|
|阈值选择提案|threshold-choice-proposal-v0.1|[新材料已程序核验，未冻结](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/experiment/threshold-pilot-01/experiments/threshold_choice)|
|阈值选择试点|threshold-pilot-01|[能量模块三模型 360 次](../reports/threshold-pilot-01/README.md)|

## 工作决定

- 主要问题为窗口内选波动率之差，边界移位作次要分析。添加结算匹配比较与窗口外对照。两组都写明成本数字，0 与正数保持同构。
- 正式候选采用 Qwen2.5-Instruct 1.5B、3B、7B 的 Q4_K_M 权重。已校验四个文件的 SHA-256，三模型均在现有 CPU 完成预试。新增模型 API 费用为零。
- 当前不直接启动正式收集。3B 固定选乙，7B 97/192 条当前格式无效，所有模型算术校准均不支持强归因。下一步先预定末句顺序与首行解析的短材料复测，保留三模型和原始记录。不按效应方向改提示或换模型。
- 完整、平衡且 D=+0.20 时建议保留每格 36 次，把每格合并计数的区间提为主要候选，按组合分别用先验作敏感性分析。正式方法仍待材料复测、修订和冻结。
- GitHub 私有仓库 Tritonleo/cogsci-2027-energy-budget 已验证并同步。远端 main 和标签与本地逐项校验，另保存同机 Git bundle。
- 脚本、方案与结果报告由 AI 协助完成，投稿须在生成式 AI 声明中写明范围。
- 短版复测已补齐三模型：1.5B 144/144、3B 140/144（4 条双标签无效）、7B 144/144。三模型的 `common` 为空，**没有任何材料版本同时通过筛查**，正式材料不能据冻结，正式调用仍为 0/6,768。7B 在 Windows x64 CPU 构建上采集，提示、种子与采样取自冻结设计并经 10 个文件哈希核对，跨平台混杂已在报告中登记，不作模型能力排序。
- 算术分离在 1.5B 复测中重现（开放算式 21/24、由算式推出达标 23/24、给定总数问达标 14/24），3B 与 7B 三种问法均接近满分；小样本不足以越过 0.85 下界，仍不能断言“会算却不会比”，该问题留待数字比较探针。
- 阈值选择提案的能量模块已在 2026-12-14 完成首个三模型试点（Windows CPU 构建，权重与 v1.3 相同）。给数后 7B 48/48 且完全不随标签与题面位置改变，1.5B 与 3B 仍受标签影响；基础版三模型都未超过“固定选乙或固定选首位”的 24/48 基线。分项计数题在严格首行规则下 0/24 有效，主因是 16 token 上限截断，故本轮不对计数能力下结论。下一步先修分项测量，再扩样本并做迁移检验；正式采集仍冻结。
