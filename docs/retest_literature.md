# 复测前的文献检索

2026-12-14。针对 3B 固定选乙及删除枚举后固定选末位、1.5B 首位偏好、7B 输出解释、三模型校准较低的问题进行定向检索。检索时间先于本轮模型采集。使用 Crossref、OpenAlex、ACL Anthology 近年论文目录与原始论文摘要，另核对 PMLR 和 arXiv。部分检索请求限流，改查论文索引与原文页面。这是有针对性的核查，不能证明某现象首次出现。

检索词包括 “label bias position bias multiple choice option order recency”, “option symbol bias”, “symbol binding”, “forced choice response order risk”, “arithmetic errors addition subtraction”, “LLM numerical comparison” 等。以下区分文献报告与本项目能检验的解释。

|观察|直接依据与适用范围|本轮如何检验|
|---|---|---|
|固定回答一个符号|[Zheng 等，2023](https://arxiv.org/abs/2309.03882) 在多模型、多基准上发现对选项 ID 的先验偏好。[Yang 等，NAACL 2025](https://aclanthology.org/2025.naacl-long.95/) 发现换符号集会影响表现，并在所测模型中检查注意力头。|交换甲乙与实际收益的映射，另用语义类型回答。仅凭行为无法把当前模型的偏好定位到某个注意力头。|
|题面首末位置、末句枚举顺序|[Pezeshkpour 与 Hruschka，NAACL 2024](https://aclanthology.org/2024.findings-naacl.130/) 报告选项顺序敏感性。[Zhao 等，ICML 2021](https://proceedings.mlr.press/v139/zhao21c.html) 在少样本设置观察到靠近提示末尾的答案受到偏好。后者不是对当前零样本中文任务的直接验证。|把题面位置、标签映射、末句“甲或乙／乙或甲／无枚举”独立交叉。末句倒转时，固定选乙与固定选最后列举的字有不同预测。|
|输出标签可能与内容脱节|[Xue 等，ACL 2024](https://aclanthology.org/2024.acl-long.237/) 讨论符号绑定。[Wong 等，ACL Findings 2026](https://aclanthology.org/2026.findings-acl.1144/) 的表征与干预研究支持内容选择和符号绑定分阶段。|去除任意字母映射，直接输出选项的语义类型。仍需检查是否固定选某个类型或位置。该操纵也改变措辞，不能唯一识别内部阶段。|
|算术、比较或二元输出均可能出错|[Gao 等，ICML 2023，PAL](https://proceedings.mlr.press/v202/gao23f.html) 将数值执行交给外部程序，减少部分任务的运算错误。[Bhatt 与 Ivanova，GEM 2026](https://aclanthology.org/2026.gem-main.51/) 报告了包括是非题在内的响应偏好及其格式依赖性。|测开放数字答案，再给正确总数只测比较，记录假能和假不能。选择题对照人工计算负担与程序预先给出最终储备。这里没有复制 PAL，给出总数也不是训练模型。|
|经济风险场景的模型表现|[Liu 等，EMNLP 2025](https://aclanthology.org/2025.emnlp-main.917/) 研究不同角色与复杂度下的经济风险偏好。|经济风险选择已有研究。当前更具体的问题是，标签或位置偏好会否在等期望的阈值任务中伪装成稳定风险偏好。|

**待验证的猜想**　当末句没有显式列出回答符号时，模型可能转向题面最后一个选项作为选择线索。完全平衡标签能掩盖这一现象。上述检索未直接确认相同量化模型、中文提示以及三重交换下的特定切换模式。因而将它列为扩展候选，暂不主张原创机制。附加解释导致整条作答被判无效，则首先是本项目计分规则与生成格式不匹配，可直接从原始响应验证。
