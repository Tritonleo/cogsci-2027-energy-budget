# 国内官方 Kimi 独立复核记录

[费用和进度快照](progress.json) · [逐题用量](items.csv) · [发送顺序](../schedule.jsonl) · [原始中文题面](../../risk-05-k-final/data/messages.jsonl) · [事前记录](../README.md)

按 index 关联独立发送位置，id 关联题面。stage 为 200 问一段的编号。repeat 取 0 表示客观核对，1 和 2 表示同题独立的两次回答。stop 且去首尾空白后只有甲或乙的回答才进入 answer 栏。截断记作 length。pending 和 unresolved 均保持全额预留，不得重发。快照时间为 UTC，换算北京时间请加八小时。

以官方普速价格折算。input 含 cached 读取及 cache_write 写入，output 含思考。upper_micro 除以一百万为无优惠的保守元数或未决预留，estimate_e8 除以一亿为计入缓存读取优惠的估算元数，最终扣费以平台账单为准。原始服务流、账号、请求标识及私有票据均不公开。

在仓库根目录运行 `python3 -B experiments/risk-05/menu_c/kfinal_kimi/archive_kimi.py`，独立按公开量重算费用。只有 closed 为 true 且状态为 complete 才给出正式计分，直接复用 DeepSeek 事前冻结程序，并用独立程序从题面复核。程序不调用模型。临时快照只用于完整性检查，未完成不解释方向。
