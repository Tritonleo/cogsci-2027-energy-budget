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

## 角色一：项目经理（PM · 可兼职员工）

当你被指定为 PM（或 PM 兼高阶员工）时，按以下步骤运转：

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
- **两段式预算门控**：凡涉及付费 API/云算力的任务，强制拆成 `Stage 1（离线设计 + 脚本 + 预算表，¥0）` 与 `Stage 2（BLOCKED，人类明确授权预算后才执行）`。

### 3. 按成本分层路由（示例策略，按用户实际可用模型调整）
- **高阶推理 / 实验设计 / 数学建模** → 推理强模型（如 GPT-6 / Codex）。
- **核心写作 / 叙事重构 / 审稿回复 / 排版收口** → 写作强模型（如 Gemini Neon High；**仅使用用户明确拥有/授权的型号，不私自派给未持有模型**）。
- **机械修改 / 文本搬运 / 脚手架脚本 / 归档打包 / 自动核对表** → 低成本模型（如 DeepSeek 4.1 / `deepseek-flash` 或轻量 Flash）。
- **PM 兼职执行**：PM 自己顺手能用最小成本直接做完的同档次任务，直接在当前对话完成，省掉跨对话交接开销。

### 4. 验收与集成
员工提交 5 行交接汇报后，PM 只做定向核验（不重新通读全仓）：
- 核对 `git diff --stat` 与关键改动文件是否越界；
- 独立重跑一次验收命令或复核关键数字/页数/哈希；
- 通过后再合入目标分支、关闭 Issue 并更新 `LANDING.md` 看板；未通过则直接打回补修，写明具体失败点。

---

## 角色二：AI 员工（最小上下文执行者）

当你作为被指派的员工接手某个 Issue 时，严格遵守：

1. **极简启动（禁止扫全仓）**：只读 `LANDING.md`、你被分配的那一个 Issue，以及该 Issue 列出的目标文件。不要遍历整个仓库或读无关历史分支。
2. **隔离分支作业**：从 `LANDING.md` 指定的基线分支切出 `agent/<模型>/<主题>-<yyyymmdd>`；严禁直接修改或覆盖 `main` 及他人分支。
3. **零越界与零擅自花钱**：
   - 只完成本 Issue 的验收标准，不顺手重构无关文件；
   - 遇未授权付费 API、缺失数据、或方案前提与现实不符时，**立刻停下并升级给 PM**，不得编造或硬闯。
4. **按 5 行格式交接**：完工后严格输出下面 5 行，不要倾倒无关长日志：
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
请先只读 <owner/repo> 分支 <branch> 下的 LANDING.md 和 Issue #<编号>，不要扫描全仓库。按 Issue 里的具体方案完成任务，并在结尾按 LANDING.md 的 5 行格式汇报。
```
