"""Offline power and interval precision for a new four-form Qwen crossover. No API."""
import argparse
import csv
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import t

from pairs import REPORT, read_csv

SEED = 510323
SIZES = [16, 32, 48, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384, 448, 512]
SIGNS = np.array([1, -1, -1, 1])
MISSING = 5 / 2048
SCENARIOS = [(0.25, MISSING), (0, MISSING), (0.5, MISSING), (0.75, MISSING),
             (-0.25, MISSING), (0.25, 0), (0.25, .01)]


def calibration():
    data = read_csv(REPORT / 'replay/Q-groups.csv')
    cells = [[r for r in data if r['story'] + r['wording'] == key]
             for key in ['00', '01', '10', '11']]
    assert [len(c) for c in cells] == [32]*4
    samples = [np.array([float(r['free_T2']) for r in c if r['free_T2']]) for c in cells]
    assert sum(map(len, samples)) == 123
    lows, highs = [np.array([np.mean([float(r[key]) for r in c]) for c in cells])
                   for key in ('free_T2_lo', 'free_T2_hi')]
    mid, rad = (lows+highs)/2, (highs-lows)/2
    items = read_csv(REPORT / 'replay/Q-items.csv')
    repeats = {q['repeat_of']: q for q in items if q['source'] == 'free'
               and q['module'] == 'repeat'}
    both = {}
    for x in items:
        if x['id'] not in repeats:
            continue
        y = repeats[x['id']]
        z = both.setdefault(x['group'], [0, 0, 0])
        w = (.5 if x['role'] == 'P' else -.5) * (1 if x['history'] == 'H' else -1)
        w *= (1 if x['agreement'] == 'same' else -1)
        for j, r in enumerate((x, y)):
            assert r['result'] in ('甲', '乙')
            z[j] += w * (r['result'] == x['variance_leader'])
        z[2] += 1
    assert len(both) == 16 and all(z[2] == 16 for z in both.values())
    for r in data:
        if r['group'] in both:
            assert both[r['group']][0] == float(r['free_T2'])
    first, again, _ = np.array(list(both.values())).T
    history = dict(order=['00', '01', '10', '11'], complete=[len(c) for c in samples],
                   means=[float(c.mean()) for c in samples],
                   sd=[float(c.std(ddof=1)) for c in samples],
                   C_bounds=[mid @ SIGNS - rad.sum(), mid @ SIGNS + rad.sum()],
                   repeat_corr=np.corrcoef(first, again)[0, 1],
                   repeat_diff_sd=(first-again).std(ddof=1))
    return samples, history


def tilt(values, mean):
    # Reweight whole T2 scores in a cell, retaining their discrete support.
    v, counts = np.unique(values, return_counts=True)

    def prob(k):
        weight = counts * np.exp(k * v)
        return weight/weight.sum()

    beta = brentq(lambda k: prob(k) @ v - mean, -10, 10)
    return v, prob(beta)


def distribution(samples, effect, share):
    # Preserve the grand mean and the two marginal main effects.
    means = np.array([x.mean() for x in samples])
    targets = means + SIGNS * (effect - means @ SIGNS) / 4
    marginals = [tilt(x, mu) for x, mu in zip(samples, targets)]
    # Exact PMF over four-form combinations of the T2 statistic per group.
    coords = np.array(list(product(*(range(len(x)) for x, p in marginals)))).T
    cumulative = [np.minimum(np.cumsum(p), 1.) for x, p in marginals]
    low = np.array([np.r_[0., c[:-1]][i] for i, c in zip(coords, cumulative)])
    high = np.array([c[i] for i, c in zip(coords, cumulative)])
    independent = np.prod(high-low, axis=0)
    if share < 0:
        mask = SIGNS < 0
        low[mask], high[mask] = 1-high[mask], 1-low[mask]
    same_rank = np.maximum(0., high.min(axis=0) - low.max(axis=0))
    p = (1-abs(share)) * independent + abs(share) * same_rank
    scores = np.array([x[i] for i, (x, _) in zip(coords, marginals)])
    assert np.isclose(p.sum(), 1.) and np.allclose(scores @ p, targets)
    contrast = SIGNS @ scores
    v, idx = np.unique(contrast, return_inverse=True)
    probs = np.bincount(idx, weights=p)
    assert np.isclose(v @ probs, effect)
    return v, probs / probs.sum()


def dropout(c, rate, rng):
    # C sums 64 balanced signed answers, each centered contribution is ±0.25.
    # C = (k - 32)/2 for k positive contributions. Lost signs give exact bounds.
    positives = (32 + 2*c).astype(np.int16)
    if not rate:
        return c, np.zeros_like(c)
    plus = rng.binomial(positives, rate)
    minus = rng.binomial(64-positives, rate)
    return c - .25*(plus-minus), .25*(plus+minus)


def summaries(mid, radius):
    n = mid.shape[1]
    avg = mid.mean(axis=1)
    # Same upper bound on completed SD as in score.summarize.
    sd = mid.std(axis=1, ddof=1) + np.sqrt((radius**2).sum(axis=1)/(n-1))
    extra = radius.mean(axis=1)
    return avg, extra, sd / np.sqrt(n)


def study(samples, effect, share, rate, trials, seed):
    values, probs = distribution(samples, effect, share)
    sd = np.sqrt(probs @ (values-effect)**2)
    rng = np.random.default_rng(seed)
    totals = np.zeros((len(SIZES), 7))
    # Independent runs. Nested n only reduces simulation noise across the planning grid.
    for start in range(0, trials, 500):
        size = (min(trials-start, 500), max(SIZES))
        full = rng.choice(values, size=size, p=probs)
        mid, rad = dropout(full, rate, rng)
        sums = [np.cumsum(v, axis=1)[:, np.array(SIZES)-1] for v in
                (mid, mid*mid, rad, rad*rad)]
        n = np.array(SIZES)
        avg = sums[0]/n
        se = (np.sqrt(np.maximum(0, sums[1]-sums[0]*avg)) + np.sqrt(sums[3])) / np.sqrt(n*(n-1))
        width = sums[2]/n + t.ppf(.9875, n-1)*se
        width95 = sums[2]/n + t.ppf(.975, n-1)*se
        measures = (avg + width < 0, avg - width > 0, abs(avg)+width < .20,
                    width, avg + width95 < 0, sums[2] == 0, abs(avg-effect) <= width)
        totals += np.stack([v.sum(axis=0) for v in measures], axis=1)
    for n, row in zip(SIZES, totals / trials):
        yield [effect, share, rate, n, n*64, round(n*64*10.324834/3008, 2),
               round(float(sd), 6), *(round(float(x), 6) for x in row)]


def run(out, trials=20000):
    out.mkdir(exist_ok=True, parents=True)
    samples, history = calibration()
    settings = {'seed': SEED, 'trials': trials, 'history': history}
    with (out/'calibration.json').open('x') as f:
        json.dump(settings, f, indent=2, allow_nan=False)
        f.write('\n')
    with (out/'power.csv').open('x', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('effect,rank_share,loss,n,questions,approx_CNY,sd_C,negative,positive,inside_20pp,mean_halfwidth,negative95,all_complete,coverage'.split(','))
        for i, (share, rate) in enumerate(SCENARIOS):
            for j, effect in enumerate((0., -.175, -.35, -.50)):
                w.writerows(study(samples, effect, share, rate, trials, [SEED, i, j]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    run(p.parse_args().out)
