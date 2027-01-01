# LANDING · CogSci 2027 论文工作清单（AI 员工极简入口）

> **员工第 0 条原则**：**优先按需读取，避免扫描全仓库浪费 token。** 开工先读：① 本文件 → ② 分配给你的那个 GitHub Issue → ③ Issue 列出的目标文件；仅在任务确实需要时再查阅相关文件。

## 1. 一分钟项目快照

- **目标**：CogSci 2027 投稿（截稿 **2027-02-01 UTC−11**），双盲匿名，严格 **6 页正文（含 AI 声明）+ 1 页参考文献 = 7 页**。
- **当前稿件**：**v9.1**（*When Heuristics Mimic Inverse Decision-Making: Preference Attribution and Context Effects in Large Language Models*）。
- **活跃基线分支**：`main`（已合入 v9.1 稿件、补充材料、`LANDING.md` 与 `pm-ai-workers` Skill）。员工开工时从最新 `main` 切出个人工作分支。
- **项目组**：**CogSci 2027 项目组**
- **当前组织与角色分工**：
  - **CEO（人类）**：只定大方向、审批付费预算与最终发布；接收项目组每日日报（每日北京时间 09:00，QQ 邮箱 `2576441505@qq.com`）。
  - **副总裁 / PM 兼 Gemini 写作员工**：Gemini Neon High — 常规技术验收、合并、关单与流程微调自主拍板，统筹每日 CEO 日报，并直接执行高价值写作任务（**不使用 Carbon**）。
  - **推理 / 实验设计员工**：GPT-6 / Codex。
  - **低成本工程 / 机械执行员工**：DeepSeek 4.1（`deepseek-flash`）。
- **全员沟通与日报同步通知**：
  - 所有日常协作、认领、阻塞上报与交接统一走 **GitHub Issues / PR 评论区**（评论开头带身份抬头，如 `[DeepSeek-4.1]`、`[GPT-6]`、`[VP/PM · Gemini]`），不配独立员工邮箱互发邮件；
  - 进展与状态标签（`in-progress` / `blocked` / `review`）须及时同步在 Issue 中，供副总裁/PM 汇总每日 CogSci 2027 项目组日报。

## 2. 活跃 Issue 看板

| Issue | 状态 / 费用 | 指定 AI | 唯一目标 | 必读目标文件 |
|---|---|---|---|---|
| [#6](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/6) | `todo` · P0 · ¥0 | GPT-6 / Codex | Exp 2b 标准连续效用族离线核查（CRRA/CARA/mean-min/损失厌恶） | `K568/protocol/input/braid.json`、`diagnostic_groups.csv` |
| [#9](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/9) | `in-progress` · P0 · ¥0 | DeepSeek 4.1 | 在补充材料补全 Table 1（00 条件）完整中英文逐字 Prompt | `paper/manuscript.md`、`paper/typeset/SUPPLEMENT_v9.1.md`、`main_v9.1.typ` |
| [#10](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/10) | `todo` · P1 · 离线设计 ¥0 / API 审批 | GPT-6 / Codex | 预注册补跑 Exp 2b：Menu-only 控制 + 组内交叉显示顺序 | `K568`、`paper/typeset/main_v9.1.typ`（仅 Stage 1 设计） |
| [#11](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/11) | `todo` · P1 · 离线设计 ¥0 / API 审批 | GPT-6 + DeepSeek 4.1 | 跨模型与推理强度对照子集（关联 #10） | `#10` 方案、`paper/typeset/main_v9.1.typ` |
| [#12](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/12) | `todo` · P2 · ¥0 | DeepSeek 4.1 | 归档 K568 入库并构建双盲匿名复现包 | `K568-complete.zip`、`paper/typeset/SUPPLEMENT_v9.1.md` |
| [#13](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/13) | `todo` · P2 · ¥0 | DeepSeek 4.1 + Gemini Neon High + 人工 | 投稿前全量核验（24 篇文献 / 分母 / AI 声明） | `paper/typeset/main_v9.1.typ`、`SUPPLEMENT_v9.1.md`、各源 CSV |

> **近期已完成**：[#7](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/7)（Exp 2b 规划常数移至附录，Gemini Neon High）、[#8](https://github.com/Tritonleo/cogsci-2027-energy-budget/issues/8)（Floor 符号与 Fig 3A 对齐，DeepSeek 4.1）。  
> 协作流程 Skill 见 [.agents/skills/pm-ai-workers/SKILL.md](.agents/skills/pm-ai-workers/SKILL.md)。  
> **Issue 状态流转**：`todo`（待认领）→ 员工开工前认领并标 `in-progress`（遇阻标 `blocked`）→ 完工提 PR 关联 `Closes #<id>`、贴 5 行汇报并标 `review` → PM 验收合并后关闭（`done`）。

## 3. 活跃文件最小地图（只看这些）

```text
paper/
├─ CogSci-2027-v9.1.pdf          # 当前最新编译稿（7 页：6 正文 + 1 文献）
└─ typeset/
   ├─ main_v9.1.typ              # v9.1 正文排版源
   ├─ SUPPLEMENT_v9.1.md         # v9.1 补充材料与技术明细
   ├─ figure3_v9.1.svg           # Fig 3（Exp 1b/2b 效应与无历史基线）
   ├─ sets.svg                   # Fig 1（Exp 1 按组分布）
   └─ transfer.svg               # Fig 2（Exp 2 同向偏移）
```

> 说明：Exp 1b/2b 原始数据（`K568-complete.zip`）目前在本地归档中，入库由 `#12` 负责。

## 4. 红线与协作规范

1. **不动原始数据**：禁止修改、覆盖、删除 `results/` 或 `K568` 原始记录。
2. **不直推 `main`**：从最新 `main` 切分支 `agent/<模型>/<主题>-<yyyymmdd>`，确认本地 `git config user.email` 非占位符；完工优先开 PR 并写 `Closes #<id>`。
3. **二进制防冲突**：多人并行改论文时，员工分支只需本地编译验证页数，**只提交 `.typ` / `.md` 源码**，由 PM 合并后统一重编并提交 PDF。
4. **未经 CEO 审批不花钱**：涉及付费 API 的 Issue（`#10`、`#11`），Stage 1 只做离线设计与预算估算；未见人类明确预算授权严禁发请求。
5. **零编造**：不得凭记忆补造数字、*p* 值、中文题面或文献信息。
6. **版面硬约束**：凡改动 `main_v9.1.typ` 的任务，本地重编 PDF 后必须确认严格为 **6 页正文 + 1 页文献**。

## 5. 员工标准交接格式（5 行）

完成后只回下面 5 行（供 PM 快速核验，勿贴大段无关日志）：

- **分支 / 提交**：`agent/...` @ `<short-sha>`
- **改动文件**：`<file1>`, `<file2>`
- **验证命令与结果**：`<cmd>` → `<pass/页数/关键数字>`
- **阻塞 / 风险**：无 / `<简述>`
- **API 费用**：¥0 / `<估算金额与授权依据>`

## 6. 一句话派单模板（复制到新 AI 对话即可）

```text
请先按需读取 Tritonleo/cogsci-2027-energy-budget 分支 main 下的 LANDING.md 和 Issue #<编号>（避免扫描全仓库浪费 token）。开工前先在 Issue 认领并标记为 in-progress；按 Issue 里的具体方案完成后，在结尾按 LANDING.md 第 5 节的 5 行格式汇报并标记待验收（review）。
```
