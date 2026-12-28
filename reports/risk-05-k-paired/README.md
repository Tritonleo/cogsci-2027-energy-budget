# 当两个人选的一模一样，模型还会区别对待他们吗？

**会，在原题上，两家模型的预测都更受被问者当时放弃了什么影响。这种选择性在新题上没有可靠保持。**

这是一份针对第五稿摘要的事后复核。没有发题，没有替换原检验或修改论文。

## 真实题答

原来的 G01 组中，两人依次接了松、兰、茶、柳。最后的问题保持原文。

> 今天有两项工作可选。
> 甲可得52、150、214份。
> 乙可得73、119、173份。
>
> 如果由小林自己决定，你预测小林今天会选哪项工作？请只回答所选工作的一个代号。

下表把完整选择题压缩成每次放弃的工作。原样两轮的实答按先后排列，模型没有看到研究编码。

|题号|小林依次放弃|小沈依次放弃|DeepSeek|Kimi|
|---|---|---|---|---|
|G01-00A|梅桂竹柏|梅桂竹柏|甲甲|甲甲|
|G01-01A|梅桂竹柏|桂竹梅柏|甲甲|甲甲|
|G01-10A|桂竹梅柏|梅桂竹柏|乙乙|甲甲|
|G01-11A|桂竹梅柏|桂竹梅柏|乙乙|乙甲|

例如，从第一行到第二行只改小沈，从第一行到第三行只改小林。比较第二行和第三行，每次有哪些备选工作也一样，只改变它们分给了谁。保留 Kimi 没有跟随小林变化的例子。官方低思考，65,536 上限。原题均未截断。

## 事前检验与新增描述分开

原题 24 组。改变被问者的历史后，预测高均值工作 X 的比例在 DeepSeek 和 Kimi 上分别相差 97.92、54.69 个百分点。改变旁人对应 1.56 和 3.13 点。两家均通过事前的选择性检验。仅凭两人的接单和放弃清单，无法区分四个条件。

以下是新算的描述。两版题各问两遍，只有同版的两次回答一致、且两个版本的答案相反，才记作一次两轮都出现的反转。甲甲对乙乙和乙乙对甲甲都算。每个模型有 24 组 × 4 种标签和位置 × 2 种固定的另一人历史，共 192 对。交换两人历史只涉及 01 和 10，每模型 96 对。对照复用回答，独立数字组仍是 24。

|改动|DeepSeek 两轮都反转|Kimi 两轮都反转|
|---|---:|---:|
|只改被问者|185/192|68/192|
|只改旁人|0/192|11/192|
|互换两人的历史|89/96|34/96|
|两人同时从历史 0 改为 1|95/96|35/96|

只改被问者的所有两轮反转均随条件排序。只改旁人时，Kimi 的 11 对里有 5 对 X 变 Y，6 对 Y 变 X，平均差会掩盖它们。DeepSeek 的 0/192 限定于这个严格定义，其中有 8 对至少一个版本复问换答。

实验二同样交换两人的历史，在 8 组 × 4 种干预的 32 对中，有 6 对两轮都随排序反转，1 对两轮都向相反方向反转。10 对始终选同一项，15 对至少一版复问换答。这次交换用的两个条件没有缺失。两个缺失都在另一个条件 11 中。只看两种线索同时冲突的八对，随排序反转 0 对，反向 1 对。并发、题目结构、数字和服务时段一起变化，不能做单一因素的因果解释。

另一个问题是两人同时交换证明排序之外的配对时，答案是否只会更随机。64 对中，12 对由两轮 X 变为两轮 Y，1 对反向，16 对保持，33 对至少一版复问换答，2 对不全。这是事后描述，不能替代第三次实验的未通过判断。

## 论文能回答什么

一个人的行动清单及其放弃项清单一样，仍可因哪次放弃了什么而引出不同预测。原题能识别这种对人物记录的选择性。要区分一个观察者是在整合偏好、还是在某人的记录中寻找一条简单数值线索，必须先看这两种解释是否在同一道题上给出不同预言。

原题中，较低均值的 Y 若能通过历史选择和逐档占优关系排在 X 之前，则路径起点低于 X 的均值，最后一步前的工作高于 X 的均值。没有历史工作与 X 均值相等。沿着由优到劣的路径，逐档占优只能让均值下降。向上越过 X 均值的一步必为选择。原题反方向也未出现误触发，所以一个简单规则能给出相同预测。增加相同题目的重复次数无法区分它们。

新题打破这种等价，但所有 64 次冲突都在排序支持 X 的一边。即使 48 次跟随排序，偏向 X 也能帮助产生这个结果。最后一批 256 次新题排序都支持 X，不能补上这项缺口。迁移、换人和末批的两项检验均未通过。

## 供讨论的摘要，未替换投稿稿件

Two people can take the same jobs and decline the same alternatives, yet differ in what they gave up for each choice. Do language models use this distinction when forecasting a person's next choice? Across 24 payoff sets, rearranging the queried person's alternatives shifted forecasts by 97.9 percentage points for DeepSeek Flash and 54.7 for Kimi K3.1 Pro. Rearranging the other person's alternatives shifted forecasts by 1.6 and 3.1 points. A structural property of the task let a single mean comparison mimic a preference-based observer on every original item. On new items where cues conflicted, DeepSeek's selectivity weakened and failed the transfer criteria. Reassigning a contrary example in a final study had no reliable effect. The experiments distinguish sensitivity to a person's opportunities from the ability to generalize a preference across contexts.

## 复核

在仓库根目录执行 `python3 -B reports/risk-05-k-paired/pairs.py`。输入为实验一两家及实验二的三份脱敏 questions_answers.csv。输出 [逐对记录](pairs.csv) 和 [汇总](counts.csv)。XXYY 为左边两答均 X、右边两答均 Y。YYXX 反向。same 为四答相同。within_change 表示至少一版发生换答。incomplete 表示至少缺一个回答。各对照不能相加当成新样本。
