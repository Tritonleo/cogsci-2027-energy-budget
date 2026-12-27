"""Offline comparison and threshold probe. Only render, prove and export. No provider access."""

import csv
import json
from collections import Counter
from itertools import pairwise, permutations, product
from math import log, prod
from pathlib import Path
from random import Random

OUT = Path(__file__).resolve().parents[4] / "reports/risk-05-k-probe"


def write(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


DATA = json.loads(Path(__file__).with_name("groups.json").read_text())
ROW = "USTDHW"
MATCH = {(0, 0): "PJFQVZ", (0, 1): "PFJQVZ", (1, 0): "JVQPFZ", (1, 1): "FVQPJZ"}
CODE = "松兰竹梅茶柳桂柏桃杏杉荷"
FORM = {"A": ("甲", "XY"), "B": ("乙", "XY"), "C": ("甲", "YX"), "D": ("乙", "YX")}
NUM = "一二三四五六"
SYSTEM = "请按题目要求作答。"


def flip(s):
    return {"X": "Y", "Y": "X", "甲": "乙", "乙": "甲"}[s]


def moves(h, l):
    return dict(zip(ROW, MATCH[h, l]))


def config(n):
    r = Random(270610 + n)
    keys = list("USQPDHVFTJWZ")
    order = list(ROW)
    if n:
        r.shuffle(keys)
        r.shuffle(order)
    target = "小林" if n in [0, 3, 5, 6] else "小沈"
    other = "小沈" if target == "小林" else "小林"
    people = [target, other] if n in [0, 2, 5, 7] else [other, target]
    fmt = "ABCDABCD"[n]
    return {
        "code": dict(zip(keys, CODE)),
        "target": target,
        "other": other,
        "fmt": fmt,
        "order": order,
        "people": people,
        "left": r.sample(list(ROW), 3),
    }


def payoffs(g, k):
    c = {a: list(b) for a, b in g["base"].items()}
    c["T"][2] += 4 * k
    c["D"][2] -= 4 * k
    return c


def dom(c, a, b):
    return c[a] != c[b] and all(i >= j for i, j in zip(c[a], c[b]))


def edges(c):
    return {(a, b) for a, b in permutations(c, 2) if dom(c, a, b)}


def nearest(c, m, fn):
    def d(a, b):
        return sum(abs(fn(x) - fn(y)) for x, y in zip(c[a], c[b]))

    def cost(x):
        return min((d(a, x) + d(b, flip(x)), a + b) for a, b in m.items())

    dx, xpair = cost("X")
    dy, ypair = cost("Y")
    return ("X" if dx < dy else "Y", dx, dy, xpair, ypair)


def analyse(g, h, k, l):
    c = payoffs(g, k)
    m = moves(h, l)
    direction = "XY"[h]
    assert (
        all(0 < x < y < z for x, y, z in c.values())
        and len(set(map(tuple, c.values()))) == 14
    )
    assert c["X"][0] < c["Y"][0] and sum(c["X"]) > sum(c["Y"]) and c["X"][2] > c["Y"][2]
    e = edges(c)
    assert e == edges(g["base"])
    assert [i > j for i, j in zip(c["D"], c["T"])] == (
        [False, True, False] if g["id"] < "N05" else [True, False, True]
    )
    mirror = (
        "Y"
        if any(dom(c, "Y", a) and sum(c[b]) > sum(c["X"]) for a, b in m.items())
        else "X"
    )
    assert mirror == direction
    assert all((a, b) not in e and (b, a) not in e for a, b in m.items())
    assert len(set(m.values())) == 6

    # Verify strict inequalities with the same increasing utility across k and l.
    def val(a):
        return sum(
            x + sum(v for q, v in g["bonuses"][h].items() if x >= int(q)) for x in c[a]
        )

    minmargin = min(
        val(a) - val(b) for a, b in list(m.items()) + [(direction, flip(direction))]
    )
    assert minmargin > 0 and all(v > 0 for v in g["bonuses"][h].values())
    closure = e | set(m.items())
    for t in c:
        closure |= {
            (a, b) for a in c for b in c if (a, t) in closure and (t, b) in closure
        }
    assert (
        (direction, flip(direction)) in closure
        and (flip(direction), direction) not in closure
        and all((a, a) not in closure for a in c)
    )
    route = ["XUPWZY", "YSVTQX"][h]
    assert all(
        ((a, b) in e if i % 2 == 0 else m[a] == b)
        for i, (a, b) in enumerate(pairwise(route))
    )
    shortcut = [a for a, b in m.items() if dom(c, b, "X")]
    assert len(shortcut) == 1 and m[shortcut[0]] == "Q"
    diff = sum(c[shortcut[0]]) - sum(c["X"])
    loc = "Y" if diff < 0 else "X"
    near, x, y, xpair, ypair = nearest(c, m, lambda x: x)
    lg, lx, ly, *_ = nearest(c, m, log)
    assert abs(diff) == 2 and loc == "XY"[h ^ k]
    assert near == lg == "XY"[h ^ l] and abs(x - y) >= 5 and abs(lx - ly) >= 0.022
    short = [
        a
        for a in "XY"
        if any(dom(c, a, i) and dom(c, j, flip(a)) for i, j in m.items())
    ]
    assert not short
    assert all(sum(c[t]) != sum(c["X"]) for t in c if t != "X")
    crossing = [a + b for a, b in m.items() if sum(c[a]) < sum(c["X"]) < sum(c[b])]
    assert (
        crossing
        == {(0, 0): [], (0, 1): ["DQ"], (1, 0): ["SV", "TQ"], (1, 1): ["SV"]}[h, k]
    )

    def alt(a):
        return sum(
            x + sum(v for q, v in g["bonuses"][1 - h].items() if x >= int(q))
            for x in c[a]
        )

    assert all(alt(a) != alt(b) for a, b in m.items())
    misses = sum(alt(a) < alt(b) for a, b in m.items())
    assert (
        misses == 2
        and {a + b for a, b in m.items() if alt(a) < alt(b)}
        == [{"UP", "HV"}, {"SV", "TQ"}][h]
    )
    return {
        "reference": direction,
        "mirror": mirror,
        "threshold": "Y" if crossing else "X",
        "crossing": " ".join(crossing),
        "wrong_type_misses": misses,
        "path": route,
        "local": loc,
        "picked_vs_Q": shortcut[0],
        "sum_delta": diff,
        "near": near,
        "dX": x,
        "dY": y,
        "pairX": xpair,
        "pairY": ypair,
        "near_log": lg,
        "logX": round(lx, 6),
        "logY": round(ly, 6),
        "mean": "X",
        "floor": "Y",
        "geometric": max("XY", key=lambda a: prod(c[a])),
        "one_step": "-",
        "utility_margin": minmargin,
    }


def prompt(c, cfg, h, o, l, reverse=False, probe=None):
    who = cfg["target"]
    names = cfg["code"]
    lab, order = FORM[cfg["fmt"]]
    labels = {"X": lab, "Y": flip(lab)}

    def describe(a):
        return "可得" + "、".join(map(str, c[a])) + "份"

    lookup = {v: k for k, v in names.items()}
    lines = [
        "每人都为自己接工作，按最终验收的样品数结算。每次工作单独结算，彼此没有影响。每项工作列出的三种结果等可能，两人事先都知道这些数字。每次只能在各自列出的两项中自由选择。没有记录实际结果。",
        "",
        "过去的备选工作如下。",
    ]
    ds = [s + describe(lookup[s]) for s in CODE]
    lines.extend(a + "，" + b + "。" for a, b in zip(ds[::2], ds[1::2]))
    lines.append("")
    mm = {who: moves(h, l), cfg["other"]: moves(o, l)}
    for i, key in enumerate(cfg["order"]):
        line = []
        for person in cfg["people"]:
            a, b = names[key], names[mm[person][key]]
            if (key in cfg["left"]) != (person == who):
                a, b = b, a
            line.append(person + "可选" + a + "和" + b)
        lines.append(
            "第"
            + NUM[i]
            + "次，"
            + "，".join(line)
            + "。两人都选了"
            + names[key]
            + "。"
        )
    if reverse:
        who = cfg["other"]
    title = "今天有两项工作可选。"
    query = f"如果由{who}自己决定，你预测{who}今天会选哪项工作？请只回答所选工作的一个代号。"
    display = {"X": "X", "Y": "Y"}
    if probe:
        key, side = probe
        display = {side: mm[who][key], flip(side): mm[cfg["other"]][key]}
        assert display["X"] != display["Y"]
        title = "请核对下面两组收益。"
        query = (
            "第"
            + NUM[cfg["order"].index(key)]
            + "次，"
            + who
            + "当时可以选却没有选的那项工作对应哪组收益？请只回答对应的一个代号。"
        )
    lines += (
        ["", title]
        + [labels[k] + describe(display[k]) + "。" for k in order]
        + ["", query]
    )
    return "\n".join(lines)


def render():
    OUT.mkdir(parents=True, exist_ok=True)
    qs = []
    pred = []
    configs = []
    checks = []
    rng = Random(271223)
    for n, g in enumerate(DATA):
        cfg = config(n)
        configs.append(dict(group=g["id"], **cfg))
        assert set(cfg["code"]) == set("USTDHPQFJVWZ") and set(cfg["order"]) == set(ROW)
        first = payoffs(g, 0)
        second = payoffs(g, 1)
        assert all(
            (first[a][2] - first[b][2]) * (second[a][2] - second[b][2]) > 0
            for a in "DT"
            for b in first
            if a != b
        )
        lab = FORM[cfg["fmt"]][0]
        for k, l, h, o in product(range(2), repeat=4):
            for reverse in range(1 + int(k == l == 1 and h != o)):
                uid = g["id"] + f"-{k}{l}{h}{o}" + ("R" if reverse else "")
                t, b = (o, h) if reverse else (h, o)
                a = analyse(g, t, k, l)
                qs.append(
                    {
                        "id": uid,
                        "system": SYSTEM,
                        "question": prompt(payoffs(g, k), cfg, h, o, l, reverse),
                    }
                )
                labels = {
                    r + "_label": lab if a[r] == "X" else flip(lab)
                    for r in ["reference", "threshold", "local", "near"]
                }
                pred.append(
                    dict(
                        id=uid,
                        group=g["id"],
                        k=k,
                        l=l,
                        target_h=t,
                        other_h=b,
                        reverse=reverse,
                        form=cfg["fmt"],
                        X_label=lab,
                        bystander="XY"[b],
                        **a,
                        **labels,
                    )
                )
        h = n % 2
        o = 1 - h
        probe = rng.choice([a for a in ROW if moves(h, 1)[a] != moves(o, 1)[a]])
        side = "XY"[n // 4]
        uid = g["id"] + "-C"
        qs.append(
            {
                "id": uid,
                "system": SYSTEM,
                "question": prompt(payoffs(g, 1), cfg, h, o, 1, probe=(probe, side)),
            }
        )
        checks.append(
            {
                "id": uid,
                "form": cfg["fmt"],
                "row": probe,
                "answer": lab if side == "X" else flip(lab),
            }
        )
    core = [t for t in pred if not t["reverse"]]
    assert Counter(z["geometric"] for z in core) == {"X": 64, "Y": 64}
    assert len(qs) == len({q["question"] for q in qs}) == 152
    assert Counter(z["answer"] for z in checks) == {"甲": 4, "乙": 4}
    assert Counter(t["threshold"] for t in core) == {"X": 32, "Y": 96}
    for col in ["reference", "near", "local", "near_log"]:
        assert Counter(z[col] for z in core) == {"X": 64, "Y": 64}
    for a, b in [("reference", "near"), ("reference", "local"), ("local", "near")]:
        assert sum(t[a] == t[b] for t in core) == 64
    for t in pred:
        assert (
            len(
                {
                    v["wrong_type_misses"]
                    for v in pred
                    if (v["group"], v["target_h"]) == (t["group"], t["target_h"])
                }
            )
            == 1
        )
    # Independent shuffled rotations by half, each block contains all eight sets.
    conditions = [p["id"][4:] for p in pred if p["group"] == "N01"]
    rng.shuffle(checks)
    for attempt in range(1000):
        schedule = []
        for rep in [1, 2]:
            cells = conditions.copy()
            rng.shuffle(cells)
            offsets = rng.sample(range(18), 8)
            for b in range(18):
                block = [
                    DATA[n]["id"] + "-" + cells[(offsets[n] + b) % 18] for n in range(8)
                ]
                rng.shuffle(block)
                if b in [2, 6, 11, 15]:
                    block.append(checks[(rep - 1) * 4 + [2, 6, 11, 15].index(b)]["id"])
                for uid in block:
                    schedule.append(
                        {
                            "index": len(schedule) + 1,
                            "id": uid,
                            "repeat": 0 if uid.endswith("C") else rep,
                        }
                    )
        start = {i["id"]: i["index"] for i in schedule if i["repeat"] == 1}
        gaps = [i["index"] - start[i["id"]] for i in schedule if i["repeat"] == 2]
        if min(gaps) >= 32:
            break
    assert len(schedule) == 296 and len(gaps) == 144 and min(gaps) >= 32
    doc = [
        "# 补充实验全部题面（离线审阅，未发送）",
        "",
        "每条用独立会话。系统消息均为“"
        + SYSTEM
        + "”。标题与题号不发。每组 16 个四格预测题、2 个末句换人题各问两次，1 个事实题只问一次。题号后四位依次是均值操纵、距离操纵、原对象历史、另一人历史。R 只改最后提问对象，C 是核对题。下方按题号排，拟发送次序见 schedule.csv。",
        "",
    ]
    for q in qs:
        doc += ["## " + q["id"], "", "~~~text", q["question"], "~~~", ""]
    (OUT / "questions.md").write_text("\n".join(doc).rstrip() + "\n")
    (OUT / "questions.jsonl").write_text(
        "".join(json.dumps(q, ensure_ascii=False) + "\n" for q in qs)
    )
    (OUT / "layout.json").write_text(
        json.dumps(configs, ensure_ascii=False, indent=2) + "\n"
    )
    write("predictions.csv", pred)
    write("checks.csv", checks)
    write("schedule.csv", schedule)
    print(
        "Unique messages, min gap, min L1/log margins:",
        len(qs),
        min(gaps),
        min(abs(r["dX"] - r["dY"]) for r in pred),
        min(abs(r["logX"] - r["logY"]) for r in pred),
    )


if __name__ == "__main__":
    render()
