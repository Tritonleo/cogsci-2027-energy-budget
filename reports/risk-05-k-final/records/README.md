# K 组正式实验记录

[本次存档时的进度和费用](progress.json) · [逐题应答和用量](items.csv) · [题面](../data/messages.jsonl) · [事前登记](../README.md)

这是截至 as_of_utc 的快照。将 UTC 加八小时得到北京时间。closed 为 false 时没有最终判定，快照不能用于决定后续题目。pending 和 unresolved 都保留全部上限，不能据此重发。仅在全批核清后生成 analysis.json。原始服务标识、思考内容和服务回包均不公开。

按 index 关联发送顺序，按 id 关联题面。repeat 为 1 或 2 表示预测的两个独立会话，0 为核对题。settled 表示已核清用量。仅正常停止且去除外层空白后恰为甲或乙的答案才进入 answer 栏，其余置空并保留停止类型。input 与 output 是总输入、总输出，其中包含 cached 与 thinking 部分，不重复计费。factor 是按覆盖时段确定的费率倍率。estimate_e8 除以一亿得到按公开价估算的元数，upper_micro 除以一百万得到含未决预留且无缓存优惠的保守元数。最终扣费以服务商账单为准。

在仓库根目录运行以下命令复核当前快照。程序只读取已封存材料，完整时复算全部判据，不向模型发题。

```sh
python3 experiments/risk-05/menu_c/kfinal/archive.py
```
