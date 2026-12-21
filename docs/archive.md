# 历史资料

[完整归档分支 archive/pre-focus-05](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/archive/pre-focus-05) 与 [只读参考版本 rp05-design-v0.1](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-design-v0.1) 指向同一份重整前项目，提交 7fc8495。包含当时 main 的全部历史、之后的 70 个提交及全部 1,899 个跟踪文件。原有分支、试点和标签均保留。主线现在只维护研究 05。历史统计只在主线留下用于复算功效和费用的[匿名汇总](../experiments/risk-05/pilot_summary.json)。

|想找什么|固定入口|
|---|---|
|Caraco、能力筛查、旧正式实验、预测人类、风险感知系列|[原项目总目录](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-design-v0.1/README.md) · [完整进度](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-design-v0.1/docs/STATUS.md)|
|早期工作习惯与各轮问题|[项目记忆](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-design-v0.1/AGENTS.md) · [全部 38 条研究复盘](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-design-v0.1/docs/interesting_findings.md)|
|试点原文、回包、分析脚本|[实验目录](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-design-v0.1/experiments) · [逐轮报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-design-v0.1/reports) · [早期资料](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-design-v0.1/results)|
|旧 main 当时的版本|[main-before-risk05](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/main-before-risk05)，提交 44d1773|

如需重跑旧分析，建议用单独工作目录保留其原始路径。例子只建立历史工作区，不触发模型请求。

```bash
git fetch origin --tags
git worktree add --detach ../energy-history rp05-design-v0.1
```

若需恢复旧 main，同样从 main-before-risk05 建新分支核对后合并。避免覆盖后续工作。旧模型授权和旧预算不会随历史版本恢复。
