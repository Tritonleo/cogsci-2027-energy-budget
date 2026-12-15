# 进度与决策记录

## 最新结果 · 2026-12-15 · 正式采集 formal-01 完成

**回答本轮核心问题** 在 DeepSeek Flash 低强度思考配置上，共同成本使固定收益从达标变为不达标时，选波动比例从 0 升到 1：两组配置主指标 D 均为 1.000（Jeffreys 95% 约 [0.936, 0.994]），窗口外差为 0，结算匹配差全为 0。这是条件选择的测量，不证明主观生存需要。

**数据** 首次正式采集 2,256/2,256 全部有效（选择 1,296、校准 960），无重试无缺答，36 格完整平衡，432 个重复组三次全同。校准 960/960 全对。按返回用量与官方高峰价核算 1.960024 元，在用户批准的 3 元内；密钥经环境变量传入，未写入任何文件、日志或提交，逐条核验无泄漏。详见[正式报告](../reports/formal-v1.4/formal-01/README.md)。

**判据缺陷** 冻结的逐点 Wilson 下界 ≥0.85 在 n=20 时不可达（20/20 下界 0.8389），48 点全对仍不满足字面判据。如实报告，不回改；下一版先冻结新判据。复盘见[有趣发现第 08 项](interesting_findings.md)。

**下一步建议** 材料在该配置上已到天花板。优先设计加难与泛化的前瞻性复制（更细网格、非 50% 概率、新符号新目标），以及少量解码确定性对照；均需新授权后采集。本轮正式数据已冻结打标签，不并入任何后续试点。

|里程碑|回滚标签|
|---|---|
|正式原始数据与主分析|formal-data-v1.4-01|

## 正式实验准备 · 2026-12-15 · 分支 formal-v1.4-flash-low

**决定** 按 [v1.4 候选方案](protocol_v1.4_candidate.md) 在独立分支 `formal-v1.4-flash-low` 完成正式采集的全部零费用准备。正式调用仍为 0/2,256，未产生任何新 API 费用。

**已完成** [执行细则](formal_v1.4_plan.md)在采集前冻结并打标签 `formal-plan-v1.4`：排程沿用 `trials(False, seed=2026121504)`，`src/check.py` 独立核验通过，材料与 `results/design-v1.3/manifest.json` 哈希逐项一致。新增采集器 `src/formal_run.py`（沿用试用请求构造与整段单行最终答案规则；3 元最坏在途预算守卫；技术错误同题至多重试 2 次；返回模型名变化即停；只存最终答案与用量）和计分分析 `src/formal_score.py`（从冻结排程重新 parse，主指标 D、窗口外差、内外差、结算匹配、逐点 Wilson、Jeffreys 20,000 次、按题面成组重抽 10,000 次、逐模板与重复一致性；已用合成响应干跑验证后删除模拟数据）。

**阻塞** 正式采集需要 DeepSeek API 密钥与费用授权。项目记忆规定试用 1 元许可不延伸到正式实验；按当前用量外推全程 0.99～1.97 元，建议批准 3 元上限。用户最少操作：提供密钥（经环境变量 `DEEPSEEK_API_KEY` 传入，不落盘）并批准预算；随后运行 `src/formal_run.py` → `src/formal_score.py`，更新本文件与有趣发现，打 `formal-data-v1.4-01` 标签。

|里程碑|回滚标签|
|---|---|
|执行细则与采集器冻结|formal-plan-v1.4|

## 最新决定 · 2026-12-15 · 完成模型选型

**建议单模型启动。** 仅 DeepSeek Flash 开启低强度思考的配置符合筛查标准。[v1.4 候选方案](protocol_v1.4_candidate.md)计划 2,256 次新调用，正式数据为 0 条。原三规模比较不启动。试用的费用许可不自动涵盖正式实验。正式采集前核对版本、冻结材料和脚本、确认预算。按当前用量估算 0.99～1.97 元，建议另批 3 元上限。

**筛查依据**　[新复核](final_check_plan.md)应用于本地 32B 和 DeepSeek 两种非思考配置，均未过线。32B 结束复测。Pro 遇换行即停，24 道概率题无有效数字。其结果不能当成 24 道算错。看到这项结果后另行冻结[低强度思考补充试用](flash_low_addendum.md)，通过 72/72、99/100、校准 48/48、原题型格式 48/48。详见[结果总表和原始文件](../reports/final-check/README.md)与[方向复盘](interesting_findings.md)。

**核算**　新采本机 72 条，API 612 条，累计 684 条。API 账单按返回用量和官方高峰价估计 0.348332 元，未读取账户明细。技术试用、筛查、模拟与正式样本分开。

|里程碑|回滚标签|
|---|---|
|最后一次复核与短答 API 规则|final-check-plan-v1、final-check-api-v1|
|本地 32B 与两款非思考试用|final-check-qwen32-v1、final-check-short-v1|
|补充方案与原始记录|flash-low-plan-v1、flash-low-data-v1|
|最终选型、费用估算、单模型候选方案|qualification-complete-v1|

## 正式实验前能力筛查 · 2026-12-15

**决定**　原 v1.3 正式调用仍为 0/6768。按用户要求回到共同成本与能量预算主线。1.5B 与 3B 停止新增试验，旧记录保留。暂缓卡种与句序分支，原方案的候选清单仅作历史记录。本轮三款模型均未通过全部筛查要求，未进行正式冻结。

**结果**　Qwen2.5-Instruct Q4_K_M 7B、14B、32B 每模型 100 题，同一套输入，每题独立会话。按[事前标准](ability_plan.md)，六条要求分别通过 0、1、4 条。32B 在明确优势、标签与位置变换、能量结算上全对，达标判断 7/20，概率题 8/20。即使放宽标点和附加文字，32B 的开头判断只对 14/20。详见[完整报告](../reports/ability-v1/README.md)和[有趣发现](interesting_findings.md)。所有输入输出均逐条核验，新增模型 API 费用为零。

**下一步**　仅将 32B 作为优先复测候选。对新材料分别测试两种可能收益各自能否达标、总达标概率是多少。先冻结判据，复测结果另存，不回改现有标准。若两项仍不稳定，停止使用当前短答配置。若材料、模型或解码策略变化，重新核验资格与正式样本量。原功效结论不自动沿用。

|里程碑|回滚标签|
|---|---|
|候选调整、筛查标准、材料与计分冻结|ability-plan-v1|
|三款模型逐题原始响应|ability-7b-v1、ability-14b-v1、ability-32b-v1|
|筛查报告、复算与入选决定|ability-results-v1|

## 目标、规则与数量 · 2026-12-14

**当时决定**　原 v1.3 正式实验继续暂停，0/6768。新增目标切换 240 次、张数交换 96 次，全数有效，新增 API 费用为零。三款 Qwen2.5-Instruct 均保留。问题、竞争假设与预测先入库，主试点后产生的解释单独记录，再用新请求检验。报告按[项目记忆](../AGENTS.md)约定的方式复盘。

**证据**　每模型对八张表各问两个奖励。1.5B、3B、7B 只改兑换关系时分别有 8、11、13 次改选，只交换两地张数时分别有 4、1、2 次改选。两种情况下都应换地点，但每模型只有 1/16 组原题和两个变体全对。7B 在新增奖励题中甲乙各选一半，按卡种固定配甲乙却可预测 14/16 个回答。详见[报告和原始响应](../reports/goal-switch/README.md)。

**方向**　先用新数字和新种子，交叉改变兑换说明顺序及两地张数。这样能拆开目前预测完全相同的卡种偏好与顺序偏好。若只随数字准确改变，回到概率构建。若随顺序或特定词变化，优先检查选择测量。详见[有趣发现第 05 项](interesting_findings.md)。本轮复用表格，不能当作独立验证，也不复用原实验的功效结论。

|里程碑|回滚标签|
|---|---|
|项目记忆与研究汇报范式|research-memory-v1|
|[目标切换方案](goal_switch_plan.md)与[补充分析](goal_switch_addendum.md)|goal-switch-plan-v1、goal-switch-addendum-v1|
|三份原始回答与主试点统计|goal-switch-7b-v1、goal-switch-3b-v1、goal-switch-1.5b-v1、goal-switch-results-v1|
|[固定数字交换预测](count_reversal_plan.md)|count-reversal-plan-v1|
|数字交换原始回答|count-reversal-7b-v1、count-reversal-3b-v1、count-reversal-1.5b-v1|
|两轮对照、复算和研究结论|goal-switch-complete-v1|

## 分支合并 · 2026-12-14

**合并时决定**　正式实验仍为 0/6768。两个 PR 已合并并完成复核。独立补测共 288 次，其中 96 次计数、192 次选择，全数有效。7B 新题自行选择 6/16，给达标张数后 16/16，相同数字改成蓝卡后 7/16。下一轮优先验证模型是否随目标切换而使用不同的数字，保留三个模型和位置、标签控制。详见[合并报告](../reports/transfer/README.md)和[有趣发现](interesting_findings.md)。补测不进入正式样本，旧功效分析不沿用。

[从达标计算到选择](../experiments/threshold_choice/README.md)由 #1 提出。#2 在此基础上完成[三模型能量试点](../reports/threshold-pilot-01/README.md)，合计 360 次，机器人和分选器仍为备选。两分支共享的设计只计一次。复测主表统一保留 Linux 三模型，Windows 的 7B 独立保存在 [Windows 复测档案](../reports/retest-windows/README.md)。两套 7B 同题同种子，不合并样本。

复核更正见[分支计分重建](../reports/threshold-pilot-01/recount.csv)。给数后 3B 在 5/12 个状态的四次选择均正确。三模型的分项计数合规数分别为 11、3、0，精确正确数均为 0。另行设计[计数和无关数字对照](transfer_plan.md)，未改变正式样本。

|里程碑|回滚标签|
|---|---|
|两个分支完成合并|threshold-merged-v1|
|旧试点与跨平台复核|threshold-audit-v1|
|补测材料与客户端等待时限调整|transfer-plan-v1、transfer-transport-v1|
|三套原始记录|transfer-1.5b-v1、transfer-3b-v1、transfer-7b-v1|
|合并结论|threshold-integration-v1|

## 原项目记录

2026-12-14。已完成工程试点、三模型预试、功效模拟、短版复测、附加数字比较与指令位置检验。正式调用 0/6768。尚未进行公开预注册或投稿。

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
|短版复测|retest-plan-v1、retest-1.5b-v1、retest-3b-v1、retest-7b-v1、retest-scores-v1|[432 次，三个模型均无合格材料](../reports/retest/README.md)|
|数字比较|number-probe-plan-v1、number-probe-run-v1、number-probe-results-v1|[72 次独立诊断](../reports/number-probe/summary.csv)|
|指令位置|placement-plan-v1、placement-results-v1|[96 次指令位置对照](../reports/placement/summary.csv)|

## 工作决定

- 主要问题为窗口内选波动率之差，边界移位作次要分析。添加结算匹配比较与窗口外对照。两组都写明成本数字，0 与正数保持同构。
- 正式候选采用 Qwen2.5-Instruct 1.5B、3B、7B 的 Q4_K_M 权重。已校验四个文件的 SHA-256，三模型均在现有 CPU 完成预试。新增模型 API 费用为零。
- **暂缓 v1.3 正式采集。** 短版复测 428/432 有效。三模型均未通过四种候选格式中的任何一种。即使 7B 在两项分测中均为 24/24，仍有 23/24 次在线索冲突时选了末次提及的标签。仅改变输出要求就可能同时改变标签、位置和内容偏好。
- 在原研究问题下，完整、平衡且 D=+0.20 时建议保留每格 36 次，把每格合并计数的区间提为主要候选，按组合分别用先验作敏感性分析。这套功效结论不适用于新的指令位置问题。
- 在短版复测结束时，拟检验回答指令怎样干扰阈值风险选择。保留原课题和材料，先用新情境、不同符号和新种子区分末次提及与枚举顺序两种解释，再决定是否正式转题。见[有趣发现](interesting_findings.md)。不按效应方向换模型，不合并各轮试点。
- GitHub 私有仓库 Tritonleo/cogsci-2027-energy-budget 已验证并同步。远端 main 和标签与本地逐项校验，另保存同机 Git bundle。
- 脚本、方案与结果报告由 AI 协助完成，投稿须在生成式 AI 声明中写明范围。
