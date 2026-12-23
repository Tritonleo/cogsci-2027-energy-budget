# Q3B 前置检查复算说明

[报告](../../../reports/risk-05-q3b0/README.md) · [事前规则](registration.md) · [原始草案](../q3b-review/README.md)

北京时间 2026-12-24，首次发送前本地版本 323faa7e28a69777fd163a6bbf349bdf877016e3。单独账本，不涉及 Q3B 主任务。Python 3.12，依赖锁定见 requirements-analysis.txt。以下从根目录离线复算，不需要凭据。

```bash
set -e
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/q3b0
dst=reports/risk-05-q3b0
out=$(mktemp -d)
sha256sum -c --quiet "$src/frozen.sha256"
python -B "$src/report.py" "$dst/choices.csv" "$out"
diff -qr "$dst/replay" "$out"
python -B "$src/test_b0.py"
```

protocol.py 只重建前置检查材料和顺序，命令行直接运行只展示摘要。score_b0.py 计算九格门槛、复问和三个对比。report.py 从中文题干独立识别来源、正确答案及其位置，核对 192 条题目、12 格计数与 3 个区间。按预定规则，允许回答结尾带一个中文句号。未按单词回答的两条标为 format，不从长文本猜选项。seal.py 只在受保护的原始档案环境使用，去敏数据起点是 choices.csv，无法由它独立重建私有流和账单。

items.csv 中 source 取 self、random、forced，依次对应本人、抽签、设备限制。kind 为 source、available、control、repeat，分别表示谁决定、两项是否可用、本人能否决定及最后一题原样复问。ok 为词义正确，strict 为不去句号且正确，valid 为词义格式有效。stems.csv 中 pattern 按来源、可用性、决定权三次回答记录，retest 按本轮首问和复问记录，old_to_new 按 Q3A 同题与本轮首问记录。字符 1 为正确，0 为错，问号为缺失，请按文本导入。Q3A 回答采用单列的去句号版本以便同口径比较，不并入主评分。每个题干在一个时间块中只出现一次，复问与首问至少隔 56 个位置。
