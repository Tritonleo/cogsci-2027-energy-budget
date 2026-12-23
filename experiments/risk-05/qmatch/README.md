# 研究 05 同期预实验 · 离线复算

参见[事前登记](registration.md)与[实测报告](../../../reports/risk-05-qmatch/README.md)。冻结版本 2242211，采集批次 05-qmatch-20261224-v1。下列命令从解压或仓库根目录执行，采用 Python 3.12 标准库。不需要密钥或网络，不能使用禁用断言的 -O 模式。

~~~sh
set -eu
src=experiments/risk-05/qmatch
dst=reports/risk-05-qmatch
sha256sum -c --quiet "$src/freeze.sha256"
python -B "$src/test_match.py"
python -B "$src/test_report.py"
out=$(mktemp -d)
cp "$dst/answers.csv" "$dst/receipt.json" "$dst/final.jsonl" "$out/"
python -B "$src/report.py" "$out" "$out/replay"
python -B "$src/diagnostics.py" "$out"
python -B "$src/literal.py" "$out"
diff -qr "$dst/replay" "$out/replay"
~~~

## 数据和判断

- materials.py 只使用历史生成函数，不读旧模型答案。protocol.py 定义固定顺序、价格、请求和质量检查。order.sha256 为 240 个位置的顺序与请求摘要。freeze.sha256 包含登记、顺序、代码和既有依赖。test_match.py 检验每组唯一改动、题目次序、计价与禁用工具设置。
- seal.py 供保管原始记录者核验账本、响应标识唯一性、流内容、无返回工具调用、费用和本地清单。原始服务流独立保留。answers.csv 给出逐票请求摘要、结束状态、用量、费用及允许的最终词。去敏复算可核对材料、计分和成本，不直接验证上游账单。receipt.json 的时间为 UTC，中文报告为北京时间。upper_micro 是保守费用，单位为百万分之一元。reported_usd 是服务返回的美元费用。思考 token 已包含在输出内，不重复计费。
- items.csv 中 F 为 3.7 Flash 开启思考。N、L、H、X 对应 4 Max 关闭、低、高、超高。item 末位 S、R、D 为本人、抽签、设备限制。history 的 H 和 L 是两次均采用高波动或低波动的方案。wording 0、1 为两种来源句，fmt 0、1 表示每个方案有两种或四种等可能结果。slot 是正确词位置。result 为去掉首尾空白后的原短答或缺失原因，answer 再允许一个末尾句号。缺失的 correct 为 0 表示未计入正确数，错误次数另列。format 是没有精确按规定作答，length 是截断，redacted 是未保留内容。长答不截取词语推断选项。
- paired.csv 每行是同一题的五次独立响应。summary.json 中 paired_draw 的 draw_10 表示前一配置误报抽签、后一配置没有误报，反向为 draw_01。这里只看非抽签的共同有效题。每组有 2 道非抽签，按 16 组配对重抽。区间用 50,000 次重抽后低界的第 625 项和高界的第 49,376 项，顺序从 1 开始。脚本 test_report.py 在人工样例上测试双向改答、格式与缺失处理。
- diagnostics.py 独立复核答案、费用与缺失界，另作事后质量拆解。transitions.csv 的 to 后两位分别为前后两次状态，0 误答，1 正确，2 缺失。例如 to01 是错变对，to12 是对变缺失。quality.json 是按位置、来源和历史的描述，possible_correct 只把缺失从全错变到全对，不将未按格式作答补记为正确。Qmatch.html 内嵌去敏记录，可离线浏览。

## 格式异常之后的探索

登记和原判分不改。export_final.py 在私有封存区核对清单后，只取返回的最终回答字段，逐票写入 final.jsonl。literal.py 检查各份原文是否能逐字还原登记版的短答或格式状态，另做两个事后对照。先要求第一行是一个独立选项，再查看全文有无唯一单列选项。允许 Markdown 加粗及中文句号，不截取解释句中的关键词，不按题意纠错。多个不同的单列选项会记为冲突。该规则在已经看到长答形式后制定，不能恢复事前主比较的证据地位。literal.csv 的 first、separate 是这两种结果。literal.json 中的计数以取出的词为单位，原格式通过数只看 summary.json。查看器默认原评分，可切换到单列选项和展开各配置的实际回答。
