"""Design sensitivity scenarios, conditional on eligible and complete data."""

from itertools import product

import numpy as np
from materials import save


def estimate(seed, ps, sd, correlate=0, drift=0, n=20000):
    # Dimensions: batch, payoff set, history, original/reassigned,
    # two yield variants by two bystander histories, two waves.
    rng = np.random.default_rng(seed)
    flips = np.asarray(list(product([-1, 1], repeat=8)), dtype=np.int16)
    hit = np.zeros(3, dtype=int)
    for _ in range(n // 500):
        p = np.array(ps, dtype=float).reshape(1, 1, 2, 2, 1, 1)
        shared = rng.normal(0, sd, (500, 8, 1, 1, 1, 1))
        local = rng.normal(0, sd, (500, 8, 2, 2, 1, 1))
        prob = np.clip(p + shared + local + np.array([-drift, drift]), 0, 1)
        u = rng.random((500, 8, 2, 2, 4, 2))
        if correlate:
            same = rng.random((500, 8, 2, 2, 4)) < correlate
            u[..., 1] = np.where(same, u[..., 0], u[..., 1])
        v = (u < prob).astype(np.int16)
        diff = (v[:, :, :, 0] - v[:, :, :, 1]).sum(axis=3, dtype=np.int16)
        bygroup = diff.sum(axis=3, dtype=np.int16)
        byhistory = bygroup.sum(axis=1)
        bywave = diff.sum(axis=(1, 2))
        # Exact tests under independent exchangeable set signs for each history.
        draws = bygroup.transpose(0, 2, 1) @ flips.T
        sign = (draws >= byhistory[:, :, None]).mean(axis=2)
        each = (sign <= 0.05) & (byhistory >= 10)
        joint = (
            each.all(axis=1) & (byhistory.sum(axis=1) >= 26) & (bywave.min(axis=1) > 0)
        )
        hit[:2] += each.sum(axis=0)
        hit[2] += joint.sum()
    return {
        "seed": seed,
        "n": n,
        "h0_pre": ps[0],
        "h0_post": ps[1],
        "h1_pre": ps[2],
        "h1_post": ps[3],
        "set_and_cell_sd": sd,
        "repeat_share": correlate,
        "wave_drift": drift,
        "component0": hit[0] / n,
        "component1": hit[1] / n,
        "joint": hit[2] / n,
    }


if __name__ == "__main__":
    scenarios = [
        ("flat", [0.80, 0.80, 0.60, 0.60], 0.10, 0, 0),
        ("only_h0", [0.90, 0.50, 0.60, 0.60], 0.10, 0, 0),
        ("opposite", [0.90, 0.50, 0.40, 0.70], 0.10, 0, 0),
        ("moderate", [0.85, 0.65, 0.65, 0.45], 0.10, 0, 0),
        ("strong", [0.95, 0.55, 0.625, 0.325], 0.10, 0, 0),
        ("strong_dependent", [0.95, 0.55, 0.625, 0.325], 0.10, 0.50, 0.05),
        ("fallback_to_Y", [0.90, 0.45, 0.70, 0.35], 0.10, 0, 0),
    ]
    out = []
    for j, (name, *args) in enumerate(scenarios):
        z = estimate(2026122810 + j, *args)
        print(name, z["joint"], flush=True)
        out.append(dict(scenario=name, **z))
    save("simulation.csv", out)
