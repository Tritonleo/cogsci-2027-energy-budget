# CogSci K 版 568 问 · 提前停发封存包

从 [正式报告](REPORT.md) 和 [全文题答](questions.md) 开始阅读。

- [预先冻结的方案](protocol/LOCK.md) 以及 protocol/input 内的计划表、完整材料、旧参数、官方价格摘录。附属的 PREREG.md 为前版统计草案，实际执行以 LOCK.md 和其中指明的 K 版题单为准。input/SHA256SUMS 是上次设计包的历史校验记录；本包核对使用根目录的 SHA256SUMS。
- results/questions_answers.csv 为 568 行全计划题答，含 326 个有效终答、4 个未决和 238 个未发位置。answers.csv 不带重复题面。costs.csv、budget.csv、completion.json、unresolved.csv 分别为逐项费用、合计、终止与中断审计。private_seal.txt 仅含私有档案清单的校验值。所有文件均不提供原始流或服务回执号。
- effects.csv、groups.csv、strata.csv 为预注册效应、分组和分层。lo_pp 和 hi_pp 是全计划缺失界限，ci_lo 和 ci_hi 是同组重抽包络。p 为未调整值，holm 为校正后值。C_A 采用 h1 变化减 h0 变化再除以 2，变化方向均为 A1 减 A0。C_B 是 B0 减 B1。cells.csv、pairs.csv、repeat.csv 为分格计数、逐对复问和换答率。
- first_round_* 为中止后探索性首轮对照，仅作描述。counts 与 pairs 中的 changed/change 指干预前后不同，和 repeat 表中的原样复问换答区分。B 操纵提高最低收益并降低中间档，两者合计不变。
- analysis/ 为数据分析和封存代码。protocol/ 还含历史单次采集器，禁止重启本批。此包没有 Git 工作区、私有目录、密钥或远端。仅复算时不运行采集器。归档代码 archive.py 和 seal.py 依赖本地受限原始记录，不能从脱敏包恢复原始流。

## 只读复现

运行环境 Python 3.12、NumPy 2.3.5。解压后在含本文件的目录运行，无需密钥、网络或新服务请求。replay 在临时目录重算所有统计派生表并与封存版本逐字节比对，再核对题面与预算。check 只测合成输入。不同 NumPy 版本若浮点格式不同可能影响文件级比对。

```sh
sha256sum --check --quiet SHA256SUMS
python3 -B analysis/check.py
python3 -B analysis/replay.py
```

本地 Git 历史见随包提供的 k568-local.bundle。预先冻结标签 rp05-k568-local-freeze-v1，异常终止封存标签 rp05-k568-local-stop-v1。均未同步 GitHub。本文件只在已审查的用户交付包内流转。
