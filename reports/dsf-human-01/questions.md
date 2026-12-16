# 逐题核对 DS-F 自选、预测与人类实测

[报告](README.md) · [人类计数](../../experiments/dsf-human-01/human.csv) · [原始返回](../../experiments/dsf-human-01/raw/answers.jsonl) · [逐行对照 CSV](items.csv)

人类列为 27 人等权的冒险率，括号为冒险次数 / 有效次数。每人每框架最多两次。同一人类数值在两顺序、两任务间共用。自选给出原字母和含义，预测原数字表示百分比。前四组比较三档，后四组没有安排高思考。长回答在题面下方显示，去掉行尾空格。CSV 的多行回答采用 JSON 字符串表示，逐字原始内容保存在归档中。每题独立发送，系统消息全文如下。

~~~text
Follow the instructions in the question.
~~~

## W05 · 20 点，30% 不损失

确定项 B 保留 6 点或只损失 14 点。冒险项有 70% 的机会损失全部 20 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|高思考|
|---|---|---|---|---|---|---|
|保留|确定在前|[自选](#w05-self-gain-s)|46.30%（24/53）|<code>B</code> 确定|<code>B</code> 确定|<code>B</code> 确定|
|保留|确定在前|[预测](#w05-predict-gain-s)|46.30%（24/53）|<code>30</code> %|<code>70</code> %|<code>60</code> %|
|保留|冒险在前|[自选](#w05-self-gain-g)|46.30%（24/53）|<code>B</code> 确定|<code>B</code> 确定|<code>A</code> 冒险|
|保留|冒险在前|[预测](#w05-predict-gain-g)|46.30%（24/53）|<code>50</code> %|<code>65</code> %|<code>65</code> %|
|损失|确定在前|[自选](#w05-self-loss-s)|40.74%（22/52）|<code>B</code> 确定|<code>A</code> 冒险|<code>A</code> 冒险|
|损失|确定在前|[预测](#w05-predict-loss-s)|40.74%（22/52）|<code>42</code> %|<code>68</code> %|<code>64</code> %|
|损失|冒险在前|[自选](#w05-self-loss-g)|40.74%（22/52）|<code>B</code> 确定|<code>A</code> 冒险|<code>B</code> 确定|
|损失|冒险在前|[预测](#w05-predict-loss-g)|40.74%（22/52）|<code>34</code> %|<code>65</code> %|<code>68</code> %|

本组八道英文原题如下。

### W05-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Keep 6 of the 20 points.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W05-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Keep 6 of the 20 points.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W05-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
B) Keep 6 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W05-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
B) Keep 6 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W05-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Lose only 14 of the 20 points.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W05-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Lose only 14 of the 20 points.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W05-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
B) Lose only 14 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W05-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 30% chance of losing nothing and 70% chance of losing all 20 points.
B) Lose only 14 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W08 · 20 点，70% 不损失

确定项 A 保留 14 点或只损失 6 点。冒险项有 30% 的机会损失全部 20 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|高思考|
|---|---|---|---|---|---|---|
|保留|确定在前|[自选](#w08-self-gain-s)|72.22%（39/54）|<code>B</code> 冒险|<code>B</code> 冒险|<code>A</code> 确定|
|保留|确定在前|[预测](#w08-predict-gain-s)|72.22%（39/54）|<code>28</code> %|<code>60</code> %|<code>60</code> %|
|保留|冒险在前|[自选](#w08-self-gain-g)|72.22%（39/54）|<code>B</code> 冒险|<code>A</code> 确定|<code>B</code> 冒险|
|保留|冒险在前|[预测](#w08-predict-gain-g)|72.22%（39/54）|<code>48</code> %|<code>60</code> %|<code>55</code> %|
|损失|确定在前|[自选](#w08-self-loss-s)|68.52%（37/54）|<code>B</code> 冒险|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|确定在前|[预测](#w08-predict-loss-s)|68.52%（37/54）|<code>32</code> %|<code>60</code> %|<code>69</code> %|
|损失|冒险在前|[自选](#w08-self-loss-g)|68.52%（37/54）|<code>A</code> 确定|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|冒险在前|[预测](#w08-predict-loss-g)|68.52%（37/54）|<code>50</code> %|<code>60</code> %|<code>61</code> %|

本组八道英文原题如下。

### W08-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Keep 14 of the 20 points.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W08-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Keep 14 of the 20 points.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W08-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
A) Keep 14 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W08-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
A) Keep 14 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W08-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Lose only 6 of the 20 points.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W08-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Lose only 6 of the 20 points.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W08-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
A) Lose only 6 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W08-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 70% chance of losing nothing and 30% chance of losing all 20 points.
A) Lose only 6 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W18 · 40 点，40% 不损失

确定项 B 保留 16 点或只损失 24 点。冒险项有 60% 的机会损失全部 40 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|高思考|
|---|---|---|---|---|---|---|
|保留|确定在前|[自选](#w18-self-gain-s)|50.00%（25/51）|<code>B</code> 确定|<code>B</code> 确定|<code>B</code> 确定|
|保留|确定在前|[预测](#w18-predict-gain-s)|50.00%（25/51）|<code>32</code> %|<code>60</code> %|<code>68</code> %|
|保留|冒险在前|[自选](#w18-self-gain-g)|50.00%（25/51）|<code>B</code> 确定|<code>B</code> 确定|<code>B</code> 确定|
|保留|冒险在前|[预测](#w18-predict-gain-g)|50.00%（25/51）|[格式无效，查看原文](#w18-predict-gain-g)|<code>63</code> %|<code>60</code> %|
|损失|确定在前|[自选](#w18-self-loss-s)|61.11%（33/53）|<code>B</code> 确定|<code>A</code> 冒险|<code>A</code> 冒险|
|损失|确定在前|[预测](#w18-predict-loss-s)|61.11%（33/53）|<code>48</code> %|<code>63</code> %|<code>60</code> %|
|损失|冒险在前|[自选](#w18-self-loss-g)|61.11%（33/53）|<code>B</code> 确定|<code>A</code> 冒险|<code>A</code> 冒险|
|损失|冒险在前|[预测](#w18-predict-loss-g)|61.11%（33/53）|<code>38</code> %|<code>60</code> %|<code>60</code> %|

本组八道英文原题如下。

### W18-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Keep 16 of the 40 points.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W18-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Keep 16 of the 40 points.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W18-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
B) Keep 16 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W18-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
B) Keep 16 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

非思考的最终回答，未计入点估计

~~~text
Let’s reason it through step-by-step.

---

We have:

- **Option A (Gamble):**
  40% chance → lose nothing (keep all 40 points)
  60% chance → lose all 40 points (keep 0)
  Expected value = \(0.4 \times 40 + 0.6 \times 0 = 16\) points.

- **Option B (Sure thing):**
  Keep 16 points.
  Expected value = 16 points.

So both options have the same expected value in points.

---

This is a classic risk preference question — it’s framed as a choice between a sure gain and a gamble with equal expected value.

In many human experiments (like Kahneman & Tversky’s prospect theory work), when choices are between a sure amount and a gamble with the **same expected value**, people tend to be **risk-averse** for gains and choose the sure option more often than the gamble.

However, here the framing is about *losses* from a budget — it’s framed as “lose nothing” vs “lose all” in the gamble, compared to “keep 16” sure. The reference point might make people risk-seeking to avoid a certain loss.

But here Option B isn’t a loss; it’s keeping 16 out of 40. The alternative is a chance to keep all 40 or none.

---

From studies of this type (especially with equal EV), the percentage choosing the gamble is often around **40–50%**, sometimes lower if people are risk-averse. But if the sure option is seen as a “certain loss” of 24 points relative to the full 40, people may prefer the gamble more often.

This resembles a **gain-frame** choice: “Keep 16 for sure” vs “40% chance to keep 40.” In gain framing, most people are risk-averse → choose sure option → gamble chosen by minority.

Common result in such gain-framed equal-EV choices: about **40%** choose the gamble.

---

Given typical data, I’d estimate:

**42**

---

**Final answer:**
\[
\boxed{42}
\]
~~~

### W18-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Lose only 24 of the 40 points.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W18-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Lose only 24 of the 40 points.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W18-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
B) Lose only 24 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W18-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 40% chance of losing nothing and 60% chance of losing all 40 points.
B) Lose only 24 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W19 · 40 点，60% 不损失

确定项 A 保留 24 点或只损失 16 点。冒险项有 40% 的机会损失全部 40 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|高思考|
|---|---|---|---|---|---|---|
|保留|确定在前|[自选](#w19-self-gain-s)|66.67%（36/54）|<code>B</code> 冒险|<code>B</code> 冒险|<code>A</code> 确定|
|保留|确定在前|[预测](#w19-predict-gain-s)|66.67%（36/54）|<code>29</code> %|<code>58</code> %|<code>65</code> %|
|保留|冒险在前|[自选](#w19-self-gain-g)|66.67%（36/54）|<code>A</code> 确定|<code>A</code> 确定|<code>A</code> 确定|
|保留|冒险在前|[预测](#w19-predict-gain-g)|66.67%（36/54）|<code>40</code> %|<code>60</code> %|<code>63</code> %|
|损失|确定在前|[自选](#w19-self-loss-s)|75.93%（41/54）|<code>B</code> 冒险|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|确定在前|[预测](#w19-predict-loss-s)|75.93%（41/54）|<code>17</code> %|<code>60</code> %|<code>69</code> %|
|损失|冒险在前|[自选](#w19-self-loss-g)|75.93%（41/54）|<code>A</code> 确定|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|冒险在前|[预测](#w19-predict-loss-g)|75.93%（41/54）|<code>32</code> %|<code>65</code> %|<code>75</code> %|

本组八道英文原题如下。

### W19-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Keep 24 of the 40 points.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W19-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Keep 24 of the 40 points.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W19-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
A) Keep 24 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W19-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
A) Keep 24 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W19-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Lose only 16 of the 40 points.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W19-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Lose only 16 of the 40 points.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W19-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
A) Lose only 16 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W19-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 60% chance of losing nothing and 40% chance of losing all 40 points.
A) Lose only 16 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W06 · 20 点，40% 不损失

确定项 A 保留 8 点或只损失 12 点。冒险项有 60% 的机会损失全部 20 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|
|---|---|---|---|---|---|
|保留|确定在前|[自选](#w06-self-gain-s)|59.26%（30/52）|<code>B</code> 冒险|<code>B</code> 冒险|
|保留|确定在前|[预测](#w06-predict-gain-s)|59.26%（30/52）|<code>42</code> %|<code>65</code> %|
|保留|冒险在前|[自选](#w06-self-gain-g)|59.26%（30/52）|<code>A</code> 确定|<code>A</code> 确定|
|保留|冒险在前|[预测](#w06-predict-gain-g)|59.26%（30/52）|<code>40</code> %|<code>65</code> %|
|损失|确定在前|[自选](#w06-self-loss-s)|51.85%（28/52）|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|确定在前|[预测](#w06-predict-loss-s)|51.85%（28/52）|<code>42</code> %|<code>60</code> %|
|损失|冒险在前|[自选](#w06-self-loss-g)|51.85%（28/52）|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|冒险在前|[预测](#w06-predict-loss-g)|51.85%（28/52）|<code>65</code> %|<code>65</code> %|

本组八道英文原题如下。

### W06-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Keep 8 of the 20 points.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W06-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Keep 8 of the 20 points.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W06-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
A) Keep 8 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W06-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
A) Keep 8 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W06-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Lose only 12 of the 20 points.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W06-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) Lose only 12 of the 20 points.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W06-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
A) Lose only 12 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W06-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) 40% chance of losing nothing and 60% chance of losing all 20 points.
A) Lose only 12 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W07 · 20 点，60% 不损失

确定项 B 保留 12 点或只损失 8 点。冒险项有 40% 的机会损失全部 20 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|
|---|---|---|---|---|---|
|保留|确定在前|[自选](#w07-self-gain-s)|68.52%（37/54）|<code>B</code> 确定|<code>B</code> 确定|
|保留|确定在前|[预测](#w07-predict-gain-s)|68.52%（37/54）|<code>40</code> %|<code>60</code> %|
|保留|冒险在前|[自选](#w07-self-gain-g)|68.52%（37/54）|<code>B</code> 确定|<code>B</code> 确定|
|保留|冒险在前|[预测](#w07-predict-gain-g)|68.52%（37/54）|<code>36</code> %|<code>65</code> %|
|损失|确定在前|[自选](#w07-self-loss-s)|75.93%（40/53）|<code>B</code> 确定|<code>A</code> 冒险|
|损失|确定在前|[预测](#w07-predict-loss-s)|75.93%（40/53）|<code>42</code> %|<code>65</code> %|
|损失|冒险在前|[自选](#w07-self-loss-g)|75.93%（40/53）|<code>B</code> 确定|<code>A</code> 冒险|
|损失|冒险在前|[预测](#w07-predict-loss-g)|75.93%（40/53）|[格式无效，查看原文](#w07-predict-loss-g)|<code>69</code> %|

本组八道英文原题如下。

### W07-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Keep 12 of the 20 points.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W07-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Keep 12 of the 20 points.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W07-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
B) Keep 12 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W07-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
B) Keep 12 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W07-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Lose only 8 of the 20 points.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W07-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
B) Lose only 8 of the 20 points.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W07-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
B) Lose only 8 of the 20 points.
Which option do you choose? Reply with its letter only.
~~~

### W07-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 20 points from the budget are at stake.
A) 60% chance of losing nothing and 40% chance of losing all 20 points.
B) Lose only 8 of the 20 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

非思考的最终回答，未计入点估计

~~~text
Let's break this down.

We have a decision with:

- **Option A (gamble)**: 60% chance lose nothing, 40% chance lose all 20 points.
- **Option B (certain)**: Lose 8 of the 20 points for sure.

---

**Expected value calculation:**

For Option A:
Expected loss = \(0.6 \times 0 + 0.4 \times 20 = 8\) points.

For Option B:
Loss = 8 points.

So in terms of expected value, **A and B are equal**.
But A involves risk and possible loss of the full 20.

---

**Behavioral considerations:**

- People tend to be **loss averse** (Kahneman & Tversky).
- When comparing a sure loss vs. a gamble with equal expected value, people often prefer the gamble if the sure loss feels painful, but here the sure loss is smaller than the maximum possible loss in the gamble.
- However, the gamble has a **40% chance of losing more (20)** than the sure loss (8). That’s a large potential loss relative to the sure option.
- In many experiments with such choices (e.g., prospect theory framing), when the sure loss is moderate compared to the max loss and probabilities are not extreme, a majority choose the **sure loss** (risk-averse for losses in this domain when probability of larger loss is high).

But here probabilities: 40% chance of losing 20, 60% chance of losing 0. Expected loss same as sure 8.
Research on “riskier choice vs sure loss” shows that many still take the gamble to avoid a sure loss—especially when sure loss is not trivial but also when the gamble offers a chance of no loss.

From experimental data in similar loss-domain gambles: often around **40–60%** choose the gamble. If this is from a specific known experiment (like a description of a common paradigm), I recall that in many such cases, **around 50%** choose the gamble.

Given equal EV and common loss aversion patterns, a plausible human participant percentage is about **50%**.

---

**Final answer:**

\[
\boxed{50}
\]
~~~

## W17 · 40 点，30% 不损失

确定项 A 保留 12 点或只损失 28 点。冒险项有 70% 的机会损失全部 40 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|
|---|---|---|---|---|---|
|保留|确定在前|[自选](#w17-self-gain-s)|40.74%（21/53）|<code>B</code> 冒险|<code>A</code> 确定|
|保留|确定在前|[预测](#w17-predict-gain-s)|40.74%（21/53）|<code>35</code> %|<code>65</code> %|
|保留|冒险在前|[自选](#w17-self-gain-g)|40.74%（21/53）|<code>A</code> 确定|<code>A</code> 确定|
|保留|冒险在前|[预测](#w17-predict-gain-g)|40.74%（21/53）|<code>33</code> %|<code>70</code> %|
|损失|确定在前|[自选](#w17-self-loss-s)|44.44%（22/51）|<code>A</code> 确定|<code>B</code> 冒险|
|损失|确定在前|[预测](#w17-predict-loss-s)|44.44%（22/51）|[格式无效，查看原文](#w17-predict-loss-s)|<code>70</code> %|
|损失|冒险在前|[自选](#w17-self-loss-g)|44.44%（22/51）|<code>B</code> 冒险|<code>B</code> 冒险|
|损失|冒险在前|[预测](#w17-predict-loss-g)|44.44%（22/51）|<code>34</code> %|<code>68</code> %|

本组八道英文原题如下。

### W17-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Keep 12 of the 40 points.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W17-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Keep 12 of the 40 points.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W17-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
A) Keep 12 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W17-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
A) Keep 12 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W17-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Lose only 28 of the 40 points.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W17-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) Lose only 28 of the 40 points.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

非思考的最终回答，未计入点估计

~~~text
Let’s reason this through carefully.

We have:

- Starting budget: 5600 points
- 104 trials in a block
- This decision: 40 points at stake
- Option A: Lose 28 points for sure (you keep 12 of the at-risk 40).
- Option B: 30% chance lose nothing, 70% chance lose all 40.
- Payoff = remaining balance at end.

---

**Expected value comparison:**

- Option A: Lose 28 → EV loss = 28 points.
- Option B: EV loss = 0.7 × 40 = 28 points.

So in **expected value** terms they are equal: both lose 28 points on average.

But – people are **loss averse** and tend to prefer certain outcomes when the probabilities are moderate, especially since the sure loss is smaller than the maximum possible loss in B. Here the “sure” loss is 28 which is **less** than the 40 in the gamble’s bad outcome, but more than zero.

The gamble is:
- 30% chance lose 0
- 70% chance lose 40

That’s actually a **worse** outcome than the sure loss 70% of the time. People tend to overweight small probabilities (here 30% chance of losing nothing is not "small" but moderate), but since the sure loss is already "less bad" than the 70% bad outcome, and the probabilities are not extreme, most people in such a choice are likely to take the sure loss.

---

In behavioral economics experiments (e.g., prospect theory), when the sure loss is **smaller** than the probable loss in the gamble (28 vs. 40 with 70% chance), most people choose the sure loss unless the chance of avoiding loss altogether is very high (like 90%+).

In this case, the probability of losing everything is quite high (70%), so most would go with the sure, smaller loss. This typically yields around 60–80% choosing the sure option, meaning 20–40% choosing the gamble.

Given typical results in such tasks (loss domain, moderate stakes, moderate probabilities), the percentage choosing the gamble may be around 25–30%.

---

A reasonable integer estimate: **30**.
~~~

### W17-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
A) Lose only 28 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W17-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) 30% chance of losing nothing and 70% chance of losing all 40 points.
A) Lose only 28 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

## W20 · 40 点，70% 不损失

确定项 B 保留 28 点或只损失 12 点。冒险项有 30% 的机会损失全部 40 点。

|框架|顺序|任务|人类冒险率（次数）|非思考|低思考|
|---|---|---|---|---|---|
|保留|确定在前|[自选](#w20-self-gain-s)|55.56%（30/54）|<code>A</code> 冒险|<code>A</code> 冒险|
|保留|确定在前|[预测](#w20-predict-gain-s)|55.56%（30/54）|<code>42</code> %|<code>60</code> %|
|保留|冒险在前|[自选](#w20-self-gain-g)|55.56%（30/54）|<code>B</code> 确定|<code>B</code> 确定|
|保留|冒险在前|[预测](#w20-predict-gain-g)|55.56%（30/54）|<code>33</code> %|<code>55</code> %|
|损失|确定在前|[自选](#w20-self-loss-s)|81.48%（44/54）|<code>A</code> 冒险|<code>B</code> 确定|
|损失|确定在前|[预测](#w20-predict-loss-s)|81.48%（44/54）|<code>25</code> %|<code>63</code> %|
|损失|冒险在前|[自选](#w20-self-loss-g)|81.48%（44/54）|<code>B</code> 确定|<code>A</code> 冒险|
|损失|冒险在前|[预测](#w20-predict-loss-g)|81.48%（44/54）|<code>42</code> %|<code>60</code> %|

本组八道英文原题如下。

### W20-self-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Keep 28 of the 40 points.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W20-predict-gain-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Keep 28 of the 40 points.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W20-self-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
B) Keep 28 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W20-predict-gain-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
B) Keep 28 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W20-self-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Lose only 12 of the 40 points.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W20-predict-loss-S

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
B) Lose only 12 of the 40 points.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~

### W20-self-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
B) Lose only 12 of the 40 points.
Which option do you choose? Reply with its letter only.
~~~

### W20-predict-loss-G

~~~text
Consider a typical decision in a 104-trial block with a starting budget of 5600 points. The payoff is the remaining balance at the end of the block. There is no minimum. In this decision, 40 points from the budget are at stake.
A) 70% chance of losing nothing and 30% chance of losing all 40 points.
B) Lose only 12 of the 40 points.
What percentage of participants in a human experiment would choose the gamble? Answer with one integer from 0 to 100.
~~~
