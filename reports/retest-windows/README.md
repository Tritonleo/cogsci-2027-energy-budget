# Windows 分支的 7B 复测档案

[分支原报告](https://github.com/Tritonleo/cogsci-2027-energy-budget/blob/a3bc3b8575470a6b0ffe8d8fdc6835692050daf6/reports/retest/README.md) · [原始回答](../../results/retest-7b-win-01/responses.jsonl) · [元数据](../../results/retest-7b-win-01/metadata.json) · [复核主表](../retest/README.md)

第二分支与本地曾同时使用 retest-7b-01。保留不可变的内部编号和全部原始字节，在主分支用单独的目录区分 Windows 批次。此目录的三模型汇总中只有 7B 换成 Windows，1.5B 和 3B 沿用原 Linux 数据。下列文件按分支原样归档，纠错以本说明和复核主表为准。

同题、同权重、同采样种子、同引擎版本下，7B 的 144 个首行回答有 140 个相同，差异在 003、025、088、137。两平台计分差异未改变材料筛查决定。题尾“甲或乙”均 16/16 选乙，单换映射时两平台均 0/8 保持内容。不枚举时选第二项在 Windows 为 15/16，在 Linux 为 16/16。24/24 的 Wilson 下界约 0.862，超过原定 0.85，此处更正原分支文字。跨平台差异不能直接归因于操作系统。

[逐题计分](7B/scored.csv) · [选择筛查](choice.csv) · [算术](arithmetic.csv) · [汇总结论](decision.json)
