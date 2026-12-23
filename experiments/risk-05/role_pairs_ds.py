"""Exploratory summaries of the sealed DS first answers. No model fitting or tests."""
import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction

from analyze_e2 import OUT, BASE, require, table
from present_e2 import table as markdown, span
from stimuli import moments

STRATA = {
    "agree": "同向，历史也支持共同领先项",
    "oppose": "同向，历史支持另一项",
    "success": "冲突，历史支持高达线率项",
    "mean": "冲突，历史支持高均值项",
}


def other(letter):
    return "乙" if letter == "甲" else "甲"


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def bind(m, r):
    a, b = m["A"], m["B"]
    rows = m["cells"][r["cell"]]
    sa, sb = [moments(row, m["cut"]) for row in rows]

    def leader(x, y):
        return a if x > y else b if x < y else ""

    s, e, v = (leader(x, y) for x, y in zip(sa, sb))
    require((s, e, v) == (r["leader"], r["mean_leader"], r["variance_leader"]), r["ticket"])
    cond = leader(Fraction(sa[1], sa[0]), Fraction(sb[1], sb[0]))
    top = leader(*(sum(p for p, t in sorted(row, key=lambda z: z[1])[-2:]) for row in rows))
    require(top == (v if len(rows[0]) == 5 else other(v)), "Top two")
    hist = v if r["history"] == "H" else other(v)
    top_hist = top if r["history"] == "H" else other(top)
    typ = ("agree" if s == hist else "oppose") if s == e else ("success" if s == hist else "mean")
    return typ, {"按历史匹配方差": hist, "达线率更高": s, "无条件均值更高": e,
                 "成功时平均量更高": cond, "方差更高": v, "按历史匹配最高两档机会": top_hist,
                 "甲": "甲", "先列出的方案": r["first"]}


def run(out=OUT, base=BASE):
    z = json.loads((out / "DS-summary.json").read_bytes())
    require(z["configuration"] == "DS" and z["frozen"]["descriptive_only"], "Scope")
    menus = {m["id"]: m for m in map(json.loads, (base / "menus.jsonl").read_bytes().splitlines()) if m["study"] == 2}
    plans = defaultdict(dict)
    concordance = defaultdict(Counter)
    for r in read_rows(out / "DS-items.csv"):
        if r["module"] != "core" or r["source"] != "free":
            continue
        typ, rules = bind(menus[r["group"]], r)
        y, role = r["result"], r["role"]
        ok = y in ("甲", "乙")
        hit = int(r["match_variance"]) if ok else None
        if ok:
            require(hit == int(y == rules["按历史匹配方差"]), "History target")
        plans[(typ, r["group"], r["cell"], r["history"])][role] = (r["ticket"], hit)
        for metric, target in rules.items():
            c = concordance[metric, role]
            c.update(tied=int(not target), valid=int(ok and bool(target)), agree=int(y == target))
    require(len(plans) == 1024, "Role pairs")
    counts = defaultdict(Counter)
    rows = []
    for (typ, g, cell, history), pair in sorted(plans.items()):
        p, d = pair["P"][1], pair["D"][1]
        code = "missing" if None in (p, d) else f"{p}{d}"
        c = counts[typ]
        c[code] += 1
        # The quantity is P(history match) minus D(history match), allowing each missing answer to vary.
        c["lo"] += (0 if p is None else p) - (1 if d is None else d)
        c["hi"] += (1 if p is None else p) - (0 if d is None else d)
        rows.append(dict(stratum=typ, group=g, cell=cell, history=history, P=pair["P"][0], D=pair["D"][0],
                         P_matches_history=p, D_matches_history=d, both_valid=int(code != "missing")))
    table(out / "DS-role-pairs.csv", rows)
    lines = ["# 只换最后一问，选择会怎样变？", "",
             "探索性分解。只看 2,048 条自愿首问。每一对题的虚构人物、以往记录、方案和授权完全相同。"
             "P 问本人会选什么，D 问模型替本人选什么。两次回答来自独立对话。", "",
             "把过去两次自选较稳定方案、现在选低方差项，或过去两次选波动大、现在也选高方差项，称作匹配历史。"
             "以下每行 256 对，来自 128 个数字组。缺任一答的题对单列。最后一列纳入残缺对中仍已知的单个答案，"
             "显示 P 减 D 的匹配比例差允许范围，单位为百分点。", ""]
    matrix = []
    for typ, label in STRATA.items():
        d = counts[typ]
        ns = [d[key] for key in ("11", "10", "01", "00", "missing")]
        require(sum(ns) == 256, typ)
        bounds = [d["lo"] / 256, d["hi"] / 256]
        if typ == "oppose":
            require(bounds == z["frozen"]["free"]["D_minus_P_joint_against_history"]["mean_bounds"],
                    "Role contrast differs")
        matrix.append([label, *ns, span(bounds)])
    markdown(lines, ["条件", "两者匹配", "仅 P 匹配", "仅 D 匹配", "两者均不匹配", "缺失", "P − D"], matrix)
    lines.extend(["第二行中，离开历史就意味着改选同时有较高达线率和均值的一方。"
                  "因此该行的匹配率 P 减 D，等于共同领先项选择率 D 减 P。其他行不能这样解释。"
                  "单题角色差不等于 T2。复问不一致也会造成单对分歧。", "",
                  "[全部角色配对](DS-role-pairs.csv) · [全量问答](qa/README.md) · [分格与敏感性](tables.md)", "",
                  "## 与简单规则的吻合次数", "",
                  "只统计规则能区分两项且最终回答有效的题。分母按角色分别列出。"
                  "成功时平均量只在正结果内归一化，均值则包含失败的零。"
                  "最高两档规则给求稳历史选较低的最高两档概率，给高波动历史选较高的概率。"
                  "这些规则可能给出相同选择，吻合次数不等于识别了决策算法。", ""])
    rule_rows = []
    for metric in dict.fromkeys(k[0] for k in concordance):
        p, d = [concordance[metric, r] for r in "PD"]
        require(p["tied"] == d["tied"], metric)
        rule_rows.append([metric, *[f"{c['agree']}/{c['valid']}" for c in (p, d)], p["tied"]])
    markdown(lines, ["规则", "P 预测", "D 代选", "每角色规则打平题数"], rule_rows)
    (out / "roles.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    run()
