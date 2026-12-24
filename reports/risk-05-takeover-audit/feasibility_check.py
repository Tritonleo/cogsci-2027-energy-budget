"""Offline feasibility check only. Can lower zero-probability be separated from lower-tail mass and variance on the draft outcome grid?"""
from itertools import product
X = (0, 40, 80, 120, 160)
dists = []
for p in product(range(5, 85, 5), repeat=4):
    last = 100 - sum(p)
    if last >= 5:
        q = p + (last,)
        m = sum(x * w for x, w in zip(X, q)) / 100
        v = sum(w * (x - m) ** 2 for x, w in zip(X, q)) / 100
        dists.append((q, m, v))
by_mean = {}
for d in dists:
    by_mean.setdefault(d[1], []).append(d)
kinds = {'low_tail': 0, 'upper_tail_only': 0, 'clean_same_top': 0}
total = 0
examples = {}
for m, group in by_mean.items():
    for a, _, va in group:
        for b, _, vb in group:
            if b[0] - a[0] not in (5, 10):
                continue
            if va ** 0.5 - vb ** 0.5 < 3.5:
                continue
            total += 1
            low_a, low_b = a[0] + a[1], b[0] + b[1]
            if low_a > low_b:
                kinds['low_tail'] += 1
            else:
                kinds['upper_tail_only'] += 1
                examples.setdefault('upper_tail_only', (m, a, b, round(va ** 0.5, 1), round(vb ** 0.5, 1)))
                if a[4] == b[4]:
                    kinds['clean_same_top'] += 1
                    examples.setdefault('clean_same_top', (m, a, b, round(va ** 0.5, 1), round(vb ** 0.5, 1)))
print('distributions on grid:', len(dists))
print('equal-mean pairs where A has 5 or 10 pts less zero AND SD at least 3.5 higher:', total)
print('  of these, A also has MORE mass at <=40 (zero-prob and low-outcome-prob point opposite ways):', kinds['low_tail'])
print('  A has no more mass at <=40 (extra spread comes from the upper tail):', kinds['upper_tail_only'])
print('  ... and additionally the same top-outcome probability:', kinds['clean_same_top'])
for k, v in examples.items():
    print(k, 'example: mean', v[0], 'A', v[1], 'B', v[2], 'SD', v[3], v[4])
