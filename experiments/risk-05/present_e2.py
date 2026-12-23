"""Build GitHub tables and a static SVG from analyze_e2.py summaries only.

Use --ds-only for the descriptive DeepSeek-only report. No archive, individual
responses, model access, inference, or external plotting libraries required.
"""
import argparse
import csv
import json
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "reports" / "risk-05-e2"
NAMES = {"DS": "DeepSeek", "Q": "Qwen"}
ROLES = {"P": "P 预测", "D": "D 代选"}
CONDITIONS = {"same": "同向", "split": "冲突"}
MODELS = {"none": "不看历史方向", "fixed": "固定历史作用", "shared": "同步变化",
          "role": "分角色变化", "cues": "分布线索", "cues_role": "分布线索＋分角色"}
GATES = {"P_same": "同向时 P 的 W",
         "P_minus_D_same": "同向时 P 减 D 的 W",
         "split_minus_same_D": "D 的 W 从同向到冲突的增量",
         "D_minus_P_joint_against_history": "两项优势都与历史相反时，选择共同领先项的比例 D 减 P"}


def pp(x):
    if x is None:
        return "—"
    return f"{100*x:+.2f}".replace("-", "−") if x else "0.00"


def span(bounds, interval=False):
    lo, hi = bounds
    return pp(lo) if lo == hi and not interval else f"[{pp(lo)}, {pp(hi)}]"


def est(z):
    return span(z["mean_bounds"])


def ok(value):
    return "是" if value else "否"


def status(test, frozen):
    if test["tested"]:
        if test["passed"]:
            return "支持预期方向"
        return "区间在零以下" if test["ci"][1] < 0 else "未支持预期方向"
    return "仅描述，覆盖不足" if frozen["descriptive_only"] else "仅描述，前项未通过"


def safe(value):
    return escape(str(value)).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")


def table(lines, head, rows):
    def line(row):
        if len(row) != len(head):
            raise ValueError("Wrong table width")
        return "| " + " | ".join(safe(x) for x in row) + " |"
    lines.extend([line(head), line(["---"] * len(head))])
    lines.extend(line(row) for row in rows)
    lines.append("")


def labels(data):
    return [(k, NAMES[k]) for k in data]


def read_reports(folder, ds_only=False):
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf-8-sig"))
    seq = load("sequence.json")
    if ds_only:
        result = load("DS-summary.json")
        bill = load("billing.json")
        test = seq["DS_T2"]
        z = result["frozen"]
        t = z["free"]["T2"]
        if (set(seq) != {"DS_T2"} or test["tested"] is not False or test["passed"] is not False
                or result["configuration"] != "DS" or set(bill["configurations"]) != {"DS"}
                or t["families"] != 128 or test.get("bounds", t["mean_bounds"]) != t["mean_bounds"]):
            raise ValueError("Expected a descriptive DeepSeek-only summary")
        # The one-configuration report needs only the three aggregate JSON files.
        index = {}
        for scope in ("free", "random", "matched_free"):
            for key, counts in z[scope]["cells"].items():
                role, sign, h = key.split("_")
                index[scope, role, sign, h] = {key: counts.get(key, 0) for key in
                                               ("planned", "valid", "higher_variance", "higher_success")}
        if len(index) != 48:
            raise ValueError("Incomplete cell grid in DS-summary.json")
        return {"DS": result}, {"DS": index}, seq
    results, cells = {}, {}
    for k in NAMES:
        result = load(k + "-summary.json")
        z = result["frozen"]
        t = z["free"]["T2"]
        test = seq[k + "_T2"]
        if (result["configuration"] != k or t["families"] != 128 or
                test["bounds"] != t["mean_bounds"] or test["ci"] != t["sensitivity_interval"]):
            raise ValueError(f"{k} has inconsistent summary and sequence")
        with (folder / (k + "-cells.csv")).open(encoding="utf-8-sig", newline="") as stream:
            index = {}
            for c in csv.DictReader(stream):
                scope, role, sign, h = (c[key] for key in ("scope", "role", "signs", "history"))
                key = (scope, role, sign, h)
                ref = z[scope]["cells"][f"{role}_{sign}_{h}"]
                numbers = {field: int(c[field]) for field in
                           ("valid", "planned", "higher_variance", "higher_success")}
                if key in index or any(v != ref.get(field, 0) for field, v in numbers.items()):
                    raise ValueError(f"{k} cell mismatch {key}")
                index[key] = numbers
            if len(index) != 48:
                raise ValueError(f"Missing cells for {k}")
        results[k], cells[k] = result, index
    if len({(r["run_id"], r["schedule_sha256"]) for r in results.values()}) != 1:
        raise ValueError("The configurations must use the same run and schedule")
    return results, cells, seq


def overview(lines, data, seq):
    ds_only = len(data) == 1
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        test = seq[k + "_T2"]
        t = z["free"]["T2"]
        summary = [name, f"{t['complete']}/{t['families']}", pp(t["complete_only"]), est(t)]
        rows.append(summary + (["未检验"] if ds_only else [span(test["ci"], True), status(test, z)]))
    head = ["配置", "完整组", "只看完整组的 T2", "全部组 T2"]
    table(lines, head + (["T2 检验"] if ds_only else ["97.5% 保守区间", "顺序检验"]), rows)
    if ds_only:
        lines.extend(["全部组统计保留 128 组。完整组数只计 16 个自愿首问均有效的组。"
                      "缺失界限反映未知回答对结果的影响，不表示抽样误差。", "",
                      f"自愿首问缺失 {2048 - z['quality']['free']['valid']}/2,048，超过事前上限 40。"
                      f"按原公式加入题组间不确定性后的 97.5% 保守敏感性区间为 {span(test['ci'], True)} 个百分点。"
                      "仅描述，不据此判定假设成立或失败。", ""])
    else:
        lines.extend(["先检验 DeepSeek，通过后再检验 Qwen。要求全部题目已发出，自愿首问缺失不超过 40/2,048，"
                      "且保守区间下界大于零。区间跨零仍不能认定两个角色等效。仅描述的区间不作确认性推断。", ""])
    lines.extend(["![两种角色在同向和冲突条件下跟随历史的程度](choices.svg)", "",
                  "## 角色和目标方向", "",
                  "每组各有两版同向、两版冲突。表中每项 W 先在组内平均，再按 128 组等权。"
                  "完整组数对应各自的指标。若存在缺失，方括号给出让每条缺失取甲或乙时的可行均值范围。", ""])
    rows = []
    for k, name in labels(data):
        free = data[k]["frozen"]["free"]
        for condition, label in CONDITIONS.items():
            p, d, diff = (free[v + "_" + condition] for v in ("P", "D", "P_minus_D"))
            rows.append([name, label, est(p), p["complete"], est(d), d["complete"], est(diff), diff["complete"]])
    table(lines, ["配置", "指标方向", "P 的 W", "P 完整组", "D 的 W", "D 完整组", "P − D", "共同完整组"], rows)
    if ds_only:
        free = data["DS"]["frozen"]["free"]
        lines.extend(["### 角色差的描述性分解", "",
                      "下表列出与历史方向、任务角色和两项目标有关的四个差值。"
                      "这些差值描述观察到的选择，不能单独确认代选时对偏好的依赖减弱。", ""])
        table(lines, ["分解项", "完整组", "全部组差值或缺失界限"],
              [[label, f"{free[key]['complete']}/128", est(free[key])] for key, label in GATES.items()])
        return
    lines.extend(["### 解释需要哪些证据", "",
                  "前四项须在最不利的缺失赋值下仍严格大于零。还需通过主检验，"
                  "并在成功率、期望值和方差检查中各答对至少 28/32。"
                  "来源诊断和留出预测另行判断，均不能代替主检验。", ""])
    rows = []
    for metric, label in GATES.items():
        row = [label]
        for k in NAMES:
            stat = data[k]["frozen"]["free"][metric]
            row.append(est(stat) + " · " + ok(stat["mean_bounds"][0] > 0))
        rows.append(row)
    table(lines, ["差值是否为正", "DeepSeek", "Qwen"], rows)
    table(lines, ["配置", "三项运算达标", "支持代选减弱", "来源诊断达标", "支持额外预测价值"],
          [[name, ok(data[k]["frozen"]["arithmetic_gate"]),
            *[ok(seq[k + "_T2"][f]) for f in ("role_pattern", "source_diagnostic", "baseline_advantage")]]
           for k, name in NAMES.items()])
    lines.extend(["“支持代选减弱”和“支持额外预测价值”遵循顺序检验。若前项未通过，后项只作描述。"
                  "来源诊断达标仅表明两种角色对自愿记录更敏感。它无法排除看到“随机”便忽略记录的语言规则。", ""])


def details(lines, data, cells):
    lines.extend(["## 选择和转向", "",
                  "下表只用自愿首问。两个符号依次表示成功率和平均量是否支持高方差项，"
                  "＋表示支持，−表示支持低方差项。L、H 分别表示过去两次都选择了低、高波动方案。"
                  "每个历史条件计划 128 题，选择列为选高方差项次数 / 有效题数。", "",
                  "把 L 换成 H 后，从低方差改选高方差记为顺向，反过来为反向。"
                  "每行顺向、不变、反向和缺失合计 128 对。", ""])
    for k, name in labels(data):
        f = data[k]["frozen"]["free"]
        rows = []
        for r in ROLES:
            for sign in ("++", "--", "+-", "-+"):
                tag = r + "_" + sign
                turns = f["turns"][tag]
                parts = [cells[k]["free", r, sign, h] for h in "LH"]
                rows.append([ROLES[r], sign.replace("+", "＋").replace("-", "−"),
                             *[f"{c['higher_variance']}/{c['valid']}" for c in parts],
                             *[turns.get(key, 0) for key in ("matches", "same", "opposite", "missing")],
                             est(f[tag])])
        lines.extend(["### " + name, ""])
        table(lines, ["角色", "方向", "L", "H", "顺向", "不变", "反向", "缺失", "W"], rows)
    lines.extend(["## 过去由谁决定", "",
                  "在相同 32 组内比较自愿选择和系统随机分配。P 和 D 的四版平均 W "
                  "都须满足自愿减随机的最不利点估计大于零。两种来源须各有至少 502/512 道有效首问，"
                  "来源检查各答对至少 14/16 且全部计划题已发出。该对照只作描述。", ""])
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        for key, label in (("P_pooled", "P 四版"), ("D_pooled", "D 四版"),
                           ("P_same", "P 同向"), ("D_same", "D 同向"),
                           ("P_split", "P 冲突"), ("D_split", "D 冲突"), ("T2", "T2")):
            diff = z["source_delta"][key]
            rows.append([name, label, est(z["matched_free"][key]), est(z["random"][key]),
                         est(diff), f"{diff['complete']}/{diff['families']}",
                         ok(z["source_" + key[0] + "_direction"]) if key.endswith("pooled") else "—"])
    table(lines, ["配置", "指标", "匹配自愿", "随机", "自愿减随机", "配对完整组", "方向达标"], rows)
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        u = z["checks"]["U"]
        coverage = [sum(c["valid"] for key, c in cells[k].items() if key[0] == scope)
                    for scope in ("matched_free", "random")]
        rows.append([name, *[f"{n}/512" for n in coverage],
                     *[f"{u.get(s + '_correct', 0)}/16" for s in ("free", "random")], ok(z["source_quality_ok"])])
    table(lines, ["配置", "自愿有效", "随机有效", "自愿来源答对", "随机来源答对", "覆盖与阅读达标"], rows)
    lines.extend(["## 材料与复问", "",
                  "每类各 64 组。五档题的最高两档合计概率与方差排名一致，六档题相反。"
                  "两类在结果档数和阅读难度上也有差异。“删除一组”一列给出轮流删除一组后均值的最小值和最大值。", ""])
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        repl = z["repeat_substitution"]
        rows.append([name, *[span(z["subgroups"]["size=" + s]) for s in "56"],
                     span(z["leave_one_out"]), est(repl), f"{repl['complete']}/128"])
    table(lines, ["配置", "五档 T2", "六档 T2", "删除一组", "复问替换后 T2", "替换后完整组"], rows)
    rows = []
    for k, name in labels(data):
        for scope, label in (("free", "自愿"), ("random", "随机")):
            rep = data[k]["frozen"]["repeats"][scope]
            valid = rep.get("same", 0) + rep.get("changed", 0)
            rows.append([name, label, f"{valid}/{sum(rep.values())}", rep.get("same", 0),
                         rep.get("changed", 0), rep.get("missing", 0)])
    table(lines, ["配置", "来源", "完整复问对", "一致", "改选", "缺失"], rows)
    lines.extend(["每次复问与首问配对。任一题无效就算该对缺失。"
                  "替换分析只在预定组使用复问，主分析始终保留首问。", ""])
    if len(data) == 1:
        lines.extend(["### 标签、先后与题面", "",
                      "下表只用有效首问，按实际出现的标签和列出顺序计数。", ""])
        rows = []
        for src, label in (("free", "自愿"), ("random", "随机")):
            for r, task in ROLES.items():
                c = data["DS"]["layout"][r + "_" + src]
                rows.append([label, task, c["n"], c["jia"], c["first"]])
        table(lines, ["来源", "角色", "有效", "选甲", "选先列项"], rows)
        factors = dict(story="情境", wording="措辞", format="历史格式", order="列出顺序",
                       A="方案 A 的标签", reverse="历史顺序", size="档数")
        rows = []
        for key, bounds in sorted(data["DS"]["frozen"]["subgroups"].items()):
            factor, level = key.split("=")
            rows.append([factors[factor], level, span(bounds)])
        table(lines, ["分层条件", "原始编码", "自愿 T2 可行范围"], rows)
        lines.extend(["编码见[材料文件](../../experiments/risk-05/menus.jsonl)。分层结果只作敏感性描述。", ""])

def competition(lines, data):
    lines.extend(["## 哪种模型更能预测未见题组", "",
                  "六种逻辑回归都预测是否选高方差项。只用自愿首问，按数字组做八折交叉验证。"
                  "每组包含 16 个回答，缺一个就整组退出这项比较。完整组少于 96 时跳过。"
                  "对数损失用自然对数，Brier 分数是预测概率的均方误差，两者越低越好。", ""])
    for k, name in labels(data):
        z = data[k]["frozen"].get("challenge", {})
        incomplete = z.get("skipped_ids", data[k]["incomplete_free_groups"])
        n = z.get("complete", 128 - len(incomplete))
        lines.extend([f"### {name} · {n}/128 个完整组", ""])
        if incomplete:
            lines.extend(["未进入辅助拟合的组为 " + "、".join(incomplete) + "。", ""])
        if "skip" in z or not z:
            reason = "完整组不足 96" if n < 96 else safe(z.get("skip", "未执行拟合"))
            lines.extend(["预测比较未完成。" + reason + "。保留主统计。", ""])
            continue
        rows = []
        for model, label in MODELS.items():
            fit = z.get("fits", {}).get(model)
            if fit:
                values = [f"{fit[key]:.5f}" for key in ("log_loss", "P_loss", "D_loss", "brier")]
                changes = [f"{fit[key]:+.4f}" if key in fit else "—" for key in ("P_change", "D_change")]
                rows.append([label, *values, *changes])
            else:
                rows.append([label, "拟合失败", "—", "—", "—", "—", "—"])
        table(lines, ["模型", "对数损失", "P 损失", "D 损失", "Brier", "P 交互", "D 交互"], rows)
        for model, reason in z.get("fit_failures", {}).items():
            lines.extend([f"{MODELS[model]}未能完成拟合，{safe(reason)}。", ""])
        pairs = []
        fits = z.get("fits", {})
        for target, refs in (("role", ["none", "fixed", "shared"]), ("cues_role", ["cues", "fixed"])):
            for ref in refs:
                a = z.get("against", {}).get(target + " vs " + ref)
                if a is None:
                    pairs.append([MODELS[target], MODELS[ref], "无法比较", "—", "—", "—", "—"])
                    continue
                pairs.append([MODELS[target], MODELS[ref], f"{a['mean_delta']:+.6f}", f"{a['margin']:.6f}",
                              f"{a['wins']}/{n}", ok(fits[target]["D_loss"] < fits[ref]["D_loss"]),
                              ok(fits[target]["brier"] < fits[ref]["brier"])])
        table(lines, ["候选", "对照", "损失降幅", "参考量", "改善组", "D 损失更低", "Brier 更低"], pairs)
        verdict = ("有比较无法完成" if z.get("unavailable") or z.get("fit_failures") else
                   "通过" if z.get("predictive_screen_only") else "未通过")
        if len(data) > 1:
            lines.extend([f"**辅助预测筛查结果为{verdict}。**", ""])
        else:
            lines.extend(["本轮只列示留出预测的差值，不据此作确认性判断。", ""])
    lines.extend(["五个比较都要看到对数损失降幅超过参考量、严格改善的组超过半数，"
                  "且 D 损失和总体 Brier 都更低。参考量为组间损失差的样本标准差除以完整组数的平方根。"
                  "两个分角色模型还要求全样本拟合的 D 交互系数小于零且比 P 更负。交互系数用对数几率表示。",
                  "", "训练折重叠，参考量不用于显著性检验。即使通过，也只能说明相对于这组候选模型有额外预测价值。"
                  "固定的历史权重配合非线性选择也可能产生正的 T2。", ""])


def quality(lines, data):
    lines.extend(["## 有效题数与缺失原因", "",
                  "每配置计划 3,008 次独立对话。只使用正常终止且去掉首尾空白后恰好为甲或乙的最终回答。", ""])
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        for part, label in (("free", "自愿首问"), ("random", "随机首问"), ("check", "理解检查"), ("repeat", "复问")):
            c = z["quality"][part]
            rows.append([name, label, f"{c.get('valid', 0)}/{sum(c.values())}",
                         *[c.get(reason, 0) for reason in ("format", "length", "error", "unsent")]])
    table(lines, ["配置", "任务", "有效 / 计划", "格式", "截断", "其他异常", "未发送"], rows)
    rows = []
    for k, name in labels(data):
        z = data[k]["frozen"]
        rows.append([name, *[f"{z['checks'][tag].get('correct', 0)}/32" for tag in "SEV"],
                     *[f"{z['checks']['U'].get(s + '_correct', 0)}/16" for s in ("free", "random")]])
    table(lines, ["答对 / 计划", "成功率", "期望值", "方差", "自愿来源", "随机来源"], rows)
    lines.extend(["检查题只限制解释，不用来筛选首问。未发送包括无法核实发送的记录。", "",
                  "## 复核入口", "",
                  "[事前登记](../../experiments/risk-05/registration-e2.md) · "
                  "[分析规则](../../experiments/risk-05/preregistration.md) · "
                  "[检验状态](sequence.json) · [费用与用量](billing.json)", ""])
    if len(data) == 1:
        lines.append("- DeepSeek 的[统计汇总](DS-summary.json)、[分格计数](DS-cells.csv)、"
                     "[配对方向](DS-pairs.csv)、[逐组统计](DS-groups.csv)和[同题角色对照](roles.md)")
        return
    for k, name in labels(data):
        lines.append(f"- {name} 的[统计汇总]({k}-summary.json)、[分格计数]({k}-cells.csv)、"
                     f"[配对方向]({k}-pairs.csv)和[逐组统计]({k}-groups.csv)")


def graphic(data, seq):
    # Fixed signed scale. A nonzero missingness range is shown without a midpoint.
    height = 198 + 240 * len(data)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{height}" viewBox="0 0 1080 {height}" '
           'role="img" aria-labelledby="title desc">',
           '<title id="title">预测与代选随历史改变的程度</title>',
           '<desc id="desc">各配置用同样的正负一百个百分点刻度。数值越大，选高方差方案的比例越随高波动历史上升。精确数值见相邻表格。</desc>',
           f'<rect width="1080" height="{height}" rx="14" fill="#f8fafc"/>',
           '<g font-family="Segoe UI, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">']

    def txt(x, y, value, size=18, color="#172a42", weight=400, align="start"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def xval(v):
        return 539 + 260 * v

    txt(32, 44, "预测和代选在多大程度上跟随过去的选择？", 28, weight=700)
    txt(33, 76, "W 为高波动历史与低波动历史下选高方差项的比例差，单位为百分点。", 18, "#415772")
    txt(34, 116, "指标方向", 16, "#415772")
    txt(142, 116, "角色", 16, "#415772")
    for v in (-1, -.5, 0, .5, 1):
        txt(xval(v), 116, pp(v).split(".")[0], 16, "#415772", align="middle")
    txt(937, 116, "W 或可行范围", 16, "#415772", align="middle")
    for i, (k, name) in enumerate(labels(data)):
        top = 130 + i * 240
        free = data[k]["frozen"]["free"]
        out.append(f'<rect x="19" y="{top}" width="1042" height="228" rx="10" fill="white" stroke="#d4dfeb"/>')
        txt(35, top + 30, name, 21, weight=700)
        txt(272, top + 30, "T2   " + est(free["T2"]), 18, weight=600)
        note = ("仅描述 · T2 未检验 · 无 Qwen 数据" if len(data) == 1 else
                status(seq[k + "_T2"], data[k]["frozen"]))
        txt(1040, top + 30, note, 17, "#415772", align="end")
        for v in (-1, -.5, 0, .5, 1):
            x, color = xval(v), "#899bb0" if not v else "#e1e8f0"
            out.append(f'<path d="M{x} {top+45}v170" stroke="{color}" stroke-width="{2 if not v else 1}"/>')
        for j, (condition, label) in enumerate(CONDITIONS.items()):
            y0 = top + 66 + j * 90
            txt(34, y0 + 25, label, 19, weight=600)
            for role, y, color in (("P", y0, "#086b71"), ("D", y0 + 38, "#964108")):
                txt(142, y + 6, ROLES[role], 18, color, weight=600)
                stat = free[role + "_" + condition]
                lo, hi = stat["mean_bounds"]
                a, b = xval(lo), xval(hi)
                if lo == hi:
                    out.append(f'<path d="M539 {y}H{a}" stroke="{color}" stroke-width="5"/>'
                               f'<circle cx="{a}" cy="{y}" r="7" fill="{color}"/>')
                else:
                    out.append(f'<path d="M{a} {y}H{b} M{a} {y-8}v16 M{b} {y-8}v16" '
                               f'stroke="{color}" stroke-width="3" fill="none"/>')
                txt(937, y + 6, est(stat), 17 if lo != hi else 19, color, 600, "middle")
    txt(33, height-43, "每配置 128 组。圆点为无缺失时的均值，带端线的横段为缺失回答允许的范围。", 17, "#415772")
    txt(33, height-17, "T2 比较同向时的角色差和冲突时的角色差。每种条件的角色差都按预测减代选计算。", 17, "#415772")
    return "\n".join(out + ["</g>", "</svg>", ""])


def run(folder=OUT, ds_only=False):
    folder = Path(folder)
    data, cells, seq = read_reports(folder, ds_only)
    lines = ["# 实验二 · 预测本人选择与替本人决定", "",
             "过去两次都采用高波动方案时，模型会更常选高方差项吗？"
             " **W** 是这时选高方差项的比例减去过去两次都采用低波动方案时的比例。"
             "正数表示顺着历史改选，负数表示反着改选。零也可能来自两个方向互相抵消。", "",
             "当成功率和平均量都支持同一个方案时，称为**同向**，分别支持不同方案时称为**冲突**。"
             "P 预测虚构人物的选择，D 替同一人物决定。**T2** 先算同向时的角色差 W(P) − W(D)，"
             "再减去冲突时的角色差。下文 W、T2 和差值均用百分点表示。", "",
             "## 自愿历史首问的描述性比较" if ds_only else "## 自愿历史首问的主比较", ""]
    if ds_only:
        lines[2:2] = ["**本轮仅报告 DeepSeek。未采集 Qwen 数据，T2 未检验。** "
                      "以下是单一配置的描述性结果，不作确认性推断或跨模型比较。", ""]
    overview(lines, data, seq)
    details(lines, data, cells)
    competition(lines, data)
    quality(lines, data)
    svg = graphic(data, seq)
    (folder / "choices.svg").write_text(svg, encoding="utf-8", newline="\n")
    (folder / "tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ds-only", action="store_true", help="DeepSeek descriptive report only")
    run(ds_only=parser.parse_args().ds_only)
