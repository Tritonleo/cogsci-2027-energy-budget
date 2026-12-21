# 04 系列投稿选择 · 2026 年 12 月 21 日

先按 04B 和 04C 整理，04D 归档后更新判断。这里只比较适配程度，不估录用概率，不执行投稿。

**04D 后优先 CogSci。** [主比较](../reports/risk-04d/README.md)已给出一个有方向的结果，预测本人和替人选择对实际后果的反应相差 29.17 个百分点。最欠缺的是区分几种计算规则的独立证据。建议先写理论、方法和试点，预留一项新材料验证。若仅做个性化代理评测，改考虑 UMAP 短文。

## 先决定要向谁解释什么

若文章的主张是“在用户历史偏好与任务后果冲突时，预测本人和替他行动怎样使用不同信息”，首选 CogSci。如果主张限于“评价个性化代理时，只测它能否复现用户历史会漏掉什么”，ACM UMAP 短文有更直接的读者。两条路线都要把一个模型、中文设备任务、合成历史和真实用户的差别写清楚。复测次数不能替代不同材料或模型。单次某个回答提到“尊重”不足以证明人格、动机或人类相似性。

|投稿渠道|公开截止日期|能放什么|还缺什么|
|---|---|---|---|
|[CogSci 2027 研究论文](https://cognitivesciencesociety.org/submissions/)|2027-02-01，UTC−11|正文六页，参考文献另计。用代理决策理论比较历史匹配、达线规则和独立判断|需要能排除简单规则的对照，给出何时可以区分、何时仍然等价。可用新材料独立复核。|
|[ACM UMAP 2027 短文](https://um.org/umap2027/call-for-full-and-short-paper/)|2027-01-22 必交摘要，01-29 交正文，AoE|正文四页，参考文献另最多两页。短文进入主会论文集，主题包括智能体个性化、用户自主与控制、评估方法|应是一项完整的小研究。直接展示历史一致率与保全用户任务成果何时会发生冲突，再用独立材料或第二模型检验是否可复用。|
|[ACM UMAP 2027 LBR](https://um.org/umap2027/call-for-late-breaking-results-lbr-demos/)|2027-03-22，AoE|晚期研究成果，含参考文献共四页，列入主会论文集，现场海报展示，免此类出版费|适合仍在探索但有初步证据的新想法。不与短文等同。仍要遵守不同时送审。|
|[CHI 2027 Posters](https://chi2027.acm.org/authors/posters/)|2027-01-21，AoE|最多四页，参考文献另计，官方定性为非存档展示|可围绕“用户允许独立判断时，界面还应询问哪些约束”交流初步证据。不算 CHI 正式长文。|

**先选一条。** [CogSci FAQ](https://cognitivesciencesociety.org/submissions-faq/)允许部分在审情形，但 UMAP 明确排除在另一出版渠道同时送审的工作。CogSci 预计四月上旬才通知，晚于 UMAP LBR 3 月 22 日截止，不能把后者当成等 CogSci 结果再投的保险。建议 1 月 15 日前作出内部选择。不同平台按各自要求说明 AI 在实验设计、数据处理、代码和写作中的参与。[UMAP 出版费用](https://um.org/umap2027/proceedings-and-acm-open-policy/)还需看机构覆盖及豁免资格，研究论文可能产生 APC。

## 同行做到了哪一步

- [CogSci 2026 官方日程 P3-A-1](https://cognitivesciencesociety.org/wp-content/uploads/2026/07/Podium-CogSci-2026-program-FINAL.pdf) 收录Jian-Qiao Zhu 等人的 *Steering Risk Preferences in Large Language Models by Aligning Behavioral and Neural Representations*。题目相邻，不能据此推定单个模型的描述就够。
- [UMAP 2026 录用列表](https://www.um.org/umap2026/accepted-papers/)列出 *How Humans and LLMs Differ in Processing Uncertainty in Polarized Discourse* 和 *Evaluating Persona Consistency and Emotion Understanding in Small Language Models*。本项目可以测试代理个性化的边界，暂时没有同题人类基准。
- [Fulay 等，EACL 2026](https://aclanthology.org/2026.eacl-long.239/)区分复现个人意愿和代为权衡长期利益。我们的潜在增量是保持结果分布和个人经历不变，分开改变是否授权、是否有实际作废后果。只换到另一个模型贡献有限。[Liu 等，EMNLP 2025](https://aclanthology.org/2025.emnlp-main.917/)已有大模型经济风险偏好的评估与对齐工作。
- [ACL 2027](https://2027.aclweb.org/calls/main/)最后一轮 ARR 截止 2027-01-04。现阶段不建议赶工。若以后跨模型、跨语言复核措辞与选择分离，才考虑 NLP 主会。[CMCL 2027](https://sites.google.com/view/cmclworkshop/cfp)特别要求直接对接人的语言加工、习得或表征证据，当前任务不宜只因“认知”两字转投。
