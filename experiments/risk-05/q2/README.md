# Q2 选择机会预实验复算说明

[研究报告](../../../reports/risk-05-q2/README.md) · [发题前登记](registration.md) · [上轮设计](../q2-proposal/README.md)

首题前在本地冻结为 c1b1a2ca51572fcf1cef42b8fcbf7b37ed7e6fbb，标签 rp05-q2-pilot-freeze-v1。Python 3.12，分析依赖见根目录 requirements-analysis.txt。以下从仓库根目录离线复现，不需要 API。执行 protocol.py 只会重建顺序和摘要。实验二与 Q1 的账本没有参与。

```bash
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/q2
dst=reports/risk-05-q2
out=$(mktemp -d)
sha256sum --quiet -c "$src/frozen.sha256"
python -B "$src/report.py" "$dst/choices.csv" "$out"
python -B "$src/describe.py" "$out"
python -B "$src/diagnostics.py" "$out"
diff -qr "$dst/replay" "$out"
python -B "$src/test_q2.py"
```

- [protocol.py](protocol.py) 重建计划。[score_q2.py](score_q2.py) 先按组计算可行上下界，再汇总 16 组。[audit.py](audit.py) 直接从中文原题识别来源、角色、过去方案与当前分布，以逐题加权法复算 912 个组级上下界及 57 个区间。共享同一份题目和最终选择，不是独立重复采样。
- [report.py](report.py) 验证题号、消息摘要和回答状态，生成逐题表、配对、评分及可离线下载的 Q2.html。viewer.html 为模板。图由 plot.py 读取包含 replay 目录的输出根目录生成，需 Matplotlib 和 Noto Sans CJK 字体。已有输出时请使用新的临时目录。
- items.csv 中 core 为首问，repeat 为原样复问，check 为检查。P 预测，D 代选。self 自选，random 抽签，forced 设备受限，none 无历史。L 和 H 分别指过去每次都用了较稳和较波动项。cell 依次表示内部 A 在完成率和均值上的相对优势，A 与甲无固定对应。story、wording 两个 0/1 指情境和措辞。success、mean、spread 是领先选项，high_success、high_mean、high_var 是回答与领先项是否一致。用表格软件打开时将 cell 和题号作为文本。
- pairs.csv 包含 2,496 行重用相同回答的对照。delta 等于第二项减第一项，方向取决于 metric。L_to_H、无历史对照和复问计算高波动选择，来源对比计算历史匹配，P_to_D 计算高均值选择。changed 表示是否改选。复问只计有效原问对。description.json 保留各分母。diagnostics.json 是看到结果后的核查，不改变主要筛查。
- seal.py 在本机私有环境先封存，再核对票号、原始流、配置、计费和独立回包标识。37 文件清单及原始记录单独受保护。对外可复算起点是 choices.csv 的甲乙与异常类别。numeric_mentions.py 仅在本机汇总数字共现，使用原研究统一的两位小数匹配规则。费用与文本计数不可能单靠去敏表重建。
