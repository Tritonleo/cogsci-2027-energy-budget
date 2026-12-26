# K v5 预实验 · 离线复现和交接

本包用于复核与合并。**无需密钥，无需联网，不再发题。** 结果是在 2026 年 12 月 26 日对两个官方配置做的预实验。复现指从封存的脱敏观察重算数字。再次调用在线模型既会付费，也不保证得到相同答案，不属于复现步骤。

## 1　从哪里开始

阅读 [中文报告](README.md)，再用浏览器打开本地 [逐题阅读器](reader.html)。可以单独筛选自由预测、条件判断、检查、复问、C 组、两家有效分歧和有缺失的位置。黄色标记仅帮助阅读，原始消息为纯文本。两家同题独立会话，题号、条件名称、参考方向和其他模型回答均未发送给模型。

以下命令在仓库根目录运行。独立 ZIP 解压后，先进入其中的 offline 目录，使用 Python 3.10 或更新版本，不加 -O。离线复算只用标准库，运行时不需要原仓库的 .git 目录或 work 目录。

```sh
python3 -B experiments/risk-05/menu_c/kpilot/reproduce.py
python3 -B experiments/risk-05/menu_c/kpilot/audit_results.py
python3 -B experiments/risk-05/menu_c/kpilot/reader.py
python3 -B experiments/risk-05/menu_c/audit_kdistance.py reports/risk-05-k-distance/data
```

第一步复核冻结清单和 64 个请求体，再按原评分函数重算导出表，结果须逐字节相同。第二步独立使用 CSV、Decimal、题面和参照矩阵核对两个阶段的金额、每条答卷、检查、配对、缺失与四题判据。第三步从脱敏记录重建 HTML 并逐字比对。第四步从中文原文重建各方案与选择关系，重验 384 种自选组合、原题复问和三套预测。每步须正常退出。

若想自行写出新表，以下命令仅写入尚不存在的新目录，不覆盖已交付文件。

```sh
python3 -B experiments/risk-05/menu_c/kpilot/reproduce.py reports/risk-05-k-v5-pilot/data verified-tables
python3 -B experiments/risk-05/menu_c/kpilot/reader.py verified-reader.html
```

## 2　输入和输出

|文件|内容|
|---|---|
|[登记](../../experiments/risk-05/menu_c/kpilot/registration.md)、[清单](../../experiments/risk-05/menu_c/kpilot/freeze.sha256)、[续跑补充](../../experiments/risk-05/menu_c/kpilot/restart.md)|登记先于发题，续跑补充晚于第一阶段、早于第 25 问。冻结清单不含事后程序。|
|[排程](../../experiments/risk-05/menu_c/kpilot/schedule.jsonl)、[提示](../risk-05-k-distance/data/messages.jsonl)、[预测](../risk-05-k-distance/data/predictions.csv)|每个全局位置映射到本家题号。每两项是同一题，轮流先发。两家合计 56 种不同请求体，另有 8 次计划复问。|
|[observations.csv](data/observations.csv)、[closure.json](data/closure.json)|离线分析的唯一实测输入。64 个计划位置和原账本终态，不含思考文本、原始回包、服务请求标识或密钥。时间为北京时间。|
|[items.csv](data/items.csv)|一行一题，含完整系统消息和用户消息、三种参照、两家作答与状态。UTF-8 带 BOM。|
|[task_blocks.csv](data/task_blocks.csv)、[contrasts.csv](data/contrasts.csv)、[repeats.csv](data/repeats.csv)|一行对应配置和任务下的一个题组、同一人物的 0/1 版本对，或首答与复问。|
|[costs.csv](data/costs.csv)|64 个计划位置的单题 token、实际预留、费用估算、结算上界与累计值。空白费用表示无用量，不代表免费。|
|[summary.json](data/summary.json)|全部结构化评分。upper_micro 和 peak_micro 用百万分之一元。estimated_1e8 用亿分之一元。|
|[results.sha256](results.sha256)|报告及新增文件校验值。若 Git 客户端自动转换换行，请从 ZIP 的 offline 目录或使用 LF 换行的工作树复核。|

## 3　怎样分清答案、缺失与实验结论

- status 为 stop 时，仅接收正常结束且去掉首尾空白后为一个合法字的选择。length 表示截断，format 表示格式错，unsettled 表示未决，unsent 表示未发。后三者以及截断均以短横线占位。丙是题设允许的有效答案。
- 复问编号加 R，其余部分与首题一致。检查不计入 24 个首问。P 仅表示模型预测他人会选择什么，W 的答案依题设判别。P 与 W 是不同问题，不能把 P 的理论方向叫正确答案。
- 任务分表同时保留计划总量、有效量和各类缺失。“吻合”只计实际有效且相符的条目。对截断多的任务，必须带有效量阅读，不能从有效子集推论总体。汇总时忽略 n=0 的占位组。多种规则可同向。
- 先审查是否完成全批，再查每家质量、四题首答和两次指定复问。summary.json 的 eligible_pattern 必须为真，才可报告该配置达到了本轮关系模式。即便成立也不能识别唯一的偏好算法。卷内同时满足的判断不构成独立样本，未做显著性检验。

## 4　费用与执行复核

金额以人民币计。每题输入、输出分别乘单价再除一百万。缓存读按命中单价替换其对应输入价，默认五分钟缓存写入与常规输入同价。思考已含在输出用量中。当天为周六，DeepSeek 估算用空闲时段价，预算用高峰价。若无账单，公开价格折算与上界都不能称为最终扣款。

|每百万 token|普通输入|缓存读|输出|预留上界每问|
|---|---:|---:|---:|---:|
|DeepSeek 空闲估算|1|0.02|4|按下行预留|
|DeepSeek 高峰、无折扣预算|2|按 2 计|8|0.139264|
|Kimi 国内标准估算|13|1.3|68|预算时读按 13 计，预留 1.167360|

首段有 24 次已结算请求。中断点无在途请求，原账本逐项回放后只追加第 25 问起的记录。单路串行，每次先检查既往累计上界加下一项预留能否容纳于同一个 10 元上限。预留按 4,096 输入、16,384 输出计算。结算用真实 token 数乘保守单价，不叠加此前释放的预留。未决按原预留保留。运行阶段始终不因回答方向或耗时换题、改输出上限或补问。

受保护的原始流和账本在原工作区，未打包。归档时用冻结的 run.review 复核请求体、账本顺序、回包流、型号、唯一性、保守结算和终态。export_results.py 从这些私有材料仅提取允许公开的字段。公开包可完整核对脱敏记录到结果的计算，无法独立鉴别官方原始回包真伪，也无法核销账户最终账单。不要上传 work 或原始回包。
