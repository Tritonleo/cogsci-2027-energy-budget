"""Offline identification audit. Scores are matches to a reference, not data."""

import math
from collections import Counter
from itertools import product
import design as p


def predict(z, h):
    c = z["cat"]
    m = p.moves(h)

    def nearest(a, dist):
        return min("XY", key=lambda x: dist(c[a], c[x]))

    def trace(rank, metric):
        a = max(z["order"][:2], key=lambda a: rank(c[m[a]]))
        return nearest(a, lambda r, s: abs(metric(r) - metric(s)))

    def l1(a, b):
        return sum(abs(i - j) for i, j in zip(a, b))

    def llog(a, b):
        return sum(abs(math.log(i / j)) for i, j in zip(a, b))

    def match(dist):
        def cost(x):
            return min(dist(c[a], c[x]) + dist(c[b], c[p.other(x)]) for a, b in m.items())

        assert abs(cost("X") - cost("Y")) > 1e-10
        return min("XY", key=cost)

    def dominated(x, y):
        return any(p.dom(c[x], c[a]) and p.dom(c[b], c[y]) for a, b in m.items())

    short = [x for x, y in ["XY", "YX"] if dominated(x, y)]
    assert len(short) <= 1
    return dict(
        mean="X",
        floor="Y",
        logmax=max("XY", key=lambda a: math.prod(c[a])),
        log_trace=trace(math.prod, lambda r: math.log(math.prod(r))),
        median_trace=trace(lambda r: r[1], lambda r: r[0]),
        pair_l1=match(l1),
        pair_log=match(llog),
        max_rejection_l1=nearest(m[max(m, key=lambda a: sum(c[a]))], l1),
        local="Y" if any(p.dom(c[b], c["X"]) and sum(c[a]) < sum(c["X"]) for a, b in m.items()) else "X",
        one_step=short[0] if short else "-",
    )


def check(data):
    gs, ms, keys, jobs = data
    assert len(gs) == 24 and len(ms) == len(set(p.encode(m) for m in ms.values())) == 416
    assert len(keys) == 32 and sum(k == "甲" for k in keys.values()) == 16
    assert len(jobs) == 800 and Counter(j["repeat"] for j in jobs) == {1: 384, 2: 384, 0: 32}
    first = {j["id"]: j["index"] for j in jobs if j["repeat"] == 1}
    assert min(j["index"] - first[j["id"]] for j in jobs if j["repeat"] == 2) == 22
    for rep in [1, 2]:
        assert {j["id"] for j in jobs if j["repeat"] == rep} == set(ms) - set(keys)
    assert {j["id"] for j in jobs if not j["repeat"]} == set(keys)
    for i in range(0, len(jobs), 4):
        block = jobs[i : i + 4]
        assert all(j["block"] == 1 + i // 4 for j in block)
        if block[0]["repeat"]:
            assert {j["id"][4:6] for j in block} == set(p.HIST)
            assert len({(j["id"][:3], j["id"][-1]) for j in block}) == 1
    counts = Counter()
    for g, z in gs.items():
        c = z["cat"]
        assert all(x[0] > 0 and x[0] < x[1] < x[2] for x in c.values())
        assert sum(c["X"]) > sum(c["Y"]) and c["X"][0] < c["Y"][0]
        assert not p.dom(c["X"], c["Y"]) and not p.dom(c["Y"], c["X"])
        for a in "UTD":
            assert p.consistent(c[a], c[p.moves(0)[a]], c[p.moves(1)[a]])
        for h, w in enumerate(z["weights"]):
            m = p.moves(h)
            assert set(m.values()) == set("PFQV")
            assert all(
                p.value(c[a], w, z["kink"]) > p.value(c[b], w, z["kink"])
                for a, b in list(m.items()) + ["XY" if not h else "YX"]
            )
            path = [("XUPY", "YTQX"), ("XSVUPY", "YTQX"), ("XUPY", "YSVTQX")][z["family"]][h]
            assert all(m.get(a) == b or p.dom(c[a], c[b]) for a, b in zip(path, path[1:]))
            for j, (lab, order) in product(range(2), p.FORM.values()):
                predictions = dict(
                    person="XY"[h],
                    bystander="XY"[j],
                    invert="YX"[j],
                    first="XY"[h if z["target"] == z["people"][0] else j],
                    fixed_jia="X" if lab == "甲" else "Y",
                    fixed_yi="X" if lab == "乙" else "Y",
                    top=order[0],
                    bottom=order[1],
                    **predict(z, h)
                )
                counts.update(k for k, v in predictions.items() if v == "XY"[h])
                counts["abstain"] += predictions["one_step"] == "-"
    assert len(counts) == 19
    for key in "bystander invert mean floor logmax fixed_jia fixed_yi top bottom".split():
        assert counts[key] == 192
    assert [
        counts[k]
        for k in "person first log_trace median_trace pair_l1 pair_log max_rejection_l1 local one_step abstain".split()
    ] == [384, 288, 240, 200, 352, 360, 352, 384, 256, 128]
    return counts


if __name__ == "__main__":
    print(check(p.build()))
