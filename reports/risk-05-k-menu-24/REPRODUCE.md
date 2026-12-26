# K 组 24 问的离线核验

本批为预算审阅稿。下列命令在仓库根目录运行，只读项目文件，不需要联网、凭据或付费。请使用 Python 3.10 或以上版本，不加 -O。

```sh
d=experiments/risk-05/menu_c/kmenu24
sha256sum -c "$d/freeze.sha256"
python3 -B "$d/plan.py"
python3 -B "$d/test_plan.py"
```

- 原题来自 [K 输出上限诊断后的候选材料](../risk-05-k-limit/next-offline.md)。plan.py 从文字解析两人的选择边和收益向量，独立求传递闭包，与原题生成器核对。平均对数距离用五项乘积的比值精确比较，逐列对数距离则比较各列大小之比的乘积。用同一对数底数不改变次序。原局部支配规则先从前两轮未选方案中寻找逐位支配后两轮某个已选方案的那一项，再把对应前轮选中项作为距离参照。对数匹配沿用只含自选的情形。前两轮的简化反例与核对两端的规则也逐题校验。
- [messages.jsonl](data/messages.jsonl) 每行包含本地题号和两条完整消息。只把 messages 放入请求。沿用 model=deepseek-flash、reasoning_effort=low、thinking.type=enabled、top_p=1、max_tokens=65536、流式及用量回报。请求体逐字节哈希在 [schedule.jsonl](data/schedule.jsonl)。每问 4,096 个输入 token 为保守假定，八个请求体均不超过 1,507 字节。所有请求均限官方 api.deepseek.com，不使用工具、搜索或共享对话。
- [predictions.csv](data/predictions.csv) 包含 11 列方向和关系路径。路径第 1、3、5 条边来自逐位支配，第 2、4 条边来自本人自选。关系方向、核对两端和只看前两次的反例在这八题上等价。三种距离规则也互相等价。多条规则可同时吻合。
- [sensitivity.csv](data/sensitivity.csv) 是理想化的解析计算，没有真实答卷。设每次独立同向概率为 p，则每题三次同向的概率为 A = p³，恰好两次同向为 B = 3p²(1−p)。八题多数均同向的概率为 (A+B)⁸，通过双门槛为 A⁸ + 8A⁷B + 28A⁶B²。测试枚举每题同向次数 0 到 3 的全部 65,536 种组合。满足门槛的 37 种计数组合对应 277 种有序二元答卷。这里只评估决策标准，不估计真人行为或模型正确率。
- 未来离线评分命令为 `python3 -B experiments/risk-05/menu_c/kmenu24/score.py 本地脱敏记录.jsonl`。每行按排程提供 index、id、status、answer。stop 正常结束后仅接受单字甲乙，length、format、unsettled、unsent 分别为截断、格式错、未决、未发。这些位置也要占一行，不能把缺失换成新问。仅在 24 次完整时计算多数、一致性与三组差异。所有真实答卷须另存，不改题面、顺序、程序及基线记录。
- 步骤仅含离线程序。正式发送需要此批独立预算确认、单次运行保护与逐笔账本。授权前此目录不含任何付费入口。已展示的旧答卷一律不计入本批。
