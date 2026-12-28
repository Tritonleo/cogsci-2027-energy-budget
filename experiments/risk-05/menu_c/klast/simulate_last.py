"""Design sensitivity, not model observations. Simulate per-set response probabilities."""

import csv
import numpy as np
from score_last import flip_p, OUT

N = 20000
rng = np.random.default_rng(2026122805)


def run(n, rep, p1, p2, jitter, drift):
    # Repeated Bernoulli draws for the 01 and 10 cells. Shared + differential heterogeneity.
    common = rng.normal(0, jitter, (N, n, 1, 1))
    local = rng.normal(0, jitter, (N, n, 2, 1))
    p = np.clip(
        np.array([p1, p2])[None, None, :, None]
        + common
        + local
        + np.linspace(-drift, drift, rep),
        0.01,
        0.99,
    )
    count = (rng.random(p.shape) < p).sum(axis=-1)
    d = count[:, :, 0] - count[:, :, 1]
    disc = count * (rep - count) * 2 / (rep * (rep - 1))
    r = disc[:, :, 1] - disc[:, :, 0]
    out = dict(
        sets=n,
        repeats=rep,
        p01=p1,
        p10=p2,
        jitter=jitter,
        drift=drift,
        direction_sd=d.mean(1).std() / rep,
        repeat_sd=r.mean(1).std(),
        direction_pass="",
        repeat_pass="",
    )
    if rep == 2:

        def pv(v):
            return np.array(
                [
                    flip_p(int(i), int(j), int(k))
                    for i, j, k in zip(
                        v.sum(1),
                        (abs(v) == 1).sum(1),
                        (abs(v) == 2).sum(1),
                        strict=True,
                    )
                ]
            )

        u, v = pv(d), pv(r)
        out.update(
            direction_pass=np.mean(
                (d.mean(1) / 2 >= 0.25) & (u <= 0.05) & (np.minimum(u, v) <= 0.025)
            ),
            repeat_pass=np.mean(
                (r.mean(1) >= 0.125) & (v <= 0.05) & (np.minimum(u, v) <= 0.025)
            ),
        )
    return out


if __name__ == "__main__":
    rows = [
        run(n, r, p, q, j, d)
        for p, q in (
            (0.75, 0.75),
            (0.90, 0.65),
            (0.90, 0.50),
            (0.90, 0.10),
            (0.95, 0.50),
        )
        for j, d in ((0, 0), (0.12, 0.06))
        for n, r in [(8, 4), (16, 2)]
    ]
    with (OUT / "simulation.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
