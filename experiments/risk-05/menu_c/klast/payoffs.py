"""Deterministic payoff search. Reads only old numbers, never service answers."""

from pathlib import Path
from itertools import combinations
from math import log
from random import Random
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / "reports/risk-05-k-last"
OLD = ROOT / "reports/risk-05-k-final/data"
BANK = list(map(json.loads, (OLD / "groups.jsonl").read_text().splitlines()))
ANCHORS = [
    g
    for g in BANK
    if max(x[2] for x in g["cat"].values()) * 100 <= 123 * g["cat"]["X"][2]
]
assert len(ANCHORS) == 16
M = [dict(zip("USTDHW", s, strict=True)) for s in ("PJFQVZ", "PFJQVZ")]


def score(v, w, k):
    return sum(10 * x + w * min(x, k) for x in v)


def risk(v, k):
    a, b, c = v
    s = a + b + c
    return (
        a,
        b,
        c,
        s,
        3 * sum(x * x for x in v) - s * s,
        sum(max(0, s - 3 * x) ** 2 for x in v),
        c - a,
        sum(max(k - x, 0) for x in v),
        sum(max(k - x, 0) ** 2 for x in v),
        sum(x < k for x in v),
    )


def order(i, j):
    return (i > j) - (i < j)


def ranks(c, k):
    return [
        tuple(order(x, y) for x, y in zip(risk(c[i], k), risk(c[j], k), strict=True))
        for i, j in combinations(c, 2)
    ]


def dist(x, y, f):
    return sum(abs(f(a) - f(b)) for a, b in zip(x, y, strict=True))


def raw(x):
    return x


def near(c, m, fn):
    return tuple(
        min(dist(c[i], c[x], fn) + dist(c[j], c[y], fn) for i, j in m.items())
        for x, y in ["XY", "YX"]
    )


def dom(u, v):
    return min(i - j for i, j in zip(u, v, strict=True)) >= 0


def valid(c, k, w, far):
    if len({tuple(x) for x in c.values()}) != 14:
        return "dup"
    if (
        min(x[0] for x in c.values()) <= 0
        or min(x[1] - x[0] for x in c.values()) < 4
        or min(x[2] - x[1] for x in c.values()) < 4
    ):
        return "sort"
    if max(x[2] for x in c.values()) * 10 > 11 * c["X"][2]:
        return "tail"
    if not (
        score(c["X"], w[0], k) > score(c["Y"], w[0], k)
        and score(c["X"], w[1], k) < score(c["Y"], w[1], k)
    ):
        return "xy"
    for bit, m in enumerate(M):
        if any(dom(c[i], c[j]) or dom(c[j], c[i]) for i, j in m.items()):
            return "dom"
        if any(
            dom(c[x], c[i]) and dom(c[j], c[y])
            for x, y in ("XY", "YX")
            for i, j in m.items()
        ):
            return "short"
        if any(sum(c[i]) < sum(c["X"]) < sum(c[j]) for i, j in m.items()):
            return "threshold"
        for i, j in m.items():
            if score(c[i], w[0], k) <= score(c[j], w[0], k):
                return "weak" + i + j
            if order(score(c[i], w[1], k), score(c[j], w[1], k)) != (
                -1 if i in "UH" else 1
            ):
                return "strong" + i + j
        for fn, t in [(raw, 5), (log, 0.022)]:
            x, y = near(c, m, fn)
            if (x - y) * (1 if bit and not far else -1) < t:
                return "cost" + str(bit) + str(int(far)) + fn.__name__
    for i in c:
        for fn in (
            lambda u, v: dist(u, v, raw),
            lambda u, v: dist(u, v, log),
            lambda u, v: abs(u[0] - v[0]),
            lambda u, v: abs(u[2] - v[2]),
        ):
            if order(fn(c[i], c["X"]), fn(c[i], c["Y"])) != (
                -1 if i in "XUTDHFQV" else 1
            ):
                return "class" + i
    return None


def sample(g, r, contract=False):
    k = g["kink"]
    w = g["weights"]
    lo, hi = w
    d = k - r.randint(1, 6)
    gap = r.randint(23, min(d - 13, 46)) if d >= 36 else d - 13
    a = d - gap
    b = k + (r.randint(103, 159) if contract else r.randint(80, 165))
    c = b + (r.randint(104, 156) if contract else r.randint(35, 95))
    m = int(gap * lo / 10) + r.randint(17, 27)
    f = c - (r.randint(67, 100) if contract else r.randint(13, 40))
    e = b + c - f - m - gap
    if c > 348 or a < 13 or e <= k + 4 or e + 9 >= f or (not contract and b - e < 10):
        return "shape"
    u = r.randint(2, 5)
    t = r.randint(1, 2)
    pen = r.randint(12, 23)
    rn = r.randint(1, 6)
    mid = r.randint(11, 21)
    high = r.randint(1, 5)
    move = r.randint(11, 23)
    j = a + gap // 2
    hv = r.randint(5, 10)
    dh = (hv * lo) // 10 + 1
    x = dict(
        X=[a, b, c],
        Y=[d, e, f],
        U=[a - u, b - 1, c - t],
        P=[d + 4, e + pen + 3, f - pen],
        W=[d + 3, e + pen + 2, f - pen - 1],
        Z=[d + 1, e + 1, f + 1],
        S=[d + r.randint(1, 4), e - r.randint(1, 2), f + r.randint(2, 6)],
        F=[a - rn, b - mid, c + high],
        T=[j - 1, b + r.randint(7, 17), c - r.randint(3, 6)],
        J=[j + 1, e + r.randint(1, 4), f - r.randint(1, 5)],
        D=[a + 2, b + 6, c - 2],
        Q=[a + 1, b + 2, c - 1],
        H=[a + 2, b + hv + dh + 5, c - 5],
        V=[a + 2 + hv, b + 1, c - 1],
    )
    if contract:
        plus = r.randint(7, 11)
        drop = r.randint(15, 25)
        move = r.randint(7, 16)
        x["F"] = [a - rn, b + plus, c - drop]
        x["T"] = [j - 1, b - r.randint(9, 16), c + r.randint(5, 11)]
        x["H"][1] -= 24
        x["V"][1] -= 24
        y = dict(x, F=[a - rn, b + plus + move, c - drop - move])
    else:
        y = dict(x, F=[a - rn, b - mid - move, c + high + move])
    if 3 * min(y["F"][1], x["F"][1]) <= sum(x["X"]) or sum(x["S"]) >= sum(x["F"]):
        return "downside"
    for i, z in enumerate((x, y)):
        reason = valid(z, k, w, i)
        if reason:
            return reason
    if ranks(x, k) != ranks(y, k):
        return "rank"
    return x, y["F"]


def find(g, contract=False):
    from collections import Counter

    seed = 20261228000 + g["n"]
    r = Random(seed)
    counts = Counter()
    for t in range(1, 200001):
        z = sample(g, r, contract)
        if isinstance(z, str):
            counts[z] += 1
            continue
        return dict(
            source=g["group"],
            k=g["kink"],
            weights=g["weights"],
            seed=seed,
            draw=t,
            near=z[0],
            far_F=z[1],
        )
    raise ValueError(g["group"], counts)


if __name__ == "__main__":
    bank = []
    for n, g in enumerate(ANCHORS):
        z = find(g, bool((n // 4 + n // 8 + n // 2) % 2))
        print(
            z["source"],
            z["draw"],
            z["weights"],
            z["near"]["X"],
            z["near"]["Y"],
            flush=True,
        )
        bank.append(z)
    (OUT / "sets.json").write_text(
        json.dumps(bank, ensure_ascii=False, indent=2) + "\n"
    )
