# 交付包导航与只读复算

研究状态为**续采完成并封存**。先看本目录的 [单文件报告和全部可展开题答](K568-report.html) 或 [Markdown 报告](REPORT.md)。上一级目录里的 REPORT.md、questions.md、results、STATUS.md 保持 330 问停发时原貌，供核对，不代表最终状态。

## 索引

- [授权后运行修订](protocol/AMENDMENT.md) 保留事前写明的三项统计效应和执行偏离。原冻结见 [LOCK.md](../protocol/LOCK.md)，原计划表为 [568 个位置](../protocol/input/braid_568.csv)，本次 [242 次任务](protocol/dispatch.csv) 逐行匹配原请求体。旧阶段最后四笔未决没有收到终答。新的流水按首次尝试的原始计划编号递增。
- [全部尝试](data/attempts.csv) 共 572 行。index 为计划位置，rep 为该设计的原样复问轮次，attempt 为同一位置的服务请求尝试序号。batch 表示停发前或续采。对每笔未知费用保留最高预留，未强行补作零。费用表 [budget.csv](data/budget.csv) 中 T1、T2_before、T2_four、T2_238 是四段互斥的请求，后面三行为小计与总计。
- [补发合并](data/replacement/questions_answers.csv) 和 [只计首次派发](data/first_attempt/questions_answers.csv) 均为 568 个设计位置，保留中文问题、答案和顺序。两者只在 324、328、329、330 行有区别。首次派发视图完整纳入 331–568 的首次派发。所有原始响应标识和原始流另行受保护，未放入交付包。
- 两个目录下的 effects.csv 为效应及缺失界限，strata.csv 与 groups.csv 是分层及分组效应。cells.csv 为各格有效计数。pairs.csv 与 repeat.csv 记录原样复问。matched_pairs.csv 和 matched_summary.csv 区分原样复问、A、B、h 干预；比较使用同轮同组。time_pairs.csv 按首答与复问是否跨停发时段拆分。baseline_by_group.csv、baseline_contrasts.csv 是各组有无历史的比较。families.csv、conditional_models.csv 按事前网格作辅助条件似然评分，首次派发口径只纳入四条答案完整的区块。repeat_adjusted.csv 为探索性跨配对不同答率与同项原样不同答率的差，在每个数字组内先平均，再在模板内整组重抽。首尝试口径的辅助比较只取完整区块。
- 补发目录另外提供 diagnostic_groups.csv、diagnostic_summary.csv、reference_agreement.csv。比较三档收益更相似的配对时按收益绝对差和及对数绝对差和计算。X、Y 为研究者映射，模型只回答甲或乙。判断某种解释能复现多少个实答时，不将这些数值表述为真实人的预测正确率。
- 旧阶段保留私有响应流 329 份，本次 242 份，共 571 份。HTTP 503 没有响应流。脱敏包只附两份私有清单的校验值。上一级目录 Git bundle 仅含脱敏研究产物和源代码，无外部推送。

## 复算

Python 3.12.14 与 NumPy 2.3.5。无需联网、凭据或重新调用服务。在解压后包含 continuation 的项目根目录执行：

```sh
sha256sum --check --quiet SHA256SUMS
OPENBLAS_NUM_THREADS=1 python3 -B continuation/analysis/reproduce.py
```

程序独立核对两套统计的符号翻转 p 值、全部 16 种补全、消息、费用与调度。随后在临时目录重算两套统计和分格结果，并逐字节核对。不同 NumPy 或系统浮点版本可能有末位差异。不要运行任何 collect 入口。join.py 的原始封存步骤仅可在原受限目录完成；公开复算使用 data 下的逐题表。reader.py 是可选排版源，生成单文件 HTML 时需要本地 pandoc。

原冻结标签 rp05-k568-local-freeze-v1，原停发封存 rp05-k568-local-stop-v1，补发修订 rp05-k568-local-amendment-v1，完成标签 rp05-k568-local-complete-v1。所有版本只在本地 Git 中。
