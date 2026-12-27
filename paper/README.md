# Whose Choice Was It? Identifying the Evidence Language Models Use to Predict Preferences

2026-12-27　[英文正文](manuscript.md) · [中文解释与审稿意见落实表](decision.md) · [匿名排版源文件](typeset/main.typ) · [旧稿](archive/two-configs-v1.md) · [旧工作记录与引文说明](archive/two-configs-notes-v1.md)。工作稿，尚未投稿。

[补充实验结果](../reports/risk-05-k-probe/RESULTS.md) · [英文方法](../reports/risk-05-k-probe/METHODS.md) · [匿名材料复现说明](typeset/REPRODUCE.md)。两批原题和补充研究分别报告。补测两条缺失保持原样，主检验与换人检验均未达标。

## 可复核内容

从项目根目录执行。前两步只需 Python 3 标准库。重新渲染数据图和 Typst 源文件用第三步。第四步替换第三步可直接排成 PDF。Python 包 typst 0.15.2 内置编译器 0.15.1。使用[官方模板](https://github.com/neilbramley/cogscisoc) 3848a404 的 typst/fonts、Noto Serif CJK SC 和模板默认的 cogsci-conference 0.1.4。初次构建需装好上述包，或允许 Typst 自动取得其模板依赖。无 Times New Roman 的环境中官方回退字体为 TeX Gyre Termes，实排已核对。请勿修改字号和版心。

~~~sh
python3 -B reports/risk-05-k-rebuttal/audit.py
python3 -B paper/typeset/replay.py
python3 -B paper/typeset/build.py
python3 -B paper/typeset/build.py /path/to/cogscisoc/typst/fonts /tmp/anonymous.pdf
~~~

首批原始判据的完整复核见[正式实验](../reports/risk-05-k-final/tables/README.md)，第二批见[同题复核](../reports/risk-05-k-final-kimi/RESULTS.md)。探索性检查、概率等价和修改茶的数学反例见[答辩档案](../reports/risk-05-k-rebuttal/README.md)。审稿后复算代码不替代事前分析。旧文件中的相对路径以原历史版本为准。

## 提交前

- 按[会议要求](https://cognitivesciencesociety.org/submissions/)实排为六页正文含 AI 声明，加一页文献。匿名元数据检查不能防止公开仓库被检索。仅使用脱离 Git 的匿名材料，核对会务系统当期允许的附件。
- 作者需完成实质性人工核验，尤其是勘误、预印本版本、原始题面翻译、分母、AI 工具和实际人工贡献。不能把自动核查写成人工复核。补全作者顺序与投稿系统信息。
- 逐项核对补测判据、四种缺失界限、复问分母及事实核对题。补测的事后同向变化没有预先预测，不能作为独立验证。
