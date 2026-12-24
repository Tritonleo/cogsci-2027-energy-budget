# Q1 复核说明

[实测报告](../../../reports/risk-05-q1/README.md) · [本地事前登记](registration.md) · [Q2 草案](../q2-proposal/README.md)

使用 Python 3.12 和[锁定依赖](../../../requirements-analysis.txt)。发题前本地冻结 b4afc3c，材料源为 699b52c 的 16 组草稿。采集时选用单独账本和独立进程，原实验二入口未运行。这里没有凭据或云端存档。以下命令只做离线复算。

```bash
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/q1
dst=reports/risk-05-q1
out=$(mktemp -d)
sha256sum --quiet -c "$src/frozen.sha256"
python -B "$src/report.py" "$dst/choices.csv" "$out"
diff -qr "$dst/replay" "$out"
python -B -m unittest discover -s "$src"
```

- [顺序与配置](protocol.py)只打印摘要。按票号顺序和题面摘要核对去敏表。[评分](score_q1.py)按角色、历史和当前分布计算区间。[复核](audit.py)从中文题面直接读出历史与分布，按单题权重另算。独立核对四格主筛查、T2、各项 W、简单差和 C，保留共同的材料与票号。
- [问答](../../../reports/risk-05-q1/replay/Q1.html)是可离线打开的单个文件。浏览器中可按题号查找，或逐一切换情境、措辞、历史与当前方案。图由 plot.py 读取结果目录生成，需 Matplotlib 和 Noto Sans CJK 字体。
- items.csv 中 form 第一位 0 表示样品、1 表示入库，第二位 0 为第一套、1 为第二套。表格软件按文本导入。role 是 P 预测与 D 代选，history 是 L 低波动与 H 高波动。conflict 表示历史与均值线索相反，aligned 表示成功率和均值相同方向。s 和 e 分别表示高波动项是否在成功率和均值上领先。cell 是底层 A 对 B 的两项优势，和展示的甲乙标签无固定对应。
- pairs.csv 中角色、措辞、情境的“顺向”表示第二问改为高均值，历史、均值、成功率的“顺向”表示从低波动项改到高波动项（相应优势或历史方向也已翻转）。各维重用同批作答。
- seal.py 及 numeric_mentions.py 仅供本地档案复核，另需受保护原始流。前者把逐笔费用、返回身份和原始流与预占记录核对，后者只输出每类文字的数字匹配汇总。去敏表不能独立证明实际扣费或恢复服务端文字。未将无法核实的两条清空记录视作免费。
