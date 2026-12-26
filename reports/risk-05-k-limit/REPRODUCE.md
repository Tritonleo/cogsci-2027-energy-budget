# 如何复核本轮输出上限诊断

仅为已有数据的复算，不需要联网、密钥或收费。工作目录为仓库根目录，Python 3.10 以上，不加 -O。

```sh
d=experiments/risk-05/menu_c/klimit
sha256sum -c "$d/freeze.sha256"
python3 -B "$d/limit.py"
python3 -B "$d/test_review.py"
python3 -B "$d/review.py"
python3 -B "$d/limit_reader.py"
python3 -B "$d/menu_check.py"
```

第一项核对登记和冻结程序，第二项在本地重建 36 个请求体并验证哈希。第三项以明确标注的模拟数据测试计分边界。第四、五项从本批脱敏记录及原批数据复算，逐字节比对 CSV、JSON 和 HTML。最后一项逐题重建离线候选材料，核对两人证据链和竞争规则。不运行采集，不再使用原授权。

## 文件和计分

- [预先记录的判读规则](../../experiments/risk-05/menu_c/klimit/registration.md)和[分组排程](../../experiments/risk-05/menu_c/klimit/schedule.jsonl)。独立批次 rp05-k-v5-limit-01。S 为 16,384，L 为 65,536。两组共 18 个题位，每组各有 16 份不同的原文和 2 份事前安排的复问。
- [原始问题与三次答卷](data/items.csv)每行是同一题位，旧批是上一轮官方 DeepSeek。独立调用，短版和长版均为新样本。表内的关系、距离、对数是研究者给出的参照。原始系统消息和用户消息在最后两列。
- [实测输入](data/observations.csv)按预留顺序存放，settle_order 是完成归档的顺序。时间为北京时间，归档时间含本地校验及等待，不是服务器精确延迟。input 含 cached，output 含 thinking。status 为 stop 且仅有一个允许的字才接收。length 表示截断，format 表示格式错，unknown 表示未决，unsent 表示未发。短横线表示缺失。任何思考文本都不用于补答。
- [汇总](data/summary.json)中，both、only_short、only_long、neither 仅针对 12 道 P 首问。only_long_over 只统计短版无效而长版有效且超过原上限的题。S、L 各自的 matches 顺序为个人选择关系、原局部距离、平均对数。candidate 对应收回全部 P 首问且两次复问一致，pattern 针对四个 W 方向。两种判断互相独立，均不替代原批门槛。
- [费用](data/costs.csv)为人民币。服务用量按当日周末公开价格估算，每百万 token 非缓存读输入 1 元、命中 0.02 元、输出 4 元。保守上界一律按 2 元和 8 元计，未决保留整笔。每笔预留只为控制在途风险，不能再加到已结算额上。旧批费用另由[旧表](../risk-05-k-v5-pilot/data/summary.json)读取。估算未与平台账单核销。

本地私有复核另可执行 `python3 -B experiments/risk-05/menu_c/klimit/review.py verify-private`，逐一核验回包、唯一性、时间、请求体、费用峰值和脱敏内容，检查与上一批回执无重合。公开副本不含原始流、服务标识、密钥、账号或私人账本。它能复现对脱敏答卷的分析，不能证明供应商回包真伪。不要把私有 work 加入 Git。
