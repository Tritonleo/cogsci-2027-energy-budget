"""Offline design review only. Regenerate public materials and a counterbalanced order.
No network, service client, credentials or dispatch path.
"""

import csv
import json
import random
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = ROOT / "reports"
OUT = BASE / "risk-05-k-shift"
sys.path.insert(0, str(HERE.parent / "kprobe"))
import design as prior


def csvread(f):
    with f.open(encoding="utf-8-sig") as src:
        return list(csv.DictReader(src))


def save(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def records(p):
    return {r["id"]: r for r in map(json.loads, p.read_text().splitlines())}


def all_questions():
    probe = records(BASE / "risk-05-k-probe/questions.jsonl")
    old = records(BASE / "risk-05-k-final/data/messages.jsonl")
    latest = records(BASE / "risk-05-k-last/questions.jsonl")
    prev = csvread(BASE / "risk-05-k-probe/results/questions_answers.csv")
    prev = [r for r in prev if r["kind"] == "core"]
    assert len(prev) == 256
    assert all(
        all(r[k] == probe[r["id"]][k] for k in ("system", "question")) for r in prev
    )
    items = {}

    def add(
        uid,
        arm,
        text,
        lab="",
        key="",
        source="",
        target="",
        other="",
        k="",
        l="",
        source_label="",
    ):
        assert uid not in items
        assert (arm == "check") == bool(key)
        assert (arm != "check") == bool(lab)
        items[uid] = {
            "id": uid,
            "arm": arm,
            "group": uid[:3],
            "k": k,
            "l": l,
            "target_h": target,
            "other_h": other,
            "x_label": lab,
            "key": key,
            "source": source,
            "source_label": source_label,
            "system": prior.SYSTEM,
            "question": text,
        }

    checks = []
    for n, g in enumerate(prior.DATA):
        name = g["id"]
        cfg = prior.config(n)
        lab = prior.FORM[cfg["fmt"]][0]
        for k, l, h, o in product(range(2), repeat=4):
            uid = f"{name}-{k}{l}{h}{o}"
            values = prior.payoffs(g, k)
            q = prior.prompt(values, cfg, h, o, l)
            assert q == probe[uid]["question"] and probe[uid]["system"] == prior.SYSTEM
            a = prior.analyse(g, h, k, l)
            assert (
                a["reference"] == "XY"[h] and a["near"] == a["near_log"] == "XY"[h ^ l]
            )
            assert a["threshold"] == "XY"[int(k or h)] and a["local"] == "XY"[h ^ k]
            # Constancy of the likelihood under both sets of proposed utilities.
            for typ in range(2):

                def value(job, values=values, bonuses=g["bonuses"][typ]):
                    return sum(
                        x + sum(b for j, b in bonuses.items() if x >= int(j))
                        for x in values[job]
                    )

                for hist in (h, o):
                    choices = prior.moves(hist, l)
                    changed = [
                        c
                        for c, d in choices.items()
                        if prior.moves(hist, 1 - l)[c] != d
                    ]
                    assert len(changed) == 2 and all(
                        value(c) > value(choices[c]) for c in changed
                    )
                    assert sum(value(c) < value(d) for c, d in choices.items()) == 2 * (
                        hist != typ
                    )
            add(
                uid,
                "core",
                q,
                lab,
                source=uid,
                target=h,
                other=o,
                k=k,
                l=l,
                source_label="实验二原文",
            )
            checks.append(
                {
                    "id": uid,
                    "reference": a["reference"],
                    "mean_crossing": a["threshold"],
                    "dominance_crossing": a["local"],
                    "nearest": a["near"],
                    "nearest_log": a["near_log"],
                    "mirror": a["mirror"],
                    "high_mean": "X",
                    "high_min": "Y",
                    "first": prior.FORM[cfg["fmt"]][1][0],
                    "fixed_jia": "X" if lab == "甲" else "Y",
                    "dX": a["dX"],
                    "dY": a["dY"],
                }
            )
        tails = {
            v["question"].split("今天有两项工作可选。")[1]
            for v in items.values()
            if v["group"] == name
        }
        assert len(tails) == 1
        base = (
            "小林和小沈都为自己接工作，按最终验收的样品数结算。每项工作列出的三种结果等可能，两人事先都知道这些数字。\n\n今天有两项工作可选。"
            + tails.pop()
        )
        add(name + "-B", "baseline", base, lab, source_label="新编无历史题")
        # Query one of the two rejection swaps in the target's history.
        # The other worker always has the opposite history. The two displayed
        # yields are the target's possible rejections, with a constant ordering.
        h = (1, 0, 0, 1, 0, 1, 1, 0)[n]
        o = 1 - h
        k = (0, 0, 1, 1, 1, 1, 0, 0)[n]
        changed = [
            c for c in cfg["order"] if prior.moves(h, 0)[c] != prior.moves(h, 1)[c]
        ]
        accepted = changed[(n // 2) % 2]
        left = n % 2
        labels = ["甲", "乙"]
        if n in (2, 3, 6, 7):
            labels.reverse()
        c = prior.payoffs(g, k)
        options = [prior.moves(h, l)[accepted] for l in (left, 1 - left)]
        assert len(set(options)) == 2
        display = "\n".join(
            a + "可得" + "、".join(map(str, c[v])) + "份。"
            for a, v in zip(labels, options)
        )
        idx = cfg["order"].index(accepted)
        for l in [0, 1]:
            uid = f"{name}-{k}{l}{h}{o}"
            first = probe[uid]["question"].split("今天有两项工作可选。")[0]
            q = (
                first
                + "请核对下面两组收益。\n"
                + display
                + "\n\n第"
                + prior.NUM[idx]
                + "次，"
                + cfg["target"]
                + "当时可以选却没有选的那项工作对应哪组收益？请只回答对应的一个代号。"
            )
            key = labels[options.index(prior.moves(h, l)[accepted])]
            add(
                name + "-F" + str(l),
                "check",
                q,
                key=key,
                source=uid,
                k=k,
                l=l,
                target=h,
                other=o,
                source_label="新编事实核对",
            )
    for uid, row in latest.items():
        if not uid.startswith("G") or int(uid[1:3]) < 17:
            continue
        msg = old[uid]["messages"]
        assert (
            row["system"] == msg[0]["content"] == prior.SYSTEM
            and row["question"] == msg[1]["content"]
        )
        add(
            uid,
            "anchor",
            row["question"],
            row["x_label"],
            target=int(uid[4]),
            other=int(uid[5]),
            source=uid,
            source_label="实验一与三原文",
        )
    assert Counter(r["arm"] for r in items.values()) == {
        "core": 128,
        "anchor": 16,
        "baseline": 8,
        "check": 16,
    }
    assert len({r["question"] for r in items.values()}) == 168
    for l in [0, 1]:
        assert Counter(
            r["key"] for r in items.values() if r["arm"] == "check" and r["l"] == l
        ) == {"甲": 4, "乙": 4}
    return items, checks


def schedule(items):
    # Each time block includes eight matched core pairs (one per payoff set and
    # one per combination of k, h and o), a matched anchor pair, baseline and check.
    r = random.Random(2026122807)
    arrangements = list(product(range(2), repeat=3))
    r.shuffle(arrangements)
    groups = list(range(8))
    r.shuffle(groups)
    offsets = list(range(8))
    r.shuffle(offsets)
    first = set(r.sample(range(8), 4))
    # XOR indices allow each group and each block to start with each condition
    # equally often. Each matched pair reverses order in the second wave.
    flip_bit = r.randrange(2)
    plan = []
    for wave in (0, 1):
        blocks = offsets[:] if wave == 0 else offsets[3:] + offsets[:3]
        for j, t in enumerate(blocks):
            pairs = []
            for a, n in enumerate(groups):
                k, h, o = arrangements[a ^ t]
                l = (a % 2) ^ ((t >> 1) % 2) ^ wave ^ flip_bit
                pairs.append(
                    (f"N{n + 1:02d}-{k}{l}{h}{o}", f"N{n + 1:02d}-{k}{1 - l}{h}{o}")
                )
            assert sum(items[x]["l"] for x, y in pairs) == 4
            anchor = sorted(i for i in items if i.startswith(f"G{17 + t:02d}"))
            if (t in first) ^ bool(wave):
                anchor.reverse()
            pairs.append(tuple(anchor))
            b = f"N{1 + (t + 3) % 8:02d}-B"
            f = f"N{1 + t:02d}-F{(t % 2) ^ wave}"
            pairs.append((b, f) if (t % 2) ^ wave else (f, b))
            r.shuffle(pairs)
            for half in range(2):
                for pair in pairs:
                    uid = pair[half]
                    plan.append(
                        {
                            "slot": len(plan) + 1,
                            "wave": wave + 1,
                            "block": 8 * wave + j + 1,
                            "id": uid,
                            "arm": items[uid]["arm"],
                        }
                    )
    assert len(plan) == 320
    seen = defaultdict(list)
    for p in plan:
        seen[p["id"]].append(p["slot"])
    assert set(seen) == set(items)
    assert all(
        len(slots) == 1
        if items[i]["arm"] == "check"
        else len(slots) == 2 and slots[1] - slots[0] >= 40
        for i, slots in seen.items()
    )
    for wave in (1, 2):
        wave_ids = [x["id"] for x in plan if x["wave"] == wave]
        assert len(set(wave_ids)) == 160
        assert Counter(items[i]["arm"] for i in wave_ids) == {
            "core": 128,
            "anchor": 16,
            "baseline": 8,
            "check": 8,
        }
        for row in items.values():
            if row["arm"] == "core" and not row["l"]:
                uid = row["id"]
                other = uid[:5] + "1" + uid[6:]
                assert abs(wave_ids.index(other) - wave_ids.index(uid)) == 10
                assert (seen[uid][0] < seen[other][0]) != (
                    seen[uid][1] < seen[other][1]
                )
    print(
        "Minimum repeated prompt spacing",
        min(v[1] - v[0] for v in seen.values() if len(v) > 1),
    )
    return plan


def build():
    OUT.mkdir(exist_ok=True)
    items, pred = all_questions()
    plan = schedule(items)
    save("schedule.csv", plan)
    save("predictions.csv", pred)
    save("items.csv", list(items.values()))
    with (OUT / "questions.jsonl").open("w") as f:
        for row in items.values():
            f.write(
                json.dumps(
                    {k: row[k] for k in ["id", "system", "question"]},
                    ensure_ascii=False,
                )
                + "\n"
            )
    lines = [
        "# 实验二同批次复现拟议题本",
        "共 168 个不同题面，320 个拟议位置。只供审阅，未发送。题号、类别和说明不进入提示。每题使用同一条系统消息。",
        "~~~text\n" + prior.SYSTEM + "\n~~~",
    ]
    for arm, label in [
        ("core", "核心原题，每题两次"),
        ("baseline", "无历史基线，每题两次"),
        ("anchor", "同场旧题，每题两次"),
        ("check", "事实核对，每题一次"),
    ]:
        lines.append("## " + label)
        for row in items.values():
            if row["arm"] == arm:
                lines.extend(
                    ["### " + row["id"], "~~~text\n" + row["question"] + "\n~~~"]
                )
    (OUT / "questions.md").write_text("\n\n".join(lines) + "\n")


if __name__ == "__main__":
    assert __debug__
    build()
