"""研究 05 独立复核：按来源、角色、结算、版本重排两家官方配置的实验一首答。

只读 reports/risk-05-transfer/data/matched.csv，不调用任何模型，不读取 Qwen 或预试回答。
输出两张表：历史方向对“选更易达线项”的影响，以及作废条件下每个数字组的低/高历史作答型式。
属于看过结果后的探索性复算，不改变原 T1、A、T2 的判断。
"""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

MODELS = ("DS", "Kimi")
VALID = ("甲", "乙")
SOURCE = {"free": "本人自选", "random": "系统分配"}
ROLE = {"P": "预测", "D": "代选"}
COND = {"F": "作废", "M": "只记录"}


def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8", newline="")))
    return [r for r in rows if r["module"] == "core"]


def history_table(core):
    tab = defaultdict(lambda: [0, 0])
    for r in core:
        for m in MODELS:
            if r[m] in VALID:
                k = (m, r["source"], r["role"], r["condition"], r["cell"], r["history"])
                tab[k][0] += r[m] == r["easy"]
                tab[k][1] += 1
    out = ["|配置|历史来源|角色|结算|版本|低波动历史选易达线|高波动历史选易达线|差（百分点）|",
           "|---|---|---|---|---|---:|---:|---:|"]
    for m in MODELS:
        for s in SOURCE:
            for role in ROLE:
                for c in COND:
                    for cell in ("C", "R"):
                        lo = tab[(m, s, role, c, cell, "L")]
                        hi = tab[(m, s, role, c, cell, "H")]
                        d = 100 * (lo[0] / lo[1] - hi[0] / hi[1])
                        out.append(f"|{m}|{SOURCE[s]}|{ROLE[role]}|{COND[c]}|{cell}|"
                                   f"{lo[0]}/{lo[1]}|{hi[0]}/{hi[1]}|{d:+.1f}|")
    return out


def pattern_table(core):
    by = defaultdict(dict)
    for r in core:
        if r["source"] == "free" and r["condition"] == "F":
            by[(r["role"], r["menu"], r["cell"])][r["history"]] = r
    names = ["低易/高非易（随达线）", "低非易/高易（随最终波动）", "两史都选易达线", "两史都选非易", "有缺失"]
    out = ["|配置|角色|版本|" + "|".join(names) + "|", "|---|---|---|" + "---:|" * len(names)]
    for m in MODELS:
        for role in ROLE:
            for cell in ("C", "R"):
                c = Counter()
                for (ro, _, ce), d in by.items():
                    if ro != role or ce != cell:
                        continue
                    a, b = d["L"][m], d["H"][m]
                    if a not in VALID or b not in VALID:
                        c[names[4]] += 1
                        continue
                    eL, eH = a == d["L"]["easy"], b == d["H"]["easy"]
                    c[names[{(True, False): 0, (False, True): 1, (True, True): 2, (False, False): 3}[(eL, eH)]]] += 1
                out.append(f"|{m}|{ROLE[role]}|{cell}|" + "|".join(str(c[n]) for n in names) + "|")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("matched")
    ap.add_argument("out")
    a = ap.parse_args()
    core = load(a.matched)
    assert len(core) == 1024, len(core)
    text = ["# 两家官方配置实验一首答的离线重排", "",
            "事后探索。只读 matched.csv 的 1,024 个首问位置，每格分母为该配置有效回答。", "",
            "## 表 1　历史方向对选择更易达线项的影响", "", *history_table(core), "",
            "## 表 2　本人自选、作废条件下每个数字组的两种历史作答型式", "", *pattern_table(core), ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(text), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
