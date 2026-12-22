# 研究 05｜模型怎样利用一个人过去的选择？

**v0.3 私有设计草案。尚未对外登记、正式冻结、采集或付费。** 04D 至 04F 只用于提出假设和规划。数字组为推断单位，人物为虚构设定。

1. [先读两道原题与预测](examples.md)和[实验一单独执行方案](experiment1.md)。过去由谁作决定和今天由谁作决定分别操纵。
2. [预注册文本](preregistration.md)和[替代解释核验](diagnostics.md)写明何种结果会改变解释，包含模拟恢复与仍有歧义的线索。[研究依据](literature.md)说明与既有认知科学研究的联系。
3. [预算与功效](budget.md)按两家各 4,288 次估算，总基准约 93.01 元。建议先安排实验一两模型合计上限 40 元，未授权。
4. [逐题清单](draft.jsonl) · [数字组](menus.jsonl) · [审阅版核对值](manifest.sha256)。系统和用户文本以清单为准。标识、来源、答案键等元数据均不发送。此版本没有联网采集入口。

## 离线复核

从仓库根目录进入。使用 Python 3 和根目录 requirements-analysis.txt 锁定的 NumPy、SciPy。第一条 Python 命令会重建题面，已有清单可跳过。两条 recovery 命令各拟合 180 套合成数据，会花一些时间。

```bash
cd experiments/risk-05
export OPENBLAS_NUM_THREADS=1
python stimuli.py
python verify.py
python experiment1.py
python experiment2.py
python -m unittest -v
python score.py
python alternatives.py
python planning.py
python challenge.py
python recovery.py --initial
python recovery.py
sha256sum -c manifest.sha256
```

[实验一评分](experiment1.py)和[实验二评分](experiment2.py)都支持 --messages 输出待发消息和本地校验信息，以及 --score 加单配置计分归档路径。格式见[实验一末节](experiment1.md)。拒绝混用批次、错误摘要和重复票号。实验二原题和复问至少间隔 143 题，消息序列摘要为 24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1。两项的检查、缺失和角色效果必须分开披露。所有单配置字段均须按预注册的跨配置顺序解释。

实验一检验同样的两条记录在自愿、随机来源下能否引起不同转向。实验二把收益一致带来的选择饱和、两任务同步改变和分角色改变放进同一套预测检验。即使简单模型预测得一样好，仍报告原有行为结果。
