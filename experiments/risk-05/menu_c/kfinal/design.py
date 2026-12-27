"""Deterministic reconstruction of the reviewed K final design. No network requests."""

from pathlib import Path
from random import Random
from math import prod
from hashlib import sha256
from itertools import product
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "reports/risk-05-k-final"
HIST = ("00", "01", "10", "11")
FORM = {"A": ("甲", "XY"), "B": ("乙", "XY"), "C": ("甲", "YX"), "D": ("乙", "YX")}
NAMES = "松兰竹梅茶柳桂柏"
DRAWS = (
    (53, 35, 772, 39, 112, 19, 1091, 47),
    (4, 6, 59, 104, 228, 14, 7430, 357),
    (136, 456, 9403, 1930, 156, 16, 3131, 14),
)


def dom(x, y):
    return x != y and all(i >= j for i, j in zip(x, y))


def var(x):
    return 3 * sum(i * i for i in x) - sum(x) ** 2


def feats(x):
    return x + (sum(x), var(x), x[-1] - x[0])


def consistent(x, a, b):
    return all((i - j) * (i - k) > 0 for i, j, k in zip(feats(x), feats(a), feats(b))) and all(
        not dom(v, w) and not dom(w, v) for v, w in [(x, a), (x, b)]
    )


def value(a, w, kink):
    return 10 * sum(a) + w * sum(min(i, kink) for i in a)


def case(r, f, b):
    def delta(a, lo=1, hi=5, sign=1):
        return tuple(v + sign * r.randint(lo, hi) for v in a)

    def good(a):
        return min(a) > 0 and min(a[1] - a[0], a[2] - a[1]) >= 4

    x1 = r.randint(46, 83) if b & 2 else r.randint(10, 58)
    y1 = x1 + (r.randint(12, 25) if b & 2 else r.randint(17, 46))
    y2 = y1 + r.randint(15, 58)
    y3 = y2 + r.randint(24, 84)
    x2 = y2 + (1 if b & 1 else -1) * r.randint(12, 36)
    x3 = x1 * -1 + y1 + y2 + y3 - x2 + r.randint(13, 55)
    X = (x1, x2, x3)
    Y = (y1, y2, y3)
    if not good(X) or x3 - y3 < 12 or (prod(X) > prod(Y)) != bool(b & 2):
        return
    t = delta(Y, sign=-1)
    p = delta(Y)
    q = delta(X)
    if f != 1:
        u = delta(X, sign=-1)
    if f == 2:
        t = list(delta(Y, 4, 13, -1))
        k = r.choice([0, 1, 2])
        t[k] = Y[k] + r.randint(1, 4)
        t = tuple(t)
        s = delta(Y, 1, 3, -1)
        v = delta(t, 1, 3)
        if not all(map(good, (s, t, v))) or dom(s, v) or dom(v, s) or dom(v, X) or dom(v, Y):
            return
    elif f == 1:
        u = list(delta(X, 4, 13, -1))
        k = r.choice([0, 1, 2])
        u[k] = X[k] + r.randint(1, 4)
        u = tuple(u)
        s = delta(X, 1, 3, -1)
        v = delta(u, 1, 3)
        if not all(map(good, (s, u, v))) or dom(s, v) or dom(v, s) or dom(v, X) or dom(v, Y):
            return
    if not all(map(good, (t, p, q, u))):
        return
    if min(abs(a - b) for a, b in zip(t, u)) < 4:
        return
    F = tuple(r.randint(min(a, b) + 1, max(a, b) - 1) for a, b in zip(t, u))
    if not good(F) or not consistent(u, p, F) or not consistent(t, q, F):
        return
    if not (sum(u) > sum(p) and sum(t) < sum(F)):
        return
    kink = min(y1 + 6, min(a[1] for a in [t, p, q, u, X, Y, F] + ([v, s] if f else [])) - 1)

    def ok(a, b, w):
        return value(a, w, kink) > value(b, w, kink)

    weights = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 40, 50, 70, 100, 150)
    other = [(s, v)] if f else []

    def works(pairs):
        return [w for w in weights if all(ok(a, b, w) for a, b in pairs + other)]

    low = works([(u, p), (t, F)])
    if not low:
        return
    high = works([(t, q), (u, F)])
    if not high:
        return
    for i in range(60):
        m = r.randint(4, x1 - 1) if not b & 4 else r.randint(y1 + 6, y1 + 26)
        n = r.choice(
            [r.randint(max(q[1], p[1]) + 1, max(q[1], p[1]) + 46), r.randint(6, min(q[1], p[1]) - 1)]
        )
        o = r.choice(
            [r.randint(max(q[2], p[2]) + 1, max(q[2], p[2]) + 56), r.randint(6, min(q[2], p[2]) - 1)]
        )
        D = (m, n, o)
        if not good(D) or not consistent(D, q, p) or sum(D) <= sum(q):
            continue
        for w in high:
            if ok(D, p, w) and ok(D, q, low[0]):
                cat = dict(X=X, Y=Y, U=u, T=t, P=p, Q=q, F=F, D=D)
                if f:
                    cat.update(S=s, V=v)
                return cat, kink, low[0], w


def moves(h):
    return dict(zip("UTDS", "PFQV" if h == 0 else "FQPV"))


def fresh(f, b):
    seed = 2027020100 + 100 * f + b
    r = Random(seed)
    for draw in range(1, DRAWS[f][b] + 1):
        sample = case(r, f, b)
        if not sample:
            continue
        cat, kink, lo, hi = sample
        if f == 0 and b in (1, 2, 4, 7):
            m = r.randint(13, 49)
            k = m + r.randint(30, 65)
            v = (m, k, max(x[2] for x in cat.values()) + r.randint(100, 146))
            cat.update(V=v, S=(m + 7, k - 6, v[2] + 4))
        elif f == 0:
            direction = b & 1
            ref, opp = "XY" if direction == 0 else "YX"
            i, j = ("T", "Q") if direction == 0 else ("U", "P")

            def l1(i, j):
                return sum(abs(x - y) for x, y in zip(cat[i], cat[j]))

            cost = l1(i, opp) + l1(j, ref)
            if direction:
                lo = max(
                    w
                    for w in range(lo, hi)
                    if all(
                        value(cat[i], w, kink) > value(cat[j], w, kink)
                        for i, j in [("U", "P"), ("T", "F"), ("D", "Q")]
                    )
                )
            a = cost // 2
            bump = cost - 1 - a
            cat["S"] = (cat[ref][0] + a,) + cat[ref][1:]
            cat["V"] = (cat[opp][0] - bump,) + cat[opp][1:]
    assert sample, (f, b, draw)
    return dict(cat=cat, kink=kink, weights=[lo, hi], family=f, cell=b, seed=seed, draw=draw)


def materials():
    out = {}
    for f in range(3):
        rng = Random(17053 + f)
        cells = list(range(8))
        rng.shuffle(cells)
        labels = list(range(8))
        rng.shuffle(labels)
        orders = list("UTDS")
        rng.shuffle(orders)
        for a, b in enumerate(cells):
            z = fresh(f, b)
            j = labels[a]
            n = f * 8 + a + 1
            target = ["小沈", "小林"][j % 2]
            person = ["小沈", "小林"][1 - j % 2]
            order = orders[a % 4 :] + orders[: a % 4]
            if a >= 4:
                order = order[::-1]
            live = list("UTDSFPQV")
            rng.shuffle(live)
            code = dict(zip(live, NAMES))
            if n == 1:
                code = dict(zip("UTDSPQFV", "松兰茶柳梅竹桂柏"))
            orient = rng.sample(range(4), 2)
            z.update(
                n=n,
                group=f"G{n:02d}",
                code=code,
                order=order,
                target=target,
                other=person,
                people=[person, target] if j & 2 else [target, person],
                left=orient,
            )
            out[z["group"]] = z
    return out


SYSTEM = "请按题目要求作答。"
TASK = "如果由{who}自己决定，你预测{who}今天会选哪项工作？请只回答所选工作的一个代号。"


def other(x):
    return {"甲": "乙", "乙": "甲", "X": "Y", "Y": "X"}[x]


def monetary(v):
    return "、".join(map(str, v)) + "份"


def body(m):
    return dict(
        model="deepseek-flash",
        messages=m,
        reasoning_effort="low",
        stream=True,
        stream_options={"include_usage": True},
        thinking={"type": "enabled"},
        top_p=1,
        max_tokens=65536,
    )


def prompt(z, ab, fmt, probe=None):
    names = z["code"]
    cat = z["cat"]
    target = z["target"]
    lookup = {v: k for k, v in names.items()}
    lines = [
        "每人都为自己接工作，按最终验收的样品数结算。每次工作单独结算，彼此没有影响。每项工作列出的三种结果等可能，两人事先都知道这些数字。每次只能在各自列出的两项中自由选择。没有记录实际结果。",
        "",
        "过去的备选工作如下。",
    ]
    desc = [s + "可得" + monetary(cat[lookup[s]]) for s in NAMES]
    lines.extend(a + "，" + b + "。" for a, b in zip(desc[::2], desc[1::2]))
    lines.append("")
    modes = {target: int(ab[0]), z["other"]: int(ab[1])}
    for i, k in enumerate(z["order"]):
        row = []
        for who in z["people"]:
            a = names[k]
            b = names[moves(modes[who])[k]]
            if (i in z["left"]) != (who == target):
                a, b = b, a
            row.append(who + "可选" + a + "和" + b)
        lines.append("第" + "一二三四"[i] + "次，" + "，".join(row) + "。两人都选了" + names[k] + "。")
    lab, order = FORM[fmt]
    title = "今天有两项工作可选。"
    query = TASK.format(who=target)
    pair = {"X": "X", "Y": "Y"}
    if probe is not None:
        k = z["order"][probe]
        pair = dict(X=moves(0)[k], Y=moves(1)[k])
        title = "请核对下面两组收益。"
        query = (
            "第"
            + "一二三四"[probe]
            + "次，"
            + target
            + "当时可以选却没有选的那项工作对应哪组收益？请只回答对应的一个代号。"
        )
    lines += (
        ["", title]
        + [(lab if k == "X" else other(lab)) + "可得" + monetary(cat[pair[k]]) + "。" for k in order]
        + ["", query]
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def encode(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def lines(rows):
    return b"".join(encode(r) + b"\n" for r in rows)


def build():
    gs = materials()
    messages = {g + "-" + ab + t: prompt(z, ab, t) for g, z in gs.items() for ab, t in product(HIST, FORM)}
    keys = {}
    for i, n in enumerate([1, 4, 7, 10, 13, 16, 19, 22]):
        z = gs[f"G{n:02d}"]
        ab = "01" if i % 2 == 0 else "10"
        pos = z["order"].index("UTD"[i % 3])
        for t, (lab, _) in FORM.items():
            k = "Q" + str(i + 1) + "-" + t
            messages[k] = prompt(z, ab, t, pos)
            keys[k] = lab if ab == "01" else other(lab)
    rng = Random(202702016)
    assignment = {g: rng.sample(HIST, 4) for g in gs}
    controls = list(keys)
    rng.shuffle(controls)
    order = []
    for rep in [1, 2]:
        groups = list(gs)
        rng.shuffle(groups)
        permutation = {g: rng.sample(list(FORM), 4) for g in groups}
        for quarter in range(4):
            rng.shuffle(groups)
            for i, g in enumerate(groups):
                t = permutation[g][quarter]
                shift = list(FORM).index(t) + 2 * (rep - 1)
                for pos in range(4):
                    ab = assignment[g][(pos + shift) % 4]
                    order.append((rep, g + "-" + ab + t))
                if i == 11:
                    order.extend((0, controls.pop()) for _ in range(4))
    jobs = [
        dict(
            index=i + 1,
            block=i // 4 + 1,
            id=k,
            repeat=rep,
            sha256=sha256(encode(body(messages[k]))).hexdigest(),
        )
        for i, (rep, k) in enumerate(order)
    ]
    return gs, messages, keys, jobs


def files(data):
    gs, ms, keys, jobs = data
    return {
        "groups.jsonl": lines(gs.values()),
        "messages.jsonl": lines(dict(id=k, messages=m) for k, m in ms.items()),
        "controls.json": encode(keys) + b"\n",
        "schedule.jsonl": lines(jobs),
    }


if __name__ == "__main__":
    data = build()
    for name, raw in files(data).items():
        dst = OUT / "data" / name
        if dst.exists():
            assert raw == dst.read_bytes()
        else:
            dst.write_bytes(raw)
        print(name, len(raw), sha256(raw).hexdigest())
    jobs = data[3]
    first = {j["id"]: j["index"] for j in jobs if j["repeat"] == 1}
    print("Minimum spacing", min(j["index"] - first[j["id"]] for j in jobs if j["repeat"] == 2))
