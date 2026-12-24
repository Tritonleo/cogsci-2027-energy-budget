"""Secondary planning only. Can a large Qwen role difference be seen in every form?"""
import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import t

from pairs import read_csv, REPORT, write_csv
from simulate import summaries


def observed():
    forms = {r['group']: r['story'] + r['wording']
             for r in read_csv(REPORT/'replay/Q-groups.csv')}
    cells = defaultdict(list)
    for r in read_csv(REPORT/'replay/Q-items.csv'):
        if r['module'] != 'core' or r['source'] != 'free':
            continue
        if (r['history'] == 'H') == (r['signs'][1] == '+'):
            continue
        # For each of four conflicts per role: choose higher mean, or missing.
        y = r['higher_mean']
        cells[r['group'], r['role']].append((int(y == '1'), int(y != '0')))
    data = defaultdict(list)
    for group, form in forms.items():
        assert all(len(cells[group, role]) == 4 for role in 'PD')
        data[form].append([np.mean(cells[group, role], axis=0) for role in 'PD'])
    return {k: np.array(v) for k, v in sorted(data.items())}


def lower_bound(lo, hi):
    mean, extra, se = summaries((lo+hi)/2, (hi-lo)/2)
    return mean - extra - t.ppf(.9875, lo.shape[1]-1)*se


def run(out, trials=20000):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for f, (form, source) in enumerate(observed().items()):
        assert source.shape == (32, 2, 2)
        for n in (8, 16, 32, 64):
            rng = np.random.default_rng([510324, f, n])
            sample = source[rng.integers(0, len(source), (trials, n))]
            seed = rng.random((trials, n))
            for flip in (0., .25, .50):
                # Swapping role labels for a whole group attenuates its mean role gap.
                x = np.where((seed < flip)[:, :, None, None], sample[:, :, ::-1], sample)
                p, d = x[:, :, 0, :], x[:, :, 1, :]
                advantage = lower_bound(d[:, :, 0]-p[:, :, 1], d[:, :, 1]-p[:, :, 0])
                level = lower_bound(d[:, :, 0], d[:, :, 1])
                rate = np.mean((advantage > 0) & (level > .50))
                rows.append([form, n, flip, *source.mean(axis=0).ravel(), rate])
    result = []
    for row in rows:
        rates = [r[-1] for r in rows if r[1:3] == row[1:3]]
        assert len(rates) == 4
        result.append(row + [round(max(0., sum(rates)-3), 6), min(rates)])
    write_csv(out/'screen.csv',
              'form,n,swap,P_lo,P_hi,D_lo,D_hi,pass_form,joint_lower,joint_upper', result)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    run(p.parse_args().out)
