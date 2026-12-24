# 三配置预实验的费用核对与旧题复查

[汇总](../../../reports/risk-05-qversions/README.md)　·　[事前登记](registration.md)　·　[单独的实验二历史检查](../../../reports/risk-05-qversions/history.md)

使用 Python 3.12 标准库。从解压后的根目录或仓库根目录执行以下命令，验证冻结的材料、顺序、逐题进度、计费上限和历史核对。无需联网或账户。不得在禁用断言的模式下执行。

~~~sh
set -eu
src=experiments/risk-05/qversions
dst=reports/risk-05-qversions
sha256sum -c --quiet "$src/freeze.sha256"
python -B "$src/check_progress.py" "$dst"
out=$(mktemp -d)
python -B "$src/history.py" "$out"
cmp "$out/history.csv" "$dst/history.csv"
~~~

- 冻结在 555964a。design.py 从实验二、Q2、Q3B 前置检查逐字恢复题目。protocol.py 的 plan 固定 90 个位置，轮换模型发送先后。旧备选 12 问没有单独运行。原始响应只在受保护的本地位置保留。checkpoint.py 供原始记录保管者复核服务流、唯一性、账本、时窗与在途预留。check_progress.py 从去敏清单核对每个位置、截止点和汇总。包内不含服务原始数据，不能独立验证上游回包与实际扣款。
- progress.csv 的 F、M、T 分别为 3.8 Flash、3.8 Max、4 Max。probe 为旧错，source 为按属性选出的来源对照，repeat 为原样复问。S、E、V 依次问较高完成率、较高均值、较小方差。P 问预测，D 问代选。stop 仅指流正常结束，length 为截断，redacted 为触发脱敏后未保留内容，unsent 为未发。后两列是已知费用保守值和费用未知预留，以百万分之一元计。此表无新答案。
- history.csv 只含正式实验二的旧回答。A、B 分别指甲、乙，三项指标按结算后数量含零值复算。against_both 为 1 表示所问指标正确方向与另外两条线索都相反。history.py 在离线旧数据上做事后对照，全程不读新答案。
