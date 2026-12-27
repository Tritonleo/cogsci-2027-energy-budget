"""Design sensitivity only. No requests, no recorded responses. Conditional on valid data."""

import csv
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from score import OUT, best, criteria, read, score_file, templates


def test():
    with TemporaryDirectory() as folder:
        for rule in [
            "reference",
            "local",
            "threshold",
            "near",
            "bystander",
            "mean",
            "floor",
            "geometric",
        ]:
            pred = {r["id"]: r for r in read(OUT / "predictions.csv")}
            ans = {r["id"]: r["answer"] for r in read(OUT / "checks.csv")}
            for uid, r in pred.items():
                ans[uid] = (
                    r["X_label"]
                    if r[rule] == "X"
                    else {"甲": "乙", "乙": "甲"}[r["X_label"]]
                )
            f = Path(folder) / "fake.csv"
            with f.open("w", encoding="utf-8", newline="") as h:
                rows = [
                    dict(**s, finish="stop", answer=ans[s["id"]])
                    for s in read(OUT / "schedule.csv")
                ]
                w = csv.DictWriter(h, rows[0].keys())
                w.writeheader()
                w.writerows(rows)
            z = score_file(f)
            assert z["pass_all"] == (rule == "reference") and z["best"] == rule
            assert z["T"] == {
                "reference": [[1, 1], [1, 1]],
                "local": [[1, 1], [-1, -1]],
                "near": [[1, -1], [1, -1]],
                "threshold": [[1, 1], [0, 0]],
            }.get(rule, [[0, 0], [0, 0]])


def run(N=20000):
    test()
    rng = np.random.default_rng(271228)
    t = templates()
    rows = []
    for rule, err in (
        [("reference", e) for e in [0, 0.05, 0.10, 0.15, 0.20, 0.25]]
        + [
            (r, 0.1)
            for r in [
                "threshold",
                "local",
                "near",
                "mean",
                "floor",
                "bystander",
                "invert",
                "geometric",
            ]
        ]
        + [("coin", 0.5), ("set_flip", 0.1), ("mixed", 0.10), ("stable_prompt", 0.2)]
    ):
        counts = Counter()
        for _ in range(N // 500):
            base = t.get(rule, t["reference"])
            # When only the requested name is reversed, the two effective histories are swapped.
            off = np.stack((base[:, 1, 1, 1, 0], base[:, 1, 1, 0, 1]), axis=1)
            x = rng.random((500, *base.shape, 2)) < np.where(
                base[..., None], 1 - err, err
            )
            rev = rng.random((500, *off.shape, 2)) < np.where(
                off[..., None], 1 - err, err
            )
            if rule == "set_flip":
                flip = rng.random((500, 8)) < 0.1
                x ^= flip[:, :, None, None, None, None, None]
                rev ^= flip[:, :, None, None]
            if (
                rule == "mixed"
            ):  # half the sets use mean threshold, assignment per realization
                ix = rng.random((500, 8)) < 0.5
                x ^= (
                    ix[:, :, None, None, None, None, None]
                    & (t["reference"] != t["threshold"])[..., None]
                )
                rev ^= ix[:, :, None, None] & np.array([[0], [1]], dtype=bool)
            if rule == "stable_prompt":
                x[..., 1] = x[..., 0]
                rev[..., 1] = rev[..., 0]
            a = criteria(x, rev)
            counts.update(
                {
                    k: int(a[k].sum())
                    for k in ["control", "critical", "transfer", "name_gate", "joint"]
                }
            )
            counts.update("best_" + s for s in best(x, t)[2])
        rows.append(
            dict(
                scenario=rule,
                err=err,
                N=N,
                **{
                    k: counts[k] / N
                    for k in ["control", "critical", "transfer", "name_gate", "joint"]
                    + ["best_" + s for s in [*t, "tie"]]
                },
            )
        )
    with (OUT / "simulation.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("Synthetic score tests passed. Monte Carlo datasets per scenario:", N)


if __name__ == "__main__":
    run()
