# Q3A 可复核材料

[报告](../../../reports/risk-05-q3a/README.md) · [事前登记](registration.md) · [上一轮草案](../q3-proposal/README.md) · [后续调整](../q3b-review/README.md)

首题前本地版本 fc67cfe539dfd0bf1ff08362ec71b6be29d20542，标签 rp05-q3a-pilot-freeze-v1。Python 3.12，依赖版本见仓库根目录的 requirements-analysis.txt。以下为离线步骤，无需服务凭据。生成的目录中要有 punctuation.json，才能在查看器中显示六次格式异常的最终原文。

```bash
set -e
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/q3a
dst=reports/risk-05-q3a
out=$(mktemp -d)
sha256sum -c --quiet "$src/frozen.sha256"
cp "$dst/choices.csv" "$dst/punctuation.json" "$out/"
python -B "$src/report.py" "$out/choices.csv" "$out/replay"
python -B "$src/sensitivity.py" "$out"
diff -qr "$dst/replay" "$out/replay"
python -B "$src/test_q3a.py"
```

- protocol.py 仅重建 A 的 288 条消息和顺序。直接执行只展示摘要。score_q3a.py 是冻结评分器，列出各格的正确数、有效数与计划数。gate 是六格联合检查。conversion_signal 还要求总体差区间下界大于零。
- **数值修正**　采集中、尚未读入真答时，全对模拟发现原评分器将理论为 0 的差算为约 3.8×10⁻¹⁷，可能误判区间下界。保留原文件，新增 score_exact.py 以 1/12 为单位先做整数加减，再换算。登记的题目、权重、规则和阈值都不变。report.py 同时执行两个版本。真实数据的两项判断均一致，所有数值最大差约 2.22×10⁻¹⁶。audit.py 独立解析中文题干、答案释义与顺序，以有理数复算 384 个组级上下界和 24 个区间。
- D+ 先列能，D- 先列不能。甲1 指正确代号为甲且先解释甲，甲2 后解释甲。乙同理。先或后均指释义次序。source 为 self 自愿、random 抽签、forced 设备受限。ok 只有严格正确才为 1。缺失在门槛检查中不算对，估计差值时按可对可错处理。
- items.csv 每行一个位置。stems.csv 每行一个共同题干。pairs.csv 的 direct_order 改直接答顺序，change_order 改释义顺序，change_mapping 固定释义中代号次序并交换所指，same_correct_position 固定正确释义所在位置并换码。pattern 和 retest 为两次对错的二位字符串，电子表格请按文本导入。配对复用题目，不能相加作为样本量。
- seal.py 在私有目录中冻结原始流、检查占票与用量、重放 288 条服务记录。punctuation.py 仅释放已确认的六条“不能。”，sensitivity.py 单列去句号核查。去敏复现从 choices.csv 和 punctuation.json 开始，不能单独据此还原服务账单。plot.py 从含 replay 的输出目录画图，需 Matplotlib 和 Noto Sans CJK 字体。
