# Kimi K3.1 Pro 低思考 · 离线复核

[本轮报告](../../../reports/risk-05-kimi31/README.md) · [登记](registration.md) · [逐题页](../../../reports/risk-05-kimi31/replay/Kimi.html) · [下一步规划](../../../reports/risk-05-kimi31/next/README.md)

从解压目录或仓库根目录使用 Python 3.12 标准库，保持断言启用。下列命令没有模型调用，不使用凭据。题目和评分源自同仓库 kimi-proposal 的离线草案。该旧草案以 K3.2 Flash 命名，本轮依用户明确指示更新为 K3.1 Pro，冻结于 f9f00d9。没有发送 K3.2 Flash。

~~~sh
set -eu
src=experiments/risk-05/kimi31
dst=reports/risk-05-kimi31
sha256sum -c --quiet "$src/freeze.sha256"
python -B "$src/test_kimi.py"
out=$(mktemp -d)
cp "$dst/final.jsonl" "$dst/receipt.json" "$out/"
python -B "$src/report.py" "$out" "$out/replay"
python -B "$src/checks.py" "$out"
python -B "$src/next_draft.py" "$out/next"
python -B "$src/view.py" "$out"
diff -qr "$dst/replay" "$out/replay"
cmp "$dst/next/unsent.jsonl" "$out/next/unsent.jsonl"
cmp "$dst/next/old-only.json" "$out/next/old-only.json"
~~~

1. order.sha256 涵盖 48 个位置和全部四种预算保护档的请求摘要。protocol.py 直接执行不发题。seal.py 供私有数据保管者核对响应流、顺序、唯一性、价格、工具和存档清单。final.jsonl 是去敏的短答、消息摘要与用量，receipt.json 是汇总回执，时间为 UTC。包内数据支持离线复算，不能独立核验平台扣款或原始服务流。
2. report.py 使用 Kimi 事前规则重算。whole 是允许末尾句号后的全答匹配，first 是独立首行，separate 是唯一独立选项，conflict 标记多个不同的独立词。K 为 Kimi，F 是历史 Qwen3.7 Flash。N、L、H、X 分别为 Qwen4 Max 关闭、低、高、超高。paired_with_K 的 01 表示早先配置错且 Kimi 对，11 表示都对。对 Qwen 的单列词判分仍是事后核查。DeepSeek 与 Qwen 的实验二历史二选一题在 E2-reference.csv 单列。
3. checks.py 是实测后独立一致性检查，验证本次所有答复均为一个词、去敏用量、题目唯一性及来源指示词的简单规则。规则对照只说明材料可以走捷径。next_draft.py 从实验二选择候选题，未发给 Kimi。view.py 把完整问答、旧参照和未发计划置于不同标签页。
4. 不把本轮的 48 道来源首问与历史回答或离线候选题合并计数。每轮预算独立，所有旧授权均不得重复使用。
