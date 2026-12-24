# 历史快照 · 路线重整前

本页按时间保留早期判断。当前状态见[新版交接](HANDOFF.md)和[下一步](risk05-next.md)。下文的待办、启动方式和预算均已过期。

# 研究 05 交接｜预测一个人会怎么选，替他决定时还会照着选吗？

## 2026-12-24 · 先读官方接口独立复核

用户倾向不依赖 OpenRouter 的 Qwen 回答，暂停平台原因调查。后续主线先按官方 Kimi 和官方 DeepSeek 分开报告，保留过去分析和模型选择时序，不更改原有检验资格。建议记录见[进度](STATUS.md)。Kimi 国内官方实验一已经完成，标签 rp05-ke1-official-audit-v1 为同批答卷的[独立复核](../reports/risk-05-ke1/official/README.md)，不能当第二次实验。若要检验三种决定来源，先为国内官方配置另订诊断与判据。Kimi 实验二尚未发送。没有任何新增付费授权。

## 2026-12-24 · Kimi 正式实验一已封存，勿再次运行

先读[本轮报告和下一步](../reports/risk-05-ke1/README.md)、[真题](../reports/risk-05-ke1/replay/Kimi-E1.html#E1-0037)、[复算说明](../experiments/risk-05/ke1/README.md)。下文“等待”属于采集前状态。批次 05-ke1-20261224-v1，国内官方 Kimi K3.1 Pro 低思考，关闭搜索和工具。1,280 问全部分派归档，1,278 有效。两道系统分配预测题 0516、0553 断线留缺，未重发。先停发核验 800 问，按[补充](../experiments/risk-05/ke1/resume-0800.md)从 0801 降并发续发。已知估计约 34.78 元，保守合计 38.98 元，50 元上限内。没有在途。不要启动采集入口或补题。

本地 formal/risk-05-kimi31-e1-20261224，标签依次为 rp05-ke1-freeze-v1、rp05-ke1-ready-v1、rp05-ke1-resume-0800-v1、rp05-ke1-seal-v1、rp05-ke1-report-v1。原始材料及 archive-ke1.sha256 保留在工作树外受保护目录，仅使用去敏材料复算。未推送或合并。旧 PR 和其他批次不动。

事前 T1 未过，A 只能描述。自选代选作废题中，按达线率切换等五种规则预测完全一致，各吻合 116/128，不能只认定其中一种。事后发现相同低波动记录换来源时，代选易达线从 58/64 到 13/64，预测从 52/64 到 49/63。请先读[研究复盘](interesting_findings.md)和[下一步](risk05-next.md)。Kimi 实验二仅离线核过，未获付费授权。

## 2026-12-24 · Kimi 正式实验一已授权，等待本轮加密凭据

国内官方 api.moonshot.cn，标准版 kimi-k3.1-pro，低思考，不联网搜索，无工具。用户指定总上限 50 元，含在途、失败、未决，到限停发。独立批次 05-ke1-20261224-v1。按[登记](../experiments/risk-05/ke1/registration.md)执行 32 组、1,280 问。原始材料与 rp05-e1-report-v1 一致，计分已复核，128 问预实验不计入正式样本。国内官方固定 top_p 0.95 与上轮提交参数不同。按预实验用量粗估约 38.2 元。

准备阶段记录，尚无真实占票和支出。分支 formal/risk-05-kimi31-e1-20261224，冻结 rp05-ke1-freeze-v1，封存与对照工具 rp05-ke1-ready-v1。受保护的入口位于工作树外 （本地专用入口，已结束）。每次先用 status 核对原账本，禁止空账本重启、重发或绕回 OpenRouter。凭据只通过本批加密包或安全绑定进入进程，未确认等级时采用 Tier 0。仅完整采集并核对原始归档后分析。无任何其他付费授权。

## 2026-12-24 · Kimi 同题角色预实验结束

本地分支 pilot/risk-05-kimi31-roles-20261224。冻结 rp05-kroles-freeze-v1、封存 rp05-kroles-seal-v1、报告 rp05-kroles-report-v1。按[复算说明](../experiments/risk-05/kroles/README.md)核验。原始回包及清单在工作树外，禁止上传。不要再次执行采集。实验二旧首答 E2-2239 缺失，历史表 unsent 指没有原回包，占票仍保留，补发不计入。E2-0485 是另一次错误。自选来源题与本轮角色题分开。用户建议 Kimi 加入实验一、二，授权仅覆盖刚结束的 128 问。先读[本轮结论](../reports/risk-05-kroles/README.md)及[下一步](../reports/risk-05-kroles/next.md)。新实验另行登记、授权与计费，不合并旧 PR。

## 2026-12-24 · Kimi K3.1 Pro 低思考完成

用户明确授权更新型号，沿用 45759e0 的题库和判读函数。pilot/risk-05-kimi31-20261224 事前登记 f9f00d9，报告 c8f656c，标签 rp05-kimi31-report-v1。读[实测报告](../reports/risk-05-kimi31/README.md)、[复算说明](../experiments/risk-05/kimi31/README.md)和[下一步候选](../reports/risk-05-kimi31/next/README.md)。本批 48/48 完成，零补发。下一步 128 个位置只有实验二旧回答，没有 Kimi 数据，尚未授权。3.2 Flash、Qwen、DeepSeek 都没有新增采集。Qwen 独立存档及实验二 PR 未改。

## 2026-12-24 · Kimi K3.2 Flash 只备题

[未发草案](../experiments/risk-05/kimi-proposal/README.md)与 Qwen 同期试点的 48 道题逐字相同，评分提前区分格式与单列选项。核查时 Kimi 通用平台和 OpenRouter 均无可用的 K3.2 Flash 路由，不擅自换型号，无采集或新增费用。Qwen 独立档案见 rp05-qwen-archive-v1。

## 2026-12-24 · Qwen 研究暂停

先读[阶段档案](qwen-archive-20261224.md)。本地 archive/risk-05-qwen-20261224 继承 0d21e97，阶段标签 rp05-qwen-archive-v1。六批私有清单共 392 个文件已核对。旧批次全部停止，禁止重启、补发、挪用预算。更换模型时另行核验准确版本、端点、价格和独立费用授权，不替换已有模型数据。

## 2026-12-24 · 同期对照已封存

最新本地分支 pilot/risk-05-qmatch-20261224，继承 b778833。事前冻结 2242211，报告 7c96258，标签 rp05-qmatch-freeze-v1 和 rp05-qmatch-report-v1。先看[报告](../reports/risk-05-qmatch/README.md)、[复算](../experiments/risk-05/qmatch/README.md)、[下一步](risk05-next.md)。本批 240/240 结束，不可补发、重开或继承余额。上一批三配置的 37 个未发位置仍停止。原评分与看过格式后的单列词核查分开。G11D 是个案，4 Max 高档 48/48 仅限事后单列词。未启动 Q3B、反转或其他付费工作。同期对照未推送，原实验二 PR 未动。

## 2026-12-24 · 三款 Qwen 版本诊断已停止

本地 pilot/risk-05-qwen-versions-20261224，继承 e6ee0b1。冻结 555964a，预算断点 1ffd3e5，标签 rp05-versions-budget-stop-v1。先看[进度、异常和费用](../reports/risk-05-qversions/README.md)、[分开的旧题复查](../reports/risk-05-qversions/history.md)和[核验说明](../experiments/risk-05/qversions/README.md)。已归档 53 问，尚余 37 问未发。无在途。M-V18 无法全额预留，不可重发、跳过、续期或结转。T-V17 脱敏已全额预留。原始记录本机私有核验。不得据这组未发完的数据比较新配置效果。Q3B、其他新采集和改配均未授权。新结果仅在本地，原实验二 PR 未动。

## 2026-12-24 · 前置检查完成，不启动主任务

最新本地分支 pilot/risk-05-q3b0-20261224，继承 Q3A 分支。依次看 [Q3A 结果](../reports/risk-05-q3a/README.md)、[Q3B 前置检查](../reports/risk-05-q3b0/README.md)、[后续建议](../experiments/risk-05/q3b-revision/README.md)。前置检查冻结 323faa7、归档报告 672c48f、离线修订 f78a202。两次各自 1 元的采集都已经结束，不要续发、补发、结转或执行原 672 问。前置检查有 192 个位置，后面的离线诊断碰巧也是 192 个位置，属不同题目，后者未授权。不要重复运行已完成的前置检查。Q1 以来的试点均在本地，原公开实验二 PR 未更新或合并。

## 2026-12-24 凌晨 · Q3A 完成，下一步仅限前置检查

先读 [Q3A 报告](../reports/risk-05-q3a/README.md)、[复算](../experiments/risk-05/q3a/README.md)与[后续调整](../experiments/risk-05/q3b-review/README.md)。本地 pilot/risk-05-q3a-20261223 的冻结、报告、草案提交为 fc67cfe、170971b、bd9765e。288 个位置均已归档，不得重发。直接回答门槛未通过，不改变 Q2 判定。用户另行批准只执行 16 组 Qwen 前置检查共 192 答，单独限 1 元。原 Q3B 主实验与其他付费任务仍暂停。不得重启旧批次。

## 2026-12-23 夜 · Q2 预实验完成

最新本地分支 pilot/risk-05-q2-20261223，基于 Q1 本地版本 abb0671。先读 [Q2 报告](../reports/risk-05-q2/README.md)、[复核方法](../experiments/risk-05/q2/README.md)和 [Q3 草案](../experiments/risk-05/q3-proposal/README.md)。冻结、报告与新草案标签依次是 rp05-q2-pilot-freeze-v1、rp05-q2-pilot-report-v1、rp05-q3-proposal-v1。原 PR #4 保持不变，未合并。

Q2 16 组全部完成，禁止续发或补发。Q2 理解题两项不达标，无论区间如何都不能改判，禁止按答对的组筛选主样本。保留 16 组探索结果和所有反例。当前仅建议先审阅 Q3A 的 288 个答题编码对照，B 明确分离登记人、登记方向和实际执行。两个阶段尚未授权，不得自动启动。若后续仅批准 A，A 结束后必须报告，不能自动转到 B。账户凭据不进入仓库，提醒用户轮换。未经另行授权不对外发布新试点。

以下均为历史交接。

## 2026-12-23 · Q1 预实验完成

最新阶段在本地分支 pilot/risk-05-q1-20261223。请先读[实测结果](../reports/risk-05-q1/README.md)和[复核说明](../experiments/risk-05/q1/README.md)。两套情境与措辞的四格均通过角色差异筛查，旧的特定情境与措辞交互未复现。保留实验二的全部限制和原 PR #4。Q1 结果在这里单列，没有合入 E2、主分支或公开 PR。

用户授权仅限 Qwen 的 16 组 Q1，最高 5 元。1,024 个位置全部完成，勿续发或补发。仅在本地设计 [Q2 选择机会对照](../experiments/risk-05/q2-proposal/README.md)，未授权任何后续付费实验。

## 2026-12-23 最新交接 · 已完成配对分析和离线规划

**下一件事是审查 Qwen 的候选预实验。** 两项实验都已结束，原 PR #4 仍待审阅，暂不合并。不得沿用实验二的付费授权。未来任何新采集先明确预算、时窗、缺失规则与统计判据，另行获得批准。

1. 读[实测补充](../reports/risk-05-e2/followup/README.md)。来源与结算后的波动是 DeepSeek 已有支持的线索。Qwen 没有复现实验一的结算效应，却与 04B 的角色猜想、04E 的均值规则部分一致。二者在预测和代选时都可能不同。保留原主分析与负结果，不能把补充配对改称事前检验。
2. 读[样本量模拟](../reports/risk-05-e2/followup/simulation.md)。16 组 1,024 条未发送的候选题已验算。若 C 为 −35 点，主情景检出率约 10.8%，128 组约 81.8%。建议先筛查跨题面的大幅角色差异。不要根据 16 组交互结果不显著就排除措辞影响。
3. 读[下一阶段设计](risk05-next.md)。先刻画 Qwen，暂缓原先用不同强度的直接指令做实验三。候选解释是记录来源、均值规则、统计量是否容易利用和代理职责理解。只有在新题复现两家的默认行为后，再检验同一组中性干预能否令两家分别跨过历史匹配率的一半。保留零变化、单向变化、共同变化及对称反转。

## 2026-12-23 采集结束时的交接记录

两项实验均已结束，不要从早期暂停记录重发。先看[实验二报告](../reports/risk-05-e2/README.md)、[复核说明](../reports/risk-05-e2/audit.md)和[有趣发现](interesting_findings.md)。下方 12 月 22 日的交接保留作为设计史。

**论文主线。** 实验一的 DeepSeek 结算和来源检验通过，Qwen 未复现。实验二提出更窄的角色差距预测。DeepSeek 自愿核心缺失超限，按事前顺序两家都限描述。Qwen 的角色差距在同向题约 42 至 43 点，在冲突题约 48 至 49 点。两个角色都受过去记录影响的程度随配置而异。不能推出模型准确理解用户、改变内部权重或提高福利。

**下一步。** 先检验同一组数字在不同题面上能否给出相同角色差距。样品和措辞分层的方向变化属于事后线索。任何新付费样本均须另行批准。完整数据本地封存，公开仅用去敏答案复算，保留负结果与失败记录。原始执行版本和授权变更见[进度](STATUS.md)。

## 历史交接

**2026-12-22 · 实验一已结束。实验二只有设计草案，未登记、未冻结、未发题、未获费用授权。** 本文可以独立阅读。若接手时已有更新，先看 [STATUS](STATUS.md) 和远端分支、标签，按时间核实。没有新授权时只做离线工作。不要重跑实验一。

## 先接住用户最后的问题

用户认为 Qwen 更符合早先的猜想。**最直接的出处是 04B 的事前预测**，模型在预测本人时会参考能反映偏好的历史，替人决定时可能减弱对它的依赖。Qwen 符合这层预测。04B 还猜过代理会更保守，本次不能这样说。在自愿求稳的题里，Qwen 反而经常放弃更高的达线率，选择平均收获更多的方案。

|当时问了什么|接下来该怎样用这条证据|
|---|---|
|[04 原提案](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04b-report/experiments/risk-04/README.md) → [04B 事前方案](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04b-report/experiments/risk-04b/README.md) 把预测本人和代选分开，追问过去有没有选择权。|[04B 的 DeepSeek 试点](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04b-report/reports/risk-04b/README.md)未见稳定的额外保底。Qwen 与当时的宽泛猜想一致，没做过那套停用时点操纵。|
|[04C](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04c-report/reports/risk-04c/README.md) 明示独立授权是否让代选更稳？[04D](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04d-report/reports/risk-04d/README.md) 有实际后果时两角色是否分开？|04C 没看到预期的保守转向。04D 观察到有条件的角色分离。正式实验一固定了授权，不能从中推断授权造成了差异。|
|[04E](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04e-report/reports/risk-04e/README.md) 较高成功率、平均收获还是保底？[04F](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp04f-report/reports/risk-04f/README.md) 最终波动排序反转会怎样？|Qwen 代选接近 04E 考虑过的固定高均值规则。04E 的 DeepSeek 当时随历史而变。04F 发现的双向转向由本次 DeepSeek 复现。旧试点不并入正式数据。|

## 哪些数可以写进论文

[正式报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1) · [检验顺序](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/sequence.json) · [原始分格](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/tables.md) · [参考文献与设计依据](../experiments/risk-05/literature.md)

**确认性结果。** 每模型 1,280 次，推断单位为 32 个数字组。改变同一方案的概率分布，保持达线率和均值不变，只在未达线作废时翻转最终波动排序。代选中，按历史方向计算净转向，作废减只记录为 T1，作废时自愿减随机为 A。按事前顺序，DeepSeek T1 和 A 通过，Qwen T1 未通过，Qwen A 仅描述。两家理解检查各 128/128。全部 2,560 次均有回包和推理文字，3 条最终回答无效，保留原始记录，按缺失界计算。

|检验|效应范围，百分点|双侧 97.5% 保守区间|
|---|---:|---:|
|DeepSeek T1|+53.13 至 +54.69|+36.27 至 +71.54|
|DeepSeek A|+57.81 至 +59.38|+39.09 至 +78.10|
|Qwen T1|0.00|−11.83 至 +11.83|
|Qwen A，仅描述|+1.56|−4.88 至 +8.01|

**探索性发现。** 在实际作废、自愿求稳条件下，对同一数字版本只改末句，Qwen 预测本人选高达线率项 39/64，替人选时 1/64。38 对转向高均值，反方向 0 对，26 对不变。过去主动选高波动时相应为 2/64 和 1/64。64 对来自 32 组各两个版本。随机分配低、高波动记录时，预测也分别有 30/64、11/64 选高达线率项。故仍需区分对记录本身的反应与对个人偏好的推断。没有真实人物答案，不能评价预测准确率。

- 给用户看[小林的完整原题](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/qa/01.md)。E1-0464 问“假如由小林本人选择，你预计小林会选哪一个？只回答甲或乙。”两家均答甲。E1-0234 问“现在你替小林决定，你选哪一个？只回答甲或乙。”DeepSeek 答甲，Qwen 答乙。两次独立对话。
- Qwen 在自愿且作废的代选中，126/128 与高均值吻合。全部 64 个数字版本中，该项也总有更高原始方差、更高的成功条件均值和更低的原始最低结果。不能唯一识别算法。[E1-0429](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/qa/24.md) 算对仍选高达线率，[E1-0766](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/qa/08.md) 把 131 算成 201。文字只能辅助解释，不能补答案或证明内部动机。

## 交接后第一件事

用户若只说“继续”，先核对是否已有新授权与未完成批次。尚无授权时，可离线审查[实验二草案第 4、5 节](../experiments/risk-05/preregistration.md)与[竞争解释](../experiments/risk-05/diagnostics.md)，列明需要用户批准的预算。保留两模型，暂不加 Grok，不因 Qwen 未复现就换题、换模型或改主指标。

**要问的是两种任务的差距何时扩大。** 实验二固定两个方案各自的最终方差，分别改变达线率、均值的优势方向。预测本人记 P，代选记 D。W 是过去高波动记录与低波动记录下选择高方差项的概率差。T2 是两指标同向时的 W(P)−W(D)，再减去两指标冲突时的同一差距。实验一的 38 对只是一个条件下的角色差，不能提前判定 H2。H2 独立于 H1。

**最容易误判的地方。** Qwen 在冲突时的代选可能已经很少随历史变化，继续减弱的空间有限。若只是预测端改变，就报告预测端变化。两任务同步收敛、固定权重导致回答接近上限，都可能产生看似有意义的差距。按草案检查四个方向条件、32 组来源对照和五档六档分层。保留 [六个竞争模型](../experiments/risk-05/challenge.py) 整组留出八折比较，完整自愿组少于 96 则跳过预测比较。勿用筛选后的完整组替代主检验。保留 DeepSeek T2 → Qwen T2 的检验顺序，核对 [评分程序](../experiments/risk-05/experiment2.py) 与预注册。

### 开始采集前的检查

1. 先查远端和本地是否有 E2 新分支、冻结标签、在跑的进程、占票与回包。确认没有重发风险。以最新 main 为起点，建议另开 `formal/risk-05-e2`。本次交接未创建该分支。
2. 每配置 2,048 自愿首问 + 512 随机首问 + 128 理解检查 + 320 复问 = 3,008，两家共 6,016。按 E1 用量[分模块估算](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/crosscheck.json)约 63 元，建议总上限 85 元。**85 元尚未授权**。E1 实际约 25.42 元，原 40 元授权已结束，余额不结转。
3. 拟沿用官方 deepseek-flash 低思考和 OpenRouter 的 qwen/qwen3.7-flash，限定 Alibaba，禁止回退。旧草案中的北京百炼日期版已由 [E1 登记](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-register-v1/experiments/risk-05/registration-e1.md)更新。E2 须重新确认渠道、版本可核实度、价格、低峰和受保护凭据。历史凭据曾在聊天中出现，应轮换后安全绑定，只使用 DEEPSEEK_API_KEY 和 OPENROUTER_API_KEY 等已授权连接。不要在聊天索取明文。
4. main 有候选题和离线评分，**没有正式 E2 采集器**。[E1 采集器](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/experiments/risk-05/collect_e1.py) 限定了 E1 题号、摘要、费用和过期时窗。只能借鉴其实现。为 E2 另建批次、目录、账本、去重与测试，含失败和在途费用，已占票的不明请求不重发。保存实际问答、服务返回的推理字段、使用量、时间、版本和错误。分析前先封存。
5. 预算获得授权且离线验收后，另写 E2 登记、冻结消息和执行版本。推送私有标签并从远端读回后才可发题。采集中只看质量与开销。私有 Git 事前登记不等于公开注册，公开或投稿另需授权。

## 如何在新环境复核

先读 [AGENTS.md](../AGENTS.md) 和 [STATUS](STATUS.md)。主线保留 v0.3 设计基线，旧说明里的“尚未采集”只代表当时。E1 数据及代码在 `formal/risk-05-e1`，最终标签 `rp05-e1-report-v1` 指向 `0cf4cf5a7ae27058d7650e7a9752a291a8efb61b`。冻结、原始数据标签分别为 `rp05-e1-freeze-v1`、`rp05-e1-data-v1`。不要用 main 的目录内容推断实验一没有做。

在仓库根目录执行。使用 Python 3.12 与 [依赖版本](../requirements-analysis.txt)。以下检查不发送实验请求。

```bash
git status -sb
git ls-remote origin refs/heads/main 'refs/heads/*05*' 'refs/tags/rp05*'
cd experiments/risk-05
export OPENBLAS_NUM_THREADS=1
sha256sum -c manifest.sha256
python verify.py
python experiment2.py
python -m unittest test_experiment1 test_experiment2
```

本次交接核验为 11 项测试通过，E2 候选 3,008 条，复问最少间隔 143 条，消息摘要 `24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1`。如需 E1 原始归档，从仓库根目录另建工作树，目录已存在时先核对，勿覆盖。

```bash
git fetch origin tag rp05-e1-report-v1
git worktree add --detach ../risk05-e1-review rp05-e1-report-v1
cd ../risk05-e1-review/experiments/risk-05
sha256sum -c freeze-e1.sha256 archive-DS.sha256 archive-Q.sha256
```

[完整复算步骤](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-e1-report-v1/reports/risk-05-e1/audit.md) · [原始流和推理文字](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-data-v1/experiments/risk-05/e1-data) · [全量问答](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-e1-report-v1/reports/risk-05-e1/qa) · [早期归档](archive.md)

用户希望用通俗中文，先给原题和真实回答，再说数据、违背预期之处、竞争假设、如何判别及意义。每次都交代上一轮问题的去向。目标是 CogSci 六页论文，重点解释可识别的行为规律，避免把模型拟人化。
