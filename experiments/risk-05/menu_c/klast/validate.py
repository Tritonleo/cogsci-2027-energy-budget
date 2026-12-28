"""Read the printed Chinese again. No renderer, no calls, no response inputs."""

import csv, json
from collections import Counter, defaultdict
from itertools import combinations, product
from math import log
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "reports/risk-05-k-last"
OLD = ROOT / "reports/risk-05-k-final/data"
spec = spec_from_file_location(
    "old_parse", ROOT / "reports/risk-05-k-stability/audit.py"
)
a = module_from_spec(spec)
spec.loader.exec_module(a)


def write(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sign(x):
    return (x > 0) - (x < 0)


def u(t, w, k):
    return 10 * sum(t) + w * sum(min(z, k) for z in t)


def features(t, k):
    s = sum(t)
    return dict(
        floor=t[0],
        middle=t[1],
        upper=t[2],
        mean=s,
        variance=sum((3 * z - s) ** 2 for z in t),
        range=t[2] - t[0],
        semivar=sum((s - 3 * z) ** 2 for z in t if 3 * z < s),
        shortfall=sum(k - z for z in t if z < k),
        lpm2=sum((k - z) ** 2 for z in t if z < k),
        below=sum(z < k for z in t),
    )


def changes(c, d, k):
    out = Counter()
    for i, j in combinations(sorted(c), 2):

        def cmp(t):
            x, y = (features(t[key], k) for key in [i, j])
            return {name: sign(x[name] - y[name]) for name in x}

        r, s = cmp(c), cmp(d)
        for key in r:
            out[key] += int(r[key] != s[key])
    return out


def tail(c, x):
    return max(t[-1] for t in c.values()) / c[x][-1]


def history_check(c, m, k, w, h):
    z = [u(c[i], w, k) - u(c[j], w, k) for i, j in m.items()]
    assert all(z) and sum(t < 0 for t in z) == (2 if h else 0)
    return min(map(abs, z))


def nearest(c, x, y, m, fn):
    def dist(i, j):
        return sum(abs(fn(t) - fn(v)) for t, v in zip(c[i], c[j], strict=True))

    return [
        min(dist(i, b) + dist(j, d) for i, j in m.items()) for b, d in [(x, y), (y, x)]
    ]


def draft():
    src = ROOT / "reports/risk-05-k-stability/offline_only.csv"
    raw = a.read(src)
    result = []
    for g in sorted({r["id"][:3] for r in raw if r["type"] == "six"}):
        rows = [r for r in raw if r["id"].startswith(g)]
        c, d = [
            a.question(
                next(r["question"] for r in rows if r["id"] == g + "-" + suffix)
            )[0]
            for suffix in ("near-00", "far-00")
        ]
        change = [key for key in c if c[key] != d[key]]
        assert len(change) == 1
        key = change[0]
        counts = changes(c, d, 0)
        result.append(
            dict(
                group=g,
                job=key,
                old_min=c[key][0],
                far_min=d[key][0],
                var_rank_changes=counts["variance"],
                max_rank_changes=counts["upper"],
                semivar_rank_changes=counts["semivar"],
                floor_rank_changes=counts["floor"],
            )
        )
    write("draft_check.csv", result)


def validate():
    bank = json.loads((OUT / "sets.json").read_text())
    G = {
        g["group"]: g
        for g in map(json.loads, (OLD / "groups.jsonl").read_text().splitlines())
    }
    old = {
        r["id"]: r["messages"]
        for r in map(json.loads, (OLD / "messages.jsonl").read_text().splitlines())
    }
    qs = {
        r["id"]: r
        for r in map(json.loads, (OUT / "questions.jsonl").read_text().splitlines())
    }
    book = (OUT / "questions.md").read_text()
    pred = {r["id"]: r for r in a.read(OUT / "predictions.csv")}
    sched = a.read(OUT / "schedule.csv")
    allowed = [key for key, g in G.items() if tail(g["cat"], "X") <= 1.23]
    assert len(bank) == len(allowed) == 16 and [g["source"] for g in bank] == allowed
    assert len(qs) == len(set(r["question"] for r in qs.values())) == 160
    assert len(pred) == 128 and len(sched) == 320
    assert [int(t["index"]) for t in sched] == list(range(1, 321))
    cells = defaultdict(list)
    proof = []
    output = []
    contrasts = []
    layouts = []
    for rep in [1, 2]:
        z = sched[160 * (rep - 1) : 160 * rep]
        assert {r["id"] for r in z} == set(qs) and all(
            int(r["repeat"]) == rep for r in z
        )
        for b in range(16):
            block = [qs[t["id"]] for t in z[10 * b : 10 * b + 10]]
            assert {(r["arm"], r["cell"]) for r in block if r["arm"] != "G"} == set(
                product("NF", ["00", "01", "10", "11"])
            )
            assert {r["cell"][0] for r in block if r["arm"] == "G"} == set("01")
    for r in qs.values():
        uid = r["id"]
        q = r["question"]
        assert (
            "## " + uid + "\n\n~~~text\n" + q + "\n~~~" in book
            and r["system"] == "请按题目要求作答。"
        )
        c, x, y, who, m, o = a.question(q)
        assert r["x_label"] == x
        cell = r["cell"] if r["arm"] != "G" else r["cell"][0]
        cells[r["arm"], cell].append(
            (uid, r["group"], who, x, q.index(x + "可得") < q.index(y + "可得"))
        )
        if r["arm"] == "G":
            assert (
                r["group"] in allowed
                and q == old[uid][1]["content"]
                and r["system"] == old[uid][0]["content"]
            )
            g = G[r["group"]]
            assert tail(c, x) <= 1.23
            for record, h in zip((m, o), r["cell"], strict=True):
                w = g["weights"][int(h)]
                assert all(
                    u(c[i], w, g["kink"]) > u(c[j], w, g["kink"])
                    for i, j in record.items()
                )
                assert a.cues(c, x, y, record)["h"] == int(h)
                assert (u(c[x], w, g["kink"]) > u(c[y], w, g["kink"])) == (h == "0")
    for n, g in enumerate(bank):
        name = f"L{n + 1:02}"
        anchor = G[g["source"]]
        k = g["k"]
        low, high = g["weights"]
        assert [low, high] == anchor["weights"] and k == anchor["kink"]
        margins = [[], []]
        pay = {}
        patterns = {}
        records = {}
        for arm, cell in product("NF", ["00", "01", "10", "11"]):
            uid = name + "-" + arm + cell
            r = qs[uid]
            assert r["group"] == name and r["arm"] == arm and r["cell"] == cell
            c, x, y, who, m, o = a.question(r["question"])
            assert len(c) == 14 and len(m) == 6
            assert all(0 < t[0] < t[1] < t[2] for t in c.values())
            assert tail(c, x) <= 1.10 and max(t[2] for t in c.values()) <= 360
            if arm in pay:
                assert pay[arm] == c
            pay[arm] = c
            if arm == "N" and cell == "00":
                layouts.append(
                    (
                        x,
                        r["question"].index(x + "可得")
                        < r["question"].index(y + "可得"),
                        who,
                        r["question"].split("第一次，")[1].startswith(who),
                    )
                )
            assert u(c[x], low, k) > u(c[y], low, k) and u(c[x], high, k) < u(
                c[y], high, k
            )
            assert c[x][0] < c[y][0] and c[x][2] > c[y][2]
            for bit, record in zip(map(int, cell), (m, o), strict=True):
                if bit in records:
                    assert records[bit] == record
                records[bit] = record
                info = a.cues(c, x, y, record)
                assert (
                    info["steps"],
                    info["h"],
                    info["XY_cases"],
                    info["YX_cases"],
                    info["same_categories"],
                    info["tied_job"],
                ) == (2, 0, 1 + bit, bit, 1, 0)
                assert not any(
                    sum(c[i]) < sum(c[x]) < sum(c[j]) for i, j in record.items()
                )
                for h, w in enumerate((low, high)):
                    margins[h].append(history_check(c, record, k, w, h))
                for fn, cut in [(lambda t: t, 5), (log, 0.022)]:
                    dx, dy = nearest(c, x, y, record, fn)
                    assert (dx - dy) * (1 if arm == "N" and bit else -1) >= cut
            dx, dy = nearest(c, x, y, m, lambda t: t)
            lx, ly = nearest(c, x, y, m, log)
            bit, other = map(int, cell)
            assert [
                pred[uid][f] for f in ("order", "target", "anyone", "nearest", "other")
            ] == [
                "X",
                "XY"[bit],
                "XY"[bit or other],
                "X" if dx < dy else "Y",
                "XY"[arm == "N" and other],
            ]
            patterns[arm, cell] = [(t, tuple(sorted((m[t], o[t])))) for t in m]
            proof.append(
                dict(
                    id=uid,
                    X=x,
                    dX=dx,
                    dY=dy,
                    logX=round(lx, 6),
                    logY=round(ly, 6),
                    XoverY_low=u(c[x], low, k) - u(c[y], low, k),
                    YoverX_high=u(c[y], high, k) - u(c[x], high, k),
                )
            )
        assert all(patterns[arm, "01"] == patterns[arm, "10"] for arm in "NF")
        assert sum(records[0][i] != records[1][i] for i in records[0]) == 2
        c, d = pay["N"], pay["F"]
        changed = [i for i in c if c[i] != d[i]]
        assert len(changed) == 1 and changed[0] in records[0].values()
        i = changed[0]
        assert c[i][0] == d[i][0] and c[i][1] != d[i][1] and sum(c[i]) == sum(d[i])
        assert 3 * min(c[i][1], d[i][1]) > sum(d[x]) and d[i][1] > k
        for t in c:
            for w in [low, high]:
                assert u(c[t], w, k) == u(d[t], w, k)
        rc = changes(c, d, k)
        assert not any(rc.values())
        f, h = features(c[i], k), features(d[i], k)
        assert all(
            f[z] == h[z]
            for z in ["mean", "floor", "below", "semivar", "shortfall", "lpm2"]
        )
        output.append(
            dict(
                group=name,
                source=g["source"],
                k=k,
                w0=low,
                w1=high,
                job=i,
                near="、".join(map(str, c[i])),
                far="、".join(map(str, d[i])),
                minimum=c[i][0],
                var_near=round(f["variance"] / 27, 4),
                var_far=round(h["variance"] / 27, 4),
                semivar=round(f["semivar"] / 27, 4),
                min_abs_gap_w0=min(margins[0]),
                min_abs_gap_w1=min(margins[1]),
                max_tail_ratio=round(max(tail(c, x), tail(d, x)), 6),
                high_near=max(z[2] for z in c.values()),
                high_far=max(z[2] for z in d.values()),
                changed_value_w0=u(c[i], low, k),
                changed_value_w1=u(c[i], high, k),
                max_value_shift=max(
                    abs(u(c[t], w, k) - u(d[t], w, k)) for t in c for w in (low, high)
                ),
                **{z + "_rank_changes": v for z, v in rc.items()},
            )
        )
    assert len(set(layouts)) == 16
    for (arm, cell), rr in sorted(cells.items()):
        assert len(rr) == len(set(z[1] for z in rr)) == 16
        contrasts.append(
            dict(
                arm=arm,
                cell=cell,
                sets=16,
                prompts=16,
                repetitions=2,
                requests=32,
                lin=sum(z[2] == "小林" for z in rr),
                X_jia=sum(z[3] == "甲" for z in rr),
                X_first=sum(z[4] for z in rr),
            )
        )
    assert sum(r["var_near"] > r["var_far"] for r in output) == 8
    write("checks.csv", output)
    write("distances.csv", proof)
    write("cells.csv", contrasts)
    write(
        "anchor_audit.csv",
        [
            dict(
                group=g, ratio=round(tail(r["cat"], "X"), 6), include=int(g in allowed)
            )
            for g, r in G.items()
        ],
    )
    draft()
    print("All 160 rendered prompts passed, 320 slots, 16 sets in every cell.")


if __name__ == "__main__":
    validate()
