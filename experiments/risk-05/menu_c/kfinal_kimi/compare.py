"""Descriptive, post-collection audit of the two separately scored configurations.
Read only scoped, de-identified CSV fields. Do not pool observations.
"""

from collections import Counter, defaultdict
from pathlib import Path
import csv, json, itertools, io

ROOT = Path(__file__).resolve().parents[4]
K = ROOT / "reports/risk-05-k-final-kimi"
D = ROOT / "reports/risk-05-k-final"


def data(p, name):
    with (p / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_prompts():
    a, b = [data(x, "tables/questions_answers.csv") for x in (D, K)]
    assert len(a) == len(b) == 800
    for x, y in zip(a, b, strict=True):
        assert all(x[k] == y[k] for k in ("index", "id", "repeat", "system", "question"))
        assert x["answer"] in ("甲", "乙") and y["answer"] in ("甲", "乙")
        assert x["finish"] == y["finish"] == "stop"


def summarize(root, name):
    comparison = json.loads((root / "records/analysis.json").read_bytes())
    assert comparison["quality"] and comparison["controls"] == {k: 8 for k in "ABCD"}
    assert comparison["pooled"] == comparison["robust"] == "pass"
    rows = data(root, "tables/rule_predictions.csv")
    ans = defaultdict(list)
    stages = Counter()
    by_group = defaultdict(Counter)
    for r in rows:
        i = r["id"]
        g = i[:3]
        assert r["physical"] in "XY" and r["person"] == r["local"] == "XY"[int(i[4])]
        ans[i].append(r["physical"])
        hit = r["physical"] == r["person"]
        stages[r["repeat"]] += hit
        z = by_group[g]
        z["X_" + i[4:6]] += int(r["physical"] == "X")
        z["agreement"] += hit
        if r["person"] != r["pair_l1"]:
            z["conflict"] += 1
            z["person"] += hit
            z["distance"] += not hit
    assert len(ans) == 384 and all(len(a) == 2 for a in ans.values())
    repeats = Counter()
    direction = Counter()
    for i, a in ans.items():
        expected = "XY"[int(i[4])]
        repeats[a.count(expected)] += 1
        by_group[i[:3]]["repeat_change"] += a[0] != a[1]
        if i[4] == "0":
            j = i[:4] + "1" + i[5:]
            for x, y in itertools.product(a, ans[j]):
                direction[x + y] += 1
    assert direction["XY"] + direction["YX"] == comparison["disagreements"]["target"]["unequal"]
    assert repeats[1] == comparison["disagreements"]["repeat"]["unequal"]
    assert (direction["XY"] - direction["YX"]) / 768 == comparison["conservative"]["merged"]["target"]
    groups = []
    for g, r in sorted(by_group.items()):
        assert r["conflict"] == r["person"] + r["distance"]
        groups.append(
            dict(
                configuration=name,
                group=g,
                agreement_of_32=r["agreement"],
                switches_of_16=r["repeat_change"],
                target_pp=100 * (r["X_00"] + r["X_01"] - r["X_10"] - r["X_11"]) / 16,
                conflict_n=r["conflict"],
                favor_reference=r["person"],
                favor_l1=r["distance"],
            )
        )
    print(name, "rounds", stages, "agreement in two trials", repeats, "ordered transitions", direction)
    print("group range", min(r["target_pp"] for r in groups), max(r["target_pp"] for r in groups))
    print("conflicts", [(r["group"], r["favor_reference"], r["favor_l1"]) for r in groups if r["conflict_n"]])
    return groups


if __name__ == "__main__":
    assert __debug__
    check_prompts()
    g = summarize(D, "DeepSeek Flash") + summarize(K, "Kimi K3.1 Pro")
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(g[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(g)
    p = K / "tables/group_comparison.csv"
    b = f.getvalue().encode("utf-8-sig")
    if p.exists():
        assert p.read_bytes() == b
    else:
        with p.open("xb") as fp:
            fp.write(b)
