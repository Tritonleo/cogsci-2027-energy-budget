"""Offline proposed decision rule. Reads one CSV with slot,finish,answer.
Use missing or unsent with a blank answer. No API code or data collection.
"""

import csv
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

BASE = Path(__file__).resolve().parents[4] / "reports/risk-05-k-shift"


def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


STIM = {r["id"]: r for r in read(BASE / "items.csv")}
PLAN = read(BASE / "schedule.csv")
assert len(STIM) == 168 and len(PLAN) == 320


def nid(g, k, l, h, o, r):
    return f"N{g:02d}-{k}{l}{h}{o}", r


def sign_p(delta):
    assert len(delta) == 8
    return (
        sum(
            sum(a * b for a, b in zip(delta, s)) >= sum(delta)
            for s in product((-1, 1), repeat=8)
        )
        / 256
    )


def full(d):
    # d maps (stimulus, wave) to 1 for X and 0 for Y.
    def x(g, k, l, h, o, r):
        return d[nid(g, k, l, h, o, r)]

    mat = [
        [
            [
                sum(
                    x(g, k, l, h, o, r)
                    for k, o, r in product(range(2), range(2), [1, 2])
                )
                for g in range(1, 9)
            ]
            for l in range(2)
        ]
        for h in range(2)
    ]
    delta = [[a - b for a, b in zip(before, after)] for before, after in mat]
    diffs = list(map(sum, delta))
    ps = list(map(sign_p, delta))
    bywave = [
        sum(
            x(g, k, 0, h, o, r) - x(g, k, 1, h, o, r)
            for g, k, h, o in product(range(1, 9), range(2), range(2), range(2))
        )
        for r in (1, 2)
    ]
    changes = [
        sum(
            x(g, k, l, h, o, 1) != x(g, k, l, h, o, 2)
            for g, k, h, o in product(range(1, 9), range(2), range(2), range(2))
        )
        for l in (0, 1)
    ]
    rev = Counter(
        tuple(x(g, k, l, h, o, r) for l, r in product(range(2), [1, 2]))
        for g, k, h, o in product(range(1, 9), range(2), range(2), range(2))
    )
    return {
        "pre0": sum(mat[0][0]),
        "post0": sum(mat[0][1]),
        "pre1": sum(mat[1][0]),
        "post1": sum(mat[1][1]),
        "drop0": diffs[0] / 64,
        "drop1": diffs[1] / 64,
        "drop": sum(diffs) / 128,
        "p0": ps[0],
        "p1": ps[1],
        "p_joint": max(ps),
        "wave1": bywave[0] / 64,
        "wave2": bywave[1] / 64,
        "repeat_pre": changes[0] / 64,
        "repeat_post": changes[1] / 64,
        "XXYY": rev[1, 1, 0, 0],
        "YYXX": rev[0, 0, 1, 1],
        "joint_pattern": min(diffs) >= 10
        and sum(diffs) >= 26
        and min(bywave) > 0
        and max(ps) <= 0.05,
    }


def fallback(p, q, b):
    """Fit a common fallback weight to both histories, descriptive only."""
    d = [b - x for x in p]
    denom = sum(x * x for x in d)
    weight = (
        max(
            0.0,
            min(1.0, sum(x * (z - y) for x, y, z in zip(d, p, q, strict=True)) / denom),
        )
        if denom
        else None
    )
    err = [z - y - (weight or 0.0) * x for x, y, z in zip(d, p, q, strict=True)]
    return {
        "baseline": b,
        "pre": p,
        "post": q,
        "weight": weight,
        "residuals": err,
        "between": [min(y, b) <= z <= max(y, b) for y, z in zip(p, q, strict=True)],
    }


def decide(rows):
    assert len(rows) == 320 and {int(r["slot"]) for r in rows} == set(range(1, 321))
    indexed = {int(r["slot"]): r for r in rows}
    core, anchor, baseline, checks = {}, {}, {}, Counter()
    unknown = Counter()
    for p in PLAN:
        uid = p["id"]
        r = indexed[int(p["slot"])]
        s = STIM[uid]
        arm = s["arm"]
        if "id" in r:
            assert r["id"] == uid
        a = r["answer"].strip()
        ok = r["finish"] == "stop" and a in ("甲", "乙")
        if not ok:
            unknown[arm] += 1
        if arm == "check":
            checks[s["l"]] += int(ok and a == s["key"])
        else:
            dest = {"core": core, "baseline": baseline, "anchor": anchor}[arm]
            dest[uid, int(p["wave"])] = int(a == s["x_label"]) if ok else None
    assert len(core) == 256 and len(anchor) == 32 and len(baseline) == 16
    miss = [k for k, v in core.items() if v is None]

    def bounds(values):
        a = sum(v == 1 for v in values)
        m = sum(v is None for v in values)
        return [a / len(values), (a + m) / len(values)]

    def switchbounds(c):
        pairs = [(c[i, 1], c[i, 2]) for i, w in c if w == 1]
        return bounds([int(a != b) if None not in (a, b) else None for a, b in pairs])

    def difference(a, b):
        return [a[0] - b[1], a[1] - b[0]]

    rates = {
        (h, l): bounds([v for (i, w), v in core.items() if i[6] == h and i[5] == l])
        for h, l in product("01", repeat=2)
    }
    pooled = [bounds([v for (i, w), v in core.items() if i[5] == l]) for l in "01"]
    level = bounds(list(baseline.values()))
    ah = [
        bounds([v for (i, w), v in anchor.items() if STIM[i]["target_h"] == h])
        for h in "01"
    ]
    ar = switchbounds(anchor)
    good = (
        unknown["anchor"] == unknown["check"] == 0
        and min(checks["0"], checks["1"]) >= 7
        and ah[0][0] >= 0.75
        and ah[1][1] <= 0.25
        and ar[1] <= 0.125
    )
    # Only a settled, non-protective missing outcome can be imputed.
    valid = all(r["finish"] in ("stop", "missing") for r in rows)
    valid = valid and not unknown["baseline"] and len(miss) <= 4 and good
    result = {
        "missing": dict(unknown),
        "quality": valid,
        "checks": [checks["0"], checks["1"]],
        "anchor_X": ah,
        "anchor_disagreement": ar,
        "baseline_X": level,
        "baseline_disagreement": switchbounds(baseline),
        "core_X": {h + l: rates[h, l] for h, l in rates},
        "pooled_drop": difference(*pooled),
        "history_drops": [difference(rates[h, "0"], rates[h, "1"]) for h in "01"],
        "core_repeat": [
            switchbounds({k: v for k, v in core.items() if k[0][5] == l}) for l in "01"
        ],
        "baseline_minus_post": difference(level, pooled[1]),
        "observed_pairs": {},
        "replicated": False,
    }
    for l in "01":
        paired = [
            (core[i, 1], core[i, 2])
            for i, w in core
            if w == 1 and i[5] == l and None not in (core[i, 1], core[i, 2])
        ]
        result["observed_pairs"][l] = [sum(a != b for a, b in paired), len(paired)]
    if len(miss) <= 4:
        cases = [
            full({**core, **dict(zip(miss, settings))})
            for settings in product([0, 1], repeat=len(miss))
        ]
        result["fallback_descriptive"] = []
        for case in cases:
            p = [case[f"pre{h}"] / 64 for h in range(2)]
            q = [case[f"post{h}"] / 64 for h in range(2)]
            fit = {"chance": fallback(p, q, 0.5)}
            if not unknown["baseline"]:
                fit["no_history"] = fallback(p, q, level[0])
            result["fallback_descriptive"].append(fit)
        result["completions"] = len(cases)
        result["completion_ranges"] = {
            k: [min(z[k] for z in cases), max(z[k] for z in cases)] for k in cases[0]
        }
        result["replicated"] = valid and all(z["joint_pattern"] for z in cases)
    return result


if __name__ == "__main__":
    assert __debug__ and len(sys.argv) == 2
    print(json.dumps(decide(read(sys.argv[1])), indent=2))
