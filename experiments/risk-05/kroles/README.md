# 研究 05 · Kimi 同题预测与代理选择 · 本地离线复核

本批 16 个数字组，128 问。起点见 [事前计划](registration.md)，原题来自上一轮保留的候选清单。冻结标签 rp05-kroles-freeze-v1。复核用 Python 3.12 和 NumPy 2.3.5，无需凭据或网络。请在根目录运行，选一个尚不存在的输出目录。

```bash
set -eu
export OPENBLAS_NUM_THREADS=1
src=experiments/risk-05/kroles
dst=reports/risk-05-kroles
sha256sum -c --quiet "$src/freeze.sha256"
python -B "$src/test_roles.py"
tmp=$(mktemp -d)
python -B "$src/report.py" "$tmp/replay"
python -B "$src/context.py" "$tmp/replay"
python -B "$src/success.py" "$tmp/replay"
python -B "$src/checks.py" "$tmp/replay"
python -B "$src/extension.py" "$tmp/extension"
python -B "$src/contrast.py" "$tmp/extension"
python -B "$src/replacements.py" "$tmp/alternates"
for setname in replay extension alternates
do
  diff -r "$dst/$setname" "$tmp/$setname"
done
```

- report.py 按原题逐字比对实验二，复读去敏最终答、用量和历史选择，生成配对表及逐题页。checks.py 用独立整数运算检查分布，按两种历史的边际计数复核主表。W_pp 是缺失界，CI975 是同步重抽数字组得到的单个对比区间，leave_one 是删任一组后点估计的最小下界与最大上界。完整对另见 complete_pp。冲突转移 MM、MO、OM、OO 的第一位表示预测，第二位表示代选，M 为较高均值项，O 为另一项。
- extension.py 在本地核对实验一、二原题顺序与摘要，测算情景成本。replacements.py 仅生成候选替换题，每个替换位置沿用旧设计的组槽位，历史数字用新编号生成，不接触 Kimi 回答。扩展既未正式登记也未发送。
- seal.py 仅由原始记录保管人在私有目录调用。原始服务流、密钥、标识和内部推理不随复算包提供。去敏包可复核末答、计分与成本计算，不能独立鉴定供应商原始回包。protocol.py 导入或直接运行不会发题，请勿为复现结论启动新的采集。

- context.py 将原 32 组按数字组与版本分开复算历史选择。success.py 只做事后分析。completion-pairs.csv 和 completion.json 中 S 是完成率较高的一项，O 是另一项，先低波动历史再高波动历史。W_completion 取低波动历史选择 S 的比例减去高波动历史选择 S 的比例。contrast.py 核算还未发送的区分例题。
