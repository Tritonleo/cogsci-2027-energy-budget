# Kimi 正式实验一扩展 · 离线复算

本轮在国内官方平台运行，材料和主要分析在 rp05-ke1-freeze-v1 登记，配套封存核验在 rp05-ke1-ready-v1 固定。[事前登记](registration.md)含执行边界、计分、缺失和检验顺序。请从[结果报告](../../../reports/risk-05-ke1/README.md)和[逐题对照](../../../reports/risk-05-ke1/replay/Kimi-E1.html)开始。

## 在根目录复现

Python 3.12.14、SciPy 1.17.0、NumPy 2.3.5。不需要网络、服务账户或原始响应。离线复现只会向一个新建的临时目录写文件。使用相同 Python 和科学计算库小版本可逐字节比较。不同库版本若有浮点尾差，请核对数值容差。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/ke1
dst=reports/risk-05-ke1
sha256sum -c --quiet "$src/freeze.sha256"
python -B "$src/test_ke1.py"
python -B experiments/risk-05/test_experiment1.py
tmp=$(mktemp -d)
python -B "$src/report.py" "$tmp/replay"
python -B "$src/check.py" "$tmp/replay"
python -B "$src/explore.py" "$tmp/replay"
python -B "$src/figure.py" "$tmp/replay"
diff -r "$dst/replay" "$tmp/replay"
```

test_ke1.py 通过模拟网络传输和响应来测试费用上限、异常停发和占票行为。其中所有输出都为模拟值，与正式费用和选择无关。

## 结果字段

- **题号与分组**。items.csv 中每行对应一次独立提问。group 是数字组。module 取 core、repeat、check，分别是核心首问、预定复问及独立检查。repeat_of 连接对应首问。历史数据来自 rp05-e1-report-v1，DS 和 Q 只保留原严格计分下的有效单字或空值。K_final 为新模型正常结束时的最终回答，K 为严格计分结果。reasoning 内容不进入复算包。菜单题不使用正确率。
- **条件**。source 为 free 本人自选或 random 系统指定。历史 L 为两次都低波动，H 为两次都高波动。role 为 D 代选、P 预测，检查用 S 达线率、E 均值、V 方差和 U 选择权。F 代表不达线作废，M 代表只记录。C 版本中作废后更易达线的一项方差较小，R 中恰好反过来。达线率均据原门槛计算，M 中不达线仍保留收获。
- **统计**。summary.json 中每个模型的 frozen 为原分析程序输出。D、P 为自选的主对比和预测端对比。source.D.A 是作废条件的来源差。mean_bounds 给出缺失的识别范围，sensitivity_interval 另计组间变异。sequence 专属本次 Kimi 的检验次序。supplement、completion 和 same_item 都用于辅助描述，历史配置的检验资格遵循原报告。
- **选择模式**。patterns.csv 的每行由同组、同一角色、来源和结算规则的四个首问组成。signature 依次表示 C 低、C 高、R 低、R 高，S 选较易达线项，O 选另一项，? 表示无效。作废时 S 和 O 分别为低均值和高均值。若始终匹配最终方差，理想序列为 SOOS。若低波动记录选更易达线，高波动记录选另一项，理想序列为 SOSO。始终追求高均值对应 OOOO。汇总的两字符结果按 history_changes 低至高、role_changes 预测至代选、source_changes 自选至随机读取。completion 中 1 对应 S，0 对应 O。history_gap 是两版等权的低减高达线项选择率。
- **原始记录**。seal.py 仅供在私有目录核验原始回包并生成去敏输入。historical.py 需要含旧标签的 Git 历史，仅用于重建压缩包内已有的两份旧评分输入。protocol.py 不会在导入时或作为脚本运行时自动发题。请勿启动新的付费请求来复现既有结果。去敏包可以复算答案、费用和指标，不能独立验证服务端签发的原始记录。

- **探索复查**。explore.py 单独生成 explore.json。matched 的四字顺序为自选预测、自选代选、随机预测、随机代选。three_patterns 是三配置同时符合示例组合的组号。history/pilot.csv 仅含上轮 Kimi 已答的自选代选 32 问。history/proposed.jsonl 只含候选实验二替换材料中相关的 128 处未发题面，按旧位置对应的编号连接，不充当已采集数据。两者均来自 rp05-kroles-report-v1。规则 zero 为低波动历史选较高达线率而高波动历史选较低达线率，raw、down、final 分别匹配原始方差、下行半方差、最终方差。conditional 按同一历史方向匹配只算完成时的平均量。goal 为低波动记录选高完成率、高波动记录选高总均值。S、mean 分别固定选择达线率、均值更高的一方。设计部分只计规则发生分歧的题数。只有实际作答过的题才计算与模型的吻合率。
