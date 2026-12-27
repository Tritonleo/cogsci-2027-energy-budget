# Kimi K3.1 Pro 独立复核事前记录

2026-12-27 · 正式批次 rp05-k-final-kimi-01 · 获批共 800 问、总计至多 300 元，前 200 问检查截断。此文写于正式采集前。上一轮 100 元授权已结束。

## 研究问题

只换被问者过去能选的另一项，预测改变的幅度能否在 Kimi 上也大于只换旁人、代号、位置或原样复问的差异？DeepSeek 正式批次已经完成。Kimi 的复核是看到该结果后提出的独立验证，两批不得合并计算，也不把跨模型一致解释为同一种认知过程。

[旧 Kimi 预实验](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/1fd4b5d/reports/risk-05-k-v5-pilot)的自由预测首答有 9/12 符合关系参照，PC01 和 PC11 首次均答甲，原样复问均答乙。样本太少，无法确定稳定性。旧试点的题目与本轮不同，不能替代正式复核。

## 独立批次

沿用 [DeepSeek 冻结版设计](https://github.com/Tritonleo/cogsci-2027-energy-budget/tree/rp05-k-final-freeze-v1/reports/risk-05-k-final) 的 [原题](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-k-final-freeze-v1/reports/risk-05-k-final/data/messages.jsonl)、[顺序](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-k-final-freeze-v1/reports/risk-05-k-final/data/schedule.jsonl)和[计分程序](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/rp05-k-final-freeze-v1/experiments/risk-05/menu_c/kfinal/score.py)。24 组 × 4 种历史 × 4 种呈现 × 2 次独立回答 = 768 问，另有 32 道核对，共 800 问。没有额外付费试问。直接使用相同的系统消息与用户消息，禁止提供 DeepSeek 实答或预期方向。为新请求体另存哈希、运行编号、账本及目录，原始数据保持独立。

只用国内官方 kimi-k3.1-pro 普速，reasoning_effort=low，max_completion_tokens=65536，关闭工具，流式含用量，按平台速率限制发送。Kimi 固定 temperature=1、top_p=0.95、n=1，DeepSeek 提交 top_p=1。研究可比较两个官方配置下的行为，差异无法单独归因于训练或模型架构。

1. 800 问全部核清再裁决。只接受正常停止、去空白后一个甲或乙。理解检查至少 30/32，每种呈现至少 7/8。预测缺失至多 15/768，每格至多 2/48。质量门槛不满足时只做描述。
2. 按实际收益分布计分。相同与不同历史的两条对角差都至少 10 个百分点，分别通过 24 组单侧符号翻转检验。四种呈现的被问者效应须分别通过检验，八个格内对角差各至少 10 个百分点。各检验均以 p ≤ 0.05 为界。仅改被问者的分歧率必须严格高于五项对照。缺失用原冻结程序的保守边界处理。
3. 全过则支持此行为在两种配置上重现。仅总体通过则不能声称跨呈现稳健。质量达标而总体未过则保留负结果，收窄主张。两者即使都通过，局部规则与完整偏好推断也仍无法分开。

## 估算和费用保护

按 [官方普速价格](https://platform.kimi.com/docs/pricing/chat) 及 [参数说明](https://platform.kimi.com/docs/guide/kimi-k3-1-pro-quickstart)，每百万 token 未命中输入 13 元，输出 68 元。参考 [旧用量](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/1fd4b5d/reports/risk-05-k-v5-pilot/data/costs.csv) 中 14 次 Kimi 自由预测含复问，平均输入 439.14、输出 3,414.5，另用 4 道核对题的平均用量。按无缓存优惠折算，768 次预测约 182.70 元，32 次核对约 0.35 元，合计约 183.05 元。若预测平均输出 5,000 个 token，约为 265.86 元。旧题量小，估价不保证能跑完。

本轮独立预算上限 300 元。单问先按 4,096 输入、65,536 输出预留 4.509696 元，已结算费用和全部在途、未决预留合计不得突破上限。余额不足下一组即停。若中断、缺用量、出现重复回包或配置异常，保留预留并停止。禁止补发、替换模型或自动加钱。不得充值，本轮预算不延续到任何其他批次。

## 每 200 问的核对与停发

[发送清单](schedule.jsonl)保持 800 个原位置和原会话内容。每段 192 个预测、8 个核对，均是正式数据。全程独立新会话，四问成块，首问核清后最多四路，每次至少间隔 3.2 秒，上块核清再进下一块。独立目录、账本和远端一次性启动标签。第一问即为正式题，正式采集前只读核验模型与可用额度。预计总额 183.05 元，预算按未优惠费率和全部在途预留控制。

200、400、600 各设硬暂停。逐笔核验原流、唯一性、费用与停止原因。达到上限的回答按 length 记截断，保留原记录，若该段出现截断则停止并报告，后续不自动发。无截断且核清时，先汇报阶段状态，再凭完整账本摘要放行下一段，授权沿用本轮同一 300 元上限。格式缺失按原计分保留，不补问。最后 800 问核清才运行正式判据。不得以答案方向、命中数或中期显著性决定继续。任何预算、连接或对账故障均不准重发已占用位置。
