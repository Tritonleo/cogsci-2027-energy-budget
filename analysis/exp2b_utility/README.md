# Exp 2b 的历史支持谁？　#6

**换用常见风险效用后，同一段历史经常改为支持 Y。** 对平均收益型与对数效用型的比较，历史 0 在 16 组里有 9 组支持 Y、4 组支持 X、3 组打平。原阶梯效用参照的 16 组都支持 X。论文中“反向更新”应当明确参照模型。

以 K13 为例。今天两项收益为甲 (74, 173, 340) 和乙 (91, 224, 252)。甲的总和较高，乙的乘积较高，因而两位观察者对今天的选择有不同预测。DeepSeek 无历史同格式两答均为甲，有历史 0 时 8 次均为乙。按错误率 .10，四版历史的平均对数贝叶斯因子为 −6.592，支持偏好乙的类型。K09 提供反例，同一比较支持 Y，实答中 X 反从 1/2 升至 8/8。以上是对冻结行为的事后敏感性分析。

## 同一套历史，替换效用

文件 [counts.csv](counts.csv) 按效用、参数、错误率与历史给出计数。[grid_sets.csv](grid_sets.csv) 将组内证据与匹配格式下的真实改变量并列。下表为错误率 .10、按网格整合的结果。两列损失参照属于同一个效用族。

|效用|h0 支持 X / Y|h1 支持 X / Y|h0 支持 Y 且实际下降的组数|h0 四版内有正有负的组数|
|---|---|---|---|---|
|CRRA|7 / 9|6 / 10|8|2|
|CARA|5 / 11|5 / 11|9|3|
|均值加权最低值|8 / 8|4 / 12|6|5|
|损失厌恶，均值参照|7 / 9|5 / 11|7|0|
|损失厌恶，中位数参照|7 / 9|7 / 9|7|2|

在 .05、.10、.20 三个错误率下，h0 支持 Y 的组数依次为 CRRA 9/9/9、CARA 11/11/11、均值加权最低值 8/8/7、均值参照 9/9/9、中位数参照 10/9/9。固定参数时结论也会变。例如 CRRA 从 ρ=.5 到 1，支持 Y 的组数从 5 到 9，其中 .5 有 5 组与风险中性型都选 X。16 组中 h0 实答下降共 12 组，CARA 网格支持 Y 的 11 组有 9 组下降，支持 X 的另 5 组也有 3 组下降。高重合部分源于下降本身常见，未据此给模型排名或估计真实偏好。

## 计算约定

- 仅读取 K568/protocol/input/braid.json 及 K568/continuation/data/replacement 下的 answers.csv 和 diagnostic_groups.csv。菜单按 2h+A 索引，所选工作顺序 USTDHW。逐条重新核计答案，16 组合并次数与诊断表交叉核对。h0、h1 各自分母 8，同格式基准分母 2。四种编辑与两轮共用同一组，未当成独立刺激。
- CRRA 用三档等概率的期望效用，ρ=1 用自然对数。除以 150 后进行正仿射变换以稳定数值。CARA 用平均 −exp(−αx)，α 单位为每份的倒数，0 为风险中性极限。均值加 w 倍最小值单独计算。损失折线在今日两工作六档结果的总体均值或中位数处折转，损失斜率 λ，收益斜率 1。六行历史和今天共用同一参照。该锚点是假设，未由作答拟合。网格点见脚本 GRIDS。
- 六次独立选择各计胜 1−ε、负 ε、平 .5，效用差绝对值不超过 1e−11 作平。对每一参数点，一方为均值型，另一方为指定效用型。若后者今天偏好 Y，报告 log[L(X)/L(Y)]，正为支持 X，负为支持 Y。若两者都选 X 或有一方无差异，列为 unclassified，区别于可区分但证据打平的 tie。完整输出保留原始模型对数似然比。等类先验下赔率即 exp(log BF)。非等先验再乘先验赔率。
- grid 行是另一种比较。将同一网格内的参数点按今天偏好 X、Y 分成两类，排除今天无差异的点。每类内各点等权，分别先平均六次选择的联合似然，再计算类间比值。该分组随今日收益而变，权重受网格密度影响。每组以四个编辑版本的平均 log BF 归类，等价于四个比值的几何平均，未把四版当作同一人的 24 次观察。mixed 表示四版内有严格相反方向。down 表示观察到下降，Y_down 与 X_down 为方向交集。
- 这是证据方向检验，没有从同一组两道基准回答估计个人先验，也没有解释完整的预测率降幅。其他效用可以改变方向，因而不宜将定制效用下的预测落差推广到全部贝叶斯观察者。

## 建议英文表述

> The direction of evidence depended on the utility model. Comparing a risk-neutral type with a log-utility type at a common error rate of .10, history 0 favored the Y type in nine of 16 sets, favored X in four, and tied in three, averaging log likelihood ratios over edits. X forecasts fell in seven of the nine sets favoring Y and in three of the four favoring X.

## 从仓库根目录离线复算

Python 3.10 以上，标准库。第一条生成汇总并核验原参照，第二条另用整数乘积独立复核所有对数效用比较。第三条可选，导出全部 18,816 个逐格计算和 4,704 个组级汇总。脚本不读网络或密钥。

~~~sh
python3 -B analysis/exp2b_utility/audit.py
python3 -B analysis/exp2b_utility/check.py
python3 -B analysis/exp2b_utility/audit.py --full --out /tmp/exp2b-utility
~~~
