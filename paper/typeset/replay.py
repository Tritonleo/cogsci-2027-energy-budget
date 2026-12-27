"""Rebuild the primary comparisons from answer tables without any API calls."""

from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "reports/risk-05-k-rebuttal")
)
import audit


def right(v):
    d = Counter({0: 1})
    for x in v:
        e = Counter()
        for i, freq in d.items():
            e[i + x] += freq
            e[i - x] += freq
        d = e
    return sum(n for u, n in d.items() if u >= sum(v)) / 2 ** len(v)


def run():
    pairs = []
    assert len(audit.G) == 24
    for z in audit.G.values():
        c = z["cat"]
        assert all(sum(c["X"]) != sum(c[a]) for a in c if a != "X")
        assert sum(c["X"]) > sum(c["Y"]) and min(z["weights"]) > 0
    for model, base in [
        ("DeepSeek", audit.BASE),
        ("Kimi", audit.HERE.parent / "risk-05-k-final-kimi"),
    ]:
        q = audit.read(base / "tables/questions_answers.csv")
        pairs.append(
            [(r["index"], r["id"], r["repeat"], r["system"], r["question"]) for r in q]
        )
        assert all(r["answer"] in ("甲", "乙") for r in q)
        checks = [r for r in q if r["check_key"]]
        assert len(checks) == 32 and all(r["answer"] == r["check_key"] for r in checks)
        assert all(
            (int(r["index"]) <= 400) == (r["repeat"] == "1")
            for r in q
            if r["repeat"] != "0"
        )
        assert len({(r["system"], r["question"]) for r in q}) == 416
        rules, x, _ = audit.get(model)
        print(model, "32/32 checks. One-sided exact set sign flips, inclusive.")
        for fs in ["ABCD", *"ABCD"]:
            vectors = []
            for g in audit.G:
                a, b, c, d = [
                    sum(x[g, h, f, r] for f, r in product(fs, (1, 2))) for h in audit.H
                ]
                vectors.append((a - d, b - c, a + b - c - d))
            cols = list(zip(*vectors))
            diffs = [sum(v) / (24 * len(fs) * k) for v, k in zip(cols, [2, 2, 4])]
            ps = [right(v) for v in cols]
            assert (
                min(diffs[:2]) >= 0.1
                and (max(ps[:2]) if len(fs) == 4 else ps[2]) <= 0.05
            )
            print(fs, dict(zip(["S", "D", "T"], zip(diffs, ps))))
        gs = [audit.metrics(x, g) for g in audit.G]
        rates = {
            k: sum(v[k] for v in gs) / 768
            for k in ("target", "other", "label", "position", "both", "repeat")
        }
        assert rates["target"] > max(y for k, y in rates.items() if k != "target")
        silent = [row for row in rules if row["one_step"] == "-"]
        print(
            rates,
            "One-step silent: reference matches",
            sum(r["person"] == r["physical"] for r in silent),
            "/",
            len(silent),
        )
    assert pairs[0] == pairs[1]
    print("Verified same order, stimuli, repetitions and system instructions.")


if __name__ == "__main__":
    run()
