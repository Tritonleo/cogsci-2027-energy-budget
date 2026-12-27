"""Pre-specified scoring on public fields only. Never use partial runs for decisions."""

from collections import Counter
from itertools import product
import design as p


def sign_tail(v):
    """Exact inclusive one-sided sign-flip test. Inputs are integer group contrasts."""
    counts = {0: 1}
    for x in v:
        nxt = Counter()
        for y, n in counts.items():
            nxt[y + x] += n
            nxt[y - x] += n
        counts = nxt
    return sum(n for y, n in counts.items() if y >= sum(v)) / 2 ** len(v)


def valid(row):
    a = row["answer"].strip()
    return a if row["finish"] == "stop" and a in ("甲", "乙") else None


def evaluate(data, rows):
    gs, ms, keys, jobs = data
    if len(rows) != len(jobs) or set(rows) != set(range(1, 801)):
        return dict(status="incomplete", settled=len(rows))
    check = Counter()
    miss = Counter()
    x = {}
    for job in jobs:
        k = job["id"]
        a = valid(rows[job["index"]])
        t = k[-1]
        if k in keys:
            check[t] += int(a == keys[k])
            continue
        h = k[4:6]
        miss[h + t] += int(a is None)
        x[k[:3], h, t, job["repeat"]] = None if a is None else int(a == p.FORM[t][0])
    assert len(x) == 768
    quality = (
        sum(check.values()) >= 30
        and min(check.values()) >= 7
        and sum(miss.values()) <= 15
        and max(miss.values()) <= 2
    )

    def contrasts(forms, favorable):
        a, b = [], []
        for g in gs:

            def count(h):
                return sum(
                    int((h[0] == "0") == favorable) if x[g, h, t, r] is None else x[g, h, t, r]
                    for t, r in product(forms, (1, 2))
                )

            a.append(count("00") - count("11"))
            b.append(count("01") - count("10"))
        s = [u + v for u, v in zip(a, b)]
        n = len(forms) * 2 * len(gs)
        return dict(
            same=sum(a) / n,
            different=sum(b) / n,
            target=sum(s) / (2 * n),
            other=(sum(a) - sum(b)) / (2 * n),
            p_same=sign_tail(a),
            p_different=sign_tail(b),
            p_target=sign_tail(s),
        )

    def disagreements():
        pairs = {k: [] for k in ("repeat", "target", "other", "label", "position", "both")}
        for (g, h, t, r), v in x.items():
            if r == 1:
                pairs["repeat"].append((v, x[g, h, t, 2]))
            for key, h2, t2 in [
                ("target", "1" + h[1], t),
                ("other", h[0] + "1", t),
                ("label", h, "BADC"["ABCD".index(t)]),
                ("position", h, "CDAB"["ABCD".index(t)]),
                ("both", h, "DCBA"["ABCD".index(t)]),
            ]:
                if (h, t) < (h2, t2):
                    pairs[key].extend((v, x[g, h2, t2, r2]) for r2 in (1, 2))

        def bounds(k, pairs):
            n = len(pairs)
            assert n == (384 if k == "repeat" else 768)
            unknown = sum(None in ab for ab in pairs)
            unequal = sum(a != b for a, b in pairs if None not in (a, b))
            return dict(
                n=n, unequal=unequal, unknown=unknown, lower=unequal / n, upper=(unequal + unknown) / n
            )

        return {k: bounds(k, v) for k, v in pairs.items()}

    d = disagreements()

    def assess(favorable):
        merged = contrasts(p.FORM, favorable)
        each = {t: contrasts(t, favorable) for t in p.FORM}

        def above(c):
            return min(c["same"], c["different"]) >= 0.10

        pooled = above(merged) and max(merged["p_same"], merged["p_different"]) <= 0.05
        target = d["target"]["upper" if favorable else "lower"]
        nuisance = max(v["lower" if favorable else "upper"] for k, v in d.items() if k != "target")
        robust = (
            pooled and all(above(c) and c["p_target"] <= 0.05 for c in each.values()) and target > nuisance
        )
        return dict(pooled=pooled, robust=robust, merged=merged, formats=each)

    low, high = assess(False), assess(True)

    def decision(key):
        if not quality:
            return "quality_failed"
        if low[key]:
            return "pass"
        return "missing_sensitive" if high[key] else "not_met"

    return dict(
        status="complete",
        quality=quality,
        controls=dict(check),
        missing=dict(miss),
        pooled=decision("pooled"),
        robust=decision("robust"),
        conservative=low,
        optimistic=high,
        disagreements=d,
    )
