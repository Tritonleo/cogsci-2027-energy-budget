# 正式实验的离线复核

这里的程序在采集已启动后编写，保持 [事前登记](../README.md) 和 [冻结分析程序](../../../experiments/risk-05/menu_c/kfinal/score.py) 不变。前两条命令只使用题面和模拟记录。其余命令在原批次完成且存档齐备后运行，未结束的批次不能生成结论。

```sh
d=experiments/risk-05/menu_c/kfinal
python3 "$d/crosscheck.py"
python3 "$d/test_crosscheck.py"
python3 "$d/archive.py"
python3 "$d/crosscheck.py" --complete
python3 "$d/tables.py"
```

复核程序从实际中文题面读出两人、被选项、备选项与今天的收益，依次构造每个人的选择关系、逐位占优关系和传递闭包，检查能否唯一推出登记的方向，另从题面核对事实题答案。X 指均值较高的分布，Y 指最低收益较高的分布。每种呈现都将甲乙还原成 X 与 Y。原样复问按两次配对，其余对照取全部跨轮和同轮组合。精确检验将 24 个组差拆成两组各 12 个，分别列出所有正负组合之和，交叉计算不小于观察值的组合数。自动比较缺失的两种处理、所有门槛及最终裁决与冻结程序是否相同。

## 数据表的读法

- `questions_answers.csv` 逐个发送位置列出题面、回答、停止状态与费用。回答仅保留正常停止的单一代号，去掉首尾空白，空值为无效。check_key 只用于客观核对题。预测没有真人真值。
- `four_cells.csv` 按 24 组数字与四种呈现列出四格的两次实答，同时保留字面代号和物理分布。列名后两段如 01_2 表示被问者历史 0、旁人历史 1 和第二次提问。
- `format_counts.csv` 逐格列出 X、Y 和缺失数。ABCD 是合计，其后是四种呈现的拆分，不能重复相加。
- `rule_predictions.csv` 和 `rule_agreement.csv` 是对事先列出的规则做的补充描述，不改变正式判断。规则不给方向记为短横线。valid 只计有效且该规则有方向的回答。conflict_total 为规则与关系参照预测相反的计划次数，conflict_valid 只保留其中有效的次数，后两列分别计符合参照及符合该规则的回答数。同题重复不作独立样本。

规则含义见 [离线核验程序](../../../experiments/risk-05/menu_c/kfinal/audit.py)。person 根据被问者，bystander 根据旁人，invert 按旁人反选，first 按先出现的人。fixed_jia、fixed_yi、top、bottom 分别偏向甲、乙、首行或末行。mean、floor、logmax 选择更高均值、最低收益或平均对数。log_trace 和 median_trace 在前两次放弃的方案中，分别取平均对数或中位数较高的那次，以当次选中项为参照，按平均对数或最低收益匹配。pair_l1 与 pair_log 分别在原值或对数尺度下找总距离最小的已选和放弃配对。max_rejection_l1 找到平均收益最高的当次已选项，将今天与当次放弃项绝对距离较小的选项作为预测。one_step 仅用一次历史选择连起两端的占优关系。local 是已知与 person 给出完全相同方向的局部规则，无法据这批数据在两者间裁决。
