"""Prospective scoring. Blank choices stay blank. Never connect to a service."""

from pathlib import Path
import json, csv, sys
from collections import Counter
from itertools import product
from functools import lru_cache

OUT = Path(__file__).resolve().parents[4] / "reports/risk-05-k-last"


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


QS = {
    r["id"]: r
    for r in map(json.loads, (OUT / "questions.jsonl").read_text().splitlines())
}
PRED = {r["id"]: r for r in read(OUT / "predictions.csv")}
PLAN = read(OUT / "schedule.csv")
CELLS = {
    uid: ((q["arm"] + q["cell"]) if q["arm"] != "G" else "G" + q["cell"][0])
    for uid, q in QS.items()
}
GROUPS = sorted(set(t["group"] for t in QS.values()))
LABELS = sorted(set(CELLS.values()))
RULES = ("order", "target", "anyone", "nearest", "other")


@lru_cache(None)
def flip_p(pos, one, two):
    # pos is the sum of signed differences in counts, each of magnitude 0, 1 or 2.
    d = Counter({0: 1})
    for step in [1] * one + [2] * two:
        z = Counter()
        for value, count in d.items():
            z[value - step] += count
            z[value + step] += count
        d = z
    return sum(v for i, v in d.items() if i >= pos) / (2 ** (one + two))


def test(d):
    assert len(d) == 16 and max(map(abs, d)) <= 2
    return flip_p(sum(d), sum(abs(i) == 1 for i in d), sum(abs(i) == 2 for i in d))


def decide(pairs):
    by = {cell: {} for cell in LABELS}
    for uid, (a, b) in pairs.items():
        by[CELLS[uid]][QS[uid]["group"]] = (a + b, int(a != b))

    def p(c):
        return sum(a for a, b in by[c].values()) / 32

    def r(c):
        return sum(b for a, b in by[c].values()) / 16

    def diff(a, b, j):
        return [by[a][i][j] - by[b][i][j] for i in sorted(by[a])]

    direction = diff("N01", "N10", 0)
    variability = diff("N10", "N01", 1)
    d, f = sum(direction) / 32, p("F01") - p("F10")
    v = sum(variability) / 16
    p_d, p_r = test(direction), test(variability)
    holm_d = min(1, max(p_d, 2 * min(p_d, p_r)))
    holm_r = min(1, max(p_r, 2 * min(p_d, p_r)))
    old_t, old_r = p("G0") - p("G1"), (r("G0") + r("G1")) / 2
    ready = old_t >= 0.50 and old_r <= 0.125 and p("N00") >= 0.75
    return dict(
        old_T=old_t,
        old_R=old_r,
        base_X=p("N00"),
        Dnear=d,
        Dfar=f,
        interaction=d - f,
        Rnear=v,
        Rfar=r("F10") - r("F01"),
        Rboth_minus_none=r("N11") - r("N00"),
        drop_both=p("N00") - p("N11"),
        p_direction=p_d,
        p_repeat=p_r,
        adjusted_direction=holm_d,
        adjusted_repeat=holm_r,
        gate=ready,
        **{
            "pass_direction": ready and d >= 0.25 and holm_d <= 0.05,
            "pass_repeat": ready and v >= 0.125 and holm_r <= 0.05,
        },
    )


def analyze(rows):
    assert len(rows) == 320
    pairs = {uid: [None, None] for uid in QS}
    for s, r in zip(PLAN, rows, strict=True):
        assert all(str(r[key]) == s[key] for key in ("index", "id", "repeat"))
        uid = s["id"]
        answer = r["answer"]
        if answer:
            assert r["finish"] == "stop" and answer in ("甲", "乙")
            pairs[uid][int(s["repeat"]) - 1] = int(answer == QS[uid]["x_label"])
        else:
            assert r["finish"] in {
                "unknown",
                "invalid",
                "length",
                "unsent",
                "unsettled",
            }
    missing = [(uid, j) for uid in pairs for j in (0, 1) if pairs[uid][j] is None]
    out = {
        "planned": 320,
        "missing": len(missing),
        "eligible": len(missing) <= 4
        and all(r["finish"] not in ("unsent", "unsettled") for r in rows),
    }
    cells = {}
    for c in LABELS:
        g = [(a, b) for uid, (a, b) in pairs.items() if CELLS[uid] == c]
        assert len(g) == 16
        codes = [i for x in g for i in x if i is not None]
        both = [(a, b) for a, b in g if None not in (a, b)]
        v = sum(a != b for a, b in both)
        cells[c] = dict(
            X=sum(codes),
            round1_X=sum(a == 1 for a, b in g),
            round2_X=sum(b == 1 for a, b in g),
            round1_valid=sum(a is not None for a, b in g),
            round2_valid=sum(b is not None for a, b in g),
            valid=len(codes),
            Xlo=sum(codes) / 32,
            Xhi=(sum(codes) + 32 - len(codes)) / 32,
            switches=v,
            complete_pairs=len(both),
            Rlo=v / 16,
            Rhi=(v + 16 - len(both)) / 16,
            XX=both.count((1, 1)),
            XY=both.count((1, 0)),
            YX=both.count((0, 1)),
            YY=both.count((0, 0)),
        )
    out["cells"] = cells

    def contrast(kind, spec):
        return [
            sum(
                weight * cells[c][kind + ("lo" if (weight > 0) == lower else "hi")]
                for c, weight in spec.items()
            )
            for lower in (True, False)
        ]

    out["all_missing_bounds"] = {
        "Dnear": contrast("X", {"N01": 1, "N10": -1}),
        "Dfar": contrast("X", {"F01": 1, "F10": -1}),
        "interaction": contrast("X", {"N01": 1, "N10": -1, "F01": -1, "F10": 1}),
        "Rnear": contrast("R", {"N10": 1, "N01": -1}),
        "Rfar": contrast("R", {"F10": 1, "F01": -1}),
        "old_T": contrast("X", {"G0": 1, "G1": -1}),
        "old_R": contrast("R", {"G0": 0.5, "G1": 0.5}),
    }
    rule_counts = {}
    for rule in RULES:
        pred = [
            (pred[rule], x)
            for uid, pred in PRED.items()
            for x in pairs[uid]
            if x is not None
        ]
        hits = sum(int(t == "X") == x for t, x in pred)
        rule_counts[rule] = dict(
            hits=hits, valid=len(pred), lo=hits / 256, hi=(hits + 256 - len(pred)) / 256
        )
    out["descriptive_only"] = rule_counts
    if len(missing) <= 4:
        results = []
        for values in product((0, 1), repeat=len(missing)):
            q = {uid: list(v) for uid, v in pairs.items()}
            for (uid, j), x in zip(missing, values, strict=True):
                q[uid][j] = x
            results.append(decide(q))
        out["completion_range"] = {
            key: [min(r[key] for r in results), max(r[key] for r in results)]
            for key in results[0]
        }
        assert all(
            out["completion_range"][k] == v
            for k, v in out["all_missing_bounds"].items()
        )
        for key in ["pass_direction", "pass_repeat"]:
            out[key] = out["eligible"] and all(r[key] for r in results)
    else:
        out.update(pass_direction=False, pass_repeat=False)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the sanitized answers.csv path")
    print(json.dumps(analyze(read(Path(sys.argv[1]))), indent=2))
