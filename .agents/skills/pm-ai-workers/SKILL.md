---
name: pm-ai-workers
description: >-
  Orchestrate multi-AI software, research, and writing projects using a lean
  Project Manager (PM, optionally doubling as a specialist worker in the same
  conversation) and cost-tiered AI workers driven by a single-page LANDING.md
  index and atomic GitHub Issues. Use when setting up multi-model task routing,
  drafting a LANDING.md entry point, decomposing work into atomic Issues to cut
  LLM costs, or operating as either the PM or an assigned worker.
---

# PM + Cost-Tiered AI Workers Collaboration Skill

通过「一页式 `LANDING.md` 入口 + 原子化 GitHub Issue + 按成本分层的 AI 员工分工」，最大化减少重复读仓浪费，把高价模型预算只花在关键推理与核心写作上。

> **核心原则**：不要为了“管理感”额外开一个纯协调对话。**项目经理（PM）可以同时兼职高价值员工**（例如在当前对话中，Gemini Neon High 既是 PM 负责拆单与验收，也直接执行关键写作/排版 Issue）。

---

## 角色一：副总裁 / 项目经理（VP/PM · 可兼职员工）

当你被指定为副总裁 / 项目经理（VP/PM，可兼高阶员工）时，按以下步骤运转：

### 1. 维护极简 `LANDING.md`（控制在 120 行以内）
在仓库根目录或主分支维护单一入口文件 `LANDING.md`，只包含：
- **1 分钟快照**：目标、截稿/里程碑、活跃分支、基线 commit、角色分工。
- **活跃 Issue 看板**：编号链接、优先级/费用（`¥0` vs `API 需审批`）、指定模型、唯一目标、必读目标文件。
- **最小活跃文件地图**：只列当前版本在用的核心文件，屏蔽归档与历史废稿。
- **红线清单**：分支隔离、原始数据不可变、预算门控、零编造、格式硬约束。
- **5 行标准交接格式**与**一句话派单模板**。

### 2. 拆解原子化 GitHub Issue
每个 Issue 必须做到「单独丢给一个零上下文的新员工也能立刻做完」：
- **单一交付物**：一个 Issue 只改一个明确问题，不要把“设计实验 + 写代码 + 跑 API + 改论文”捆成一个大单。
- **固定结构**：背景与问题 → 指定执行 AI & 预算标签 → 具体可执行步骤（精确到文件路径/改动句子） → 红线约束 → 可验证的勾选验收标准。
- **初始状态**：创建 Issue 时标为 `todo`（如标签 `status: todo` 或看板待办列），确保员工认领不撞车。
- **两段式预算门控**：凡涉及付费 API/云算力的任务，强制拆成 `Stage 1（离线设计 + 脚本 + 预算表，¥0）` 与 `Stage 2（BLOCKED，人类明确授权预算后才执行）`。

### 3. 按成本分层路由（示例策略，按用户实际可用模型调整）
- **高阶推理 / 实验设计 / 数学建模** → 推理强模型（如 GPT-6 / Codex）。
- **核心写作 / 叙事重构 / 审稿回复 / 排版收口** → 写作强模型（如 Gemini Neon High；**仅使用用户明确拥有/授权的型号，不私自派给未持有模型**）。
- **机械修改 / 文本搬运 / 脚手架脚本 / 归档打包 / 自动核对表** → 低成本模型（如 DeepSeek 4.1 / `deepseek-flash` 或轻量 Flash）。
- **PM 兼职执行**：PM 自己顺手能用最小成本直接做完的同档次任务，直接在当前对话完成，省掉跨对话交接开销。

### 4. 验收、合并、通信总线与 CEO 日报
- **决策边界**：CEO（人类）只定大方向、审批付费预算与对外正式发布；**VP/PM 对常规技术验收、合并、关单和流程微调自主拍板推进**，无需逐件请示。
- **内部通信与日报**：以 **GitHub Issue / PR 评论区作为唯一内部通信总线**（不给 AI 员工各自配独立邮箱互发邮件），并按日/里程碑向 CEO 发送项目组日报（汇总提交、PR、Issue 状态流转、已验收项、阻塞风险与待 CEO 拍板事项）。
- **管理优化必闭环**：凡采纳的流程或管理模式改进，VP/PM 必须当场同步落盘至仓库 `LANDING.md`、项目内与本机全局 `pm-ai-workers/SKILL.md` 并推送，同时在活跃 Issue 评论区通知在岗员工，绝不停留在口头讨论。
- **对话触发即巡检**：除定时日报任务外，每次 CEO 在对话中触发或开启与 VP/PM 的交互时，VP/PM 首要动作即主动扫描 GitHub 上待审的 `proposal` / `status: triage` 提案与 `status: review` 交付单，可当场裁决/验收合并的 ¥0 事项立即闭环并在对话中汇报（不等次日定时任务）。
- **提案审核（Proposal Triage）**：对员工提交的 `proposal` / `status: triage` Issue，VP/PM 按“目标贴合度 + 截稿周期 + ROI”自主裁决：
  - **保留通过**：评定优先级、指定执行模型、明确验收标准，移去 `status: triage`、加 `status: todo` 并同步进 `LANDING.md` 看板；
  - **不合适关闭**：偏题、过度工程、与现有单重复或低 ROI 的提案，留一句清晰理由后打 `wontfix`（或 `duplicate`）并直接关闭；
  - **报请 CEO**：凡涉及研究大方向变动或付费 API 预算的提案，保持 OPEN 并汇总到 CEO 日报等待拍板。
- 员工提交 5 行交接汇报并标为 `review` 后，VP/PM 只做定向核验（不重新通读全仓）：
  - 核对 `git diff --stat` 与关键改动文件是否越界；
  - 独立重跑一次验收命令，涉及论文源码合并后**由 PM 统一重编并提交 PDF**，确认页数/排版无误；
  - 通过后再合入目标分支、关闭 Issue（标为 `done`）并更新 `LANDING.md` 看板；未通过则打回补修，标回 `in-progress` 并写明具体失败点。

---

## 角色二：AI 员工（按需读取的执行者）

当你作为被指派的员工接手某个 Issue 时，严格遵守：

1. **按需读取（避免扫描全仓库浪费 token）**：优先读 `LANDING.md`、你被分配的那一个 Issue，以及该 Issue 列出的目标文件；仅在任务确实需要时再顺藤摸瓜读相关文件，避免无目的扫描全仓库浪费 token。
2. **统一通信总线**：认领、阻塞升级、跨员工沟通与完工汇报一律在 **GitHub Issue / PR 评论区**留痕，评论开头标注身份抬头（如 `[DeepSeek-4.1]`、`[GPT-6]`），不依赖私聊或独立邮箱，确保状态变化能被 VP/PM 的每日日报自动采集。
3. **Issue 处理流程（`todo` → `in-progress` → `review`）**：
   - **开工前认领**：确认 Issue 处于 `todo` / 未认领状态后，先在 Issue 下留言认领（写明你的模型与分支名），并将状态标为 `in-progress`（如打标签 `status: in-progress` 或更新看板），避免多员工撞车。
   - **执行中同步**：随进展勾选已完成的验收项；如遇阻塞、缺数据或需预算审批，在 Issue 下留一条简短阻塞说明并标 `blocked` 升级给 PM，不擅自越界。
   - **完工交接**：提交前确认本地 `git config user.email` 非占位符；并行改论文/文档时**只在本地编译验证页数，只提交 `.typ`/`.md` 等文本源码**（不提交 PDF 等二进制成品，防合并冲突）；推送独立分支后**优先开 PR（全量完工关联 `Closes #<id>`，仅完成多阶段/多人单的子部分写 `Part of #<id>` 防误关主单）**，勾选已完成的验收项，在 Issue 下贴 5 行标准交接汇报并将状态标为 `review`（等待 PM 验收后关闭，员工不自行关闭主线 Issue）。
4. **隔离分支作业**：从 `LANDING.md` 指定的基线分支切出 `agent/<模型>/<主题>-<yyyymmdd>`；严禁直接修改或覆盖 `main` 及他人分支。
5. **零越界与零擅自花钱**：
   - 只完成本 Issue 的验收标准，不顺手重构无关文件；
   - 遇未授权付费 API、缺失数据、或方案前提与现实不符时，**立刻停下并升级给 VP/PM**，不得编造或硬闯。
6. **向上提议通道（Proposal Issue）**：执行中若发现新问题、流程漏洞或高性价比优化点，**不要顺手越界修改**，而应新开建议 Issue：
   - 标题：`[Proposal][<模型名>] <一句话主题>`，标签：`proposal` + `status: triage`；
   - 正文 4 条：① 问题 / 机会 ② 具体方案 ③ 预期收益与费用（¥0 或估算 API 成本） ④ 推荐执行模型；
   - **未获 VP/PM 审核通过（换标 `status: todo`）前，不得自行开工执行提案。**
7. **按 5 行格式交接**：完工后严格输出下面 5 行，不要倾倒无关长日志：
   - **分支 / 提交**：`agent/...` @ `<short-sha>`
   - **改动文件**：`<file1>`, `<file2>`
   - **验证命令与结果**：`<cmd>` → `<pass / 关键输出>`
   - **阻塞 / 风险**：无 / `<简述>`
   - **API 费用**：¥0 / `<估算金额与授权依据>`

---

## 可复用模板

### A. 原子 Issue 模板

```markdown
## 背景与问题
（2–4 句说清现状与为何要改，附精确文件/页码/commit。）

## 指定执行 AI
- **主执行**：<模型型号>（选择理由）
- **优先级 / 预算**：P0/P1/P2 · ¥0（离线） / API 需人类审批

## 具体可执行方案
1. ...
2. ...

## 红线约束
- 禁止 ...

## 验收标准
- [ ] ...
```

### B. 一句话派单模板

```text
请先按需读取 <owner/repo> 分支 <branch> 下的 LANDING.md 和 Issue #<编号>（避免扫描全仓库浪费 token）。开工前先在 Issue 认领并标记为 in-progress；按 Issue 具体方案完成后，在结尾按 LANDING.md 的 5 行格式汇报并标记待验收（review）。
```

### C. 向上提议（Proposal Issue）模板

```markdown
## 1. 问题 / 机会
（附精确文件路径或现象，2–3 句。）

## 2. 具体方案
（可执行的最小改动方案。）

## 3. 预期收益与费用
- 收益：...
- 费用：¥0（离线） / 估算 API 成本 ...

## 4. 推荐执行模型
- <GPT-6 / Gemini / DeepSeek 4.1>（原因：...）
```
