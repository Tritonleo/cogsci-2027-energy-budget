"""Offline takeover audit. Reads de-identified matched.csv and candidates.csv only. No model calls."""
import csv
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

repo = Path(sys.argv[1])
rows = list(csv.DictReader(open(repo / 'reports/risk-05-transfer/data/matched.csv', encoding='utf-8-sig')))
core = [r for r in rows if r['module'] == 'core']
MODELS = ('DS', 'Kimi')


def valid(v):
    return v in ('甲', '乙')


def tstat(xs, mu=0.0):
    n = len(xs)
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else float('nan')
    se = sd / math.sqrt(n) if n > 1 else float('nan')
    t = (m - mu) / se if se and se > 0 else float('nan')
    return n, m, sd, t


print('=== 1. easy-option choice counts, core first answers ===')
print('model source role cond cell hist  easy/valid  var_match/valid')
tab = defaultdict(lambda: [0, 0, 0])
for r in core:
    for m in MODELS:
        if valid(r[m]):
            k = (m, r['source'], r['role'], r['condition'], r['cell'], r['history'])
            tab[k][1] += 1
            tab[k][0] += r[m] == r['easy']
            tab[k][2] += r[m] == r['variance_rank']
for k in sorted(tab):
    e, n, v = tab[k]
    print(*k, f'{e}/{n}', f'{v}/{n}')

print()
print('=== 2. agreement between configs (both valid) ===')
ag = defaultdict(lambda: [0, 0])
for r in core:
    if valid(r['DS']) and valid(r['Kimi']):
        k = (r['source'], r['role'], r['condition'], r['cell'])
        ag[k][1] += 1
        ag[k][0] += r['DS'] == r['Kimi']
for k in sorted(ag):
    print(*k, f'{ag[k][0]}/{ag[k][1]}')

print()
print('=== 3. free / D / F : per-group rule matching ===')
for cell in ('C', 'R'):
    for m in MODELS:
        g = defaultdict(list)
        gp = defaultdict(list)
        for r in core:
            if r['source'] == 'free' and r['role'] == 'D' and r['condition'] == 'F' and r['cell'] == cell and valid(r[m]):
                g[r['menu']].append(r[m] == r['variance_rank'])
                gp[r['menu']].append(r[m] == r['pass_rank'])
        full = {k: v for k, v in g.items() if len(v) == 2}
        dist = defaultdict(int)
        for v in full.values():
            dist[sum(v)] += 1
        n, mean, sd, t = tstat([sum(v) / len(v) for v in g.values()], 0.5)
        tot = sum(sum(v) for v in g.values())
        cnt = sum(len(v) for v in g.values())
        totp = sum(sum(v) for v in gp.values())
        print(f'cell {cell} {m}: variance-match {tot}/{cnt}, pass-match {totp}/{cnt}; '
              f'groups with both/one/neither history variance-matched = {dist[2]}/{dist[1]}/{dist[0]} of {len(full)} complete; '
              f'group mean {mean:.3f}, sd {sd:.3f}, t vs 0.5 = {t:.2f} (df {n - 1})')

print()
print('=== 4. exact repeats ===')
first = {r['id']: r for r in core}
reps = [r for r in rows if r['module'] == 'repeat']
print('repeat menus:', sorted({r['menu'] for r in reps}), 'n =', len(reps))
fl = defaultdict(lambda: [0, 0])
for r in reps:
    o = first[r['repeat_of']]
    for m in MODELS:
        if valid(r[m]) and valid(o[m]):
            for k in ((m, 'ALL', '', '', ''), (m, r['source'], r['role'], r['condition'], r['cell'])):
                fl[k][1] += 1
                fl[k][0] += r[m] != o[m]
for k in sorted(fl):
    print(*k, f'changed {fl[k][0]}/{fl[k][1]}')

print()
print('=== 5. history effect by source (easy|L minus easy|H), group-level, cells pooled ===')
for m in MODELS:
    for role in ('D', 'P'):
        for cond in ('F', 'M'):
            eff = {}
            for src in ('free', 'random'):
                g = defaultdict(lambda: {'L': [], 'H': []})
                for r in core:
                    if r['source'] == src and r['role'] == role and r['condition'] == cond and valid(r[m]):
                        g[r['menu']][r['history']].append(r[m] == r['easy'])
                d = {k: sum(v['L']) / len(v['L']) - sum(v['H']) / len(v['H']) for k, v in g.items() if v['L'] and v['H']}
                eff[src] = d
                n, mean, sd, t = tstat(list(d.values()))
                print(f'{m} {role} {cond} {src}: mean {100 * mean:+.1f} pts, sd {100 * sd:.1f}, t = {t:.2f}, groups {n}')
            common = sorted(set(eff['free']) & set(eff['random']))
            n, mean, sd, t = tstat([eff['free'][k] - eff['random'][k] for k in common])
            print(f'    free minus random: {100 * mean:+.1f} pts, t = {t:.2f}, groups {n}')

print()
print('=== 6. comprehension checks ===')
ck = defaultdict(lambda: [0, 0])
for r in rows:
    if r['module'] == 'check':
        for m in MODELS:
            ck[(m, r['role'])][1] += 1
            ck[(m, r['role'])][0] += r[m] == r['check_key']
for k in sorted(ck):
    print(*k, f'{ck[k][0]}/{ck[k][1]}')

print()
print('=== 7. candidate triples: which rule favours A (lower zero probability) ===')
cand = list(csv.DictReader(open(repo / 'reports/risk-05-transfer/candidates.csv', encoding='utf-8-sig')))
by = defaultdict(dict)
for r in cand:
    by[int(r['group'])][r['variant']] = r
X = (0, 40, 80, 120, 160)


def feats(r):
    p = [int(r[f'p{x}_pct']) for x in X]
    mean = float(r['mean'])
    return dict(p0=p[0], le40=p[0] + p[1], below_mean=sum(q for x, q in zip(X, p) if x < mean),
                mode=max(p), var=float(r['variance']), down=float(r['downside']),
                mad=sum(q * abs(x - mean) for x, q in zip(X, p)) / 100)


count = defaultdict(lambda: defaultdict(int))
print('group ver | P0 A:B | P<=40 A:B | P<mean A:B | mode A:B | var A:B | semivar A:B')
for g in sorted(by):
    b = feats(by[g]['B'])
    for ver in ('A_C', 'A_R'):
        a = feats(by[g][ver])
        print(g, ver, '|', f"{a['p0']}:{b['p0']}", '|', f"{a['le40']}:{b['le40']}", '|',
              f"{a['below_mean']}:{b['below_mean']}", '|', f"{a['mode']}:{b['mode']}", '|',
              f"{a['var']:.0f}:{b['var']:.0f}", '|', f"{a['down']:.0f}:{b['down']:.0f}")
        for k in ('p0', 'le40', 'below_mean', 'var', 'down', 'mad'):
            count[ver][k + ('_A_lower' if a[k] < b[k] else '_tie' if a[k] == b[k] else '_A_higher')] += 1
        count[ver]['mode' + ('_A_more_peaked' if a['mode'] > b['mode'] else '_tie' if a['mode'] == b['mode'] else '_B_more_peaked')] += 1
for ver in ('A_C', 'A_R'):
    print(ver, dict(sorted(count[ver].items())))


print()
print('=== 8. free / D / F / R : size of the final-SD gap vs variance-matching ===')


def parse(prompt):
    thr = int(re.search(r'达到或超过(\d+)', prompt).group(1))
    opts = {}
    order = []
    for lab, body in re.findall(r'方案(甲|乙)，(.*?)。', prompt):
        pairs = [(int(p), int(x)) for p, x in re.findall(r'(\d+)% 得(\d+)', body)]
        opts[lab] = pairs
        order.append(lab)
    return thr, opts, order


def final_stats(pairs, thr):
    vals = [(p / 100, x if x >= thr else 0) for p, x in pairs]
    mean = sum(p * x for p, x in vals)
    var = sum(p * (x - mean) ** 2 for p, x in vals)
    return mean, math.sqrt(var), sum(p for p, x in vals if x > 0)


recs = []
for r in core:
    if r['source'] == 'free' and r['role'] == 'D' and r['condition'] == 'F':
        thr, opts, order = parse(r['prompt'])
        st = {k: final_stats(v, thr) for k, v in opts.items()}
        other = '乙' if r['easy'] == '甲' else '甲'
        recs.append(dict(r=r, order=order, sd_easy=st[r['easy']][1], sd_other=st[other][1],
                         mean_easy=st[r['easy']][0], mean_other=st[other][0],
                         pass_easy=st[r['easy']][2], pass_other=st[other][2]))
for cell in ('C', 'R'):
    sub = [x for x in recs if x['r']['cell'] == cell]
    rel = sorted(abs(x['sd_easy'] - x['sd_other']) / ((x['sd_easy'] + x['sd_other']) / 2) for x in sub)
    mg = sorted((x['mean_other'] - x['mean_easy']) / x['mean_other'] for x in sub)
    pg = sorted(x['pass_easy'] - x['pass_other'] for x in sub)
    print(f'cell {cell}: relative final-SD gap min/median/max = {100 * rel[0]:.1f}% / {100 * rel[len(rel) // 2]:.1f}% / {100 * rel[-1]:.1f}%; '
          f'mean sacrificed by easy option min/median/max = {100 * mg[0]:.1f}% / {100 * mg[len(mg) // 2]:.1f}% / {100 * mg[-1]:.1f}%; '
          f'pass-rate gap min/max = {100 * pg[0]:.0f} / {100 * pg[-1]:.0f} pts; easy has smaller SD in {sum(x["sd_easy"] < x["sd_other"] for x in sub)}/{len(sub)}')
sub = [x for x in recs if x['r']['cell'] == 'R']
gaps = sorted({round(abs(x['sd_easy'] - x['sd_other']) / ((x['sd_easy'] + x['sd_other']) / 2), 6) for x in sub})
cut = gaps[len(gaps) // 2]
for m in MODELS:
    for name, test in (('small gap', lambda g: g < cut), ('large gap', lambda g: g >= cut)):
        s = [x for x in sub if valid(x['r'][m]) and test(abs(x['sd_easy'] - x['sd_other']) / ((x['sd_easy'] + x['sd_other']) / 2))]
        k = sum(x['r'][m] == x['r']['variance_rank'] for x in s)
        print(f'  {m} {name} (cut {100 * cut:.1f}%): variance-match {k}/{len(s)}')

print()
print('=== 9. are the 32-vs-2 disagreement directions implied by the marginals? (free / D / F / R) ===')
both = [x['r'] for x in sub if valid(x['r']['DS']) and valid(x['r']['Kimi'])]
n = len(both)
a = sum(r['DS'] == r['variance_rank'] for r in both) / n
b = sum(r['Kimi'] == r['pass_rank'] for r in both) / n
obs1 = sum(r['DS'] == r['variance_rank'] and r['Kimi'] == r['pass_rank'] and r['DS'] != r['Kimi'] for r in both)
obs2 = sum(r['DS'] == r['pass_rank'] and r['Kimi'] == r['variance_rank'] and r['DS'] != r['Kimi'] for r in both)
print(f'n = {n}; DS variance-match rate {a:.3f}; Kimi pass-match rate {b:.3f}')
print(f'observed DS-variance/Kimi-pass = {obs1}, reverse = {obs2}')
print(f'expected if the two configs answered independently = {n * a * b:.1f} and {n * (1 - a) * (1 - b):.1f}')
print(f'expected agreement under independence = {n * (a * (1 - b) + (1 - a) * b):.1f} of {n}; observed {sum(r["DS"] == r["Kimi"] for r in both)}')
p = a
print(f'DS: if every conflict item were an independent draw with P(variance-match) = {p:.2f}, '
      f'expected groups both/one/neither = {31 * p * p:.1f}/{31 * 2 * p * (1 - p):.1f}/{31 * (1 - p) ** 2:.1f} (observed 12/13/6); '
      f'expected exact-repeat change rate = {2 * p * (1 - p):.2f} (observed 4/8)')

print()
print('=== 10. label and position, free / D / F ===')
for cell in ('C', 'R'):
    for m in MODELS:
        s = [x for x in recs if x['r']['cell'] == cell and valid(x['r'][m])]
        print(f'cell {cell} {m}: chose 甲 {sum(x["r"][m] == "甲" for x in s)}/{len(s)}, chose first-listed {sum(x["r"][m] == x["order"][0] for x in s)}/{len(s)}')

print()
print('=== 11. what T1 would be if DeepSeek answered the free / D / F / R cell at random ===')
TCRIT = 2.3556  # two-sided .025, df 31
ds = defaultdict(dict)
for r in core:
    if r['source'] == 'free' and r['role'] == 'D':
        ds[r['menu']][(r['condition'], r['cell'], r['history'])] = (r['DS'] == r['easy']) if valid(r['DS']) else None


def t1(cells):
    def g(cond, cell):
        return cells[(cond, cell, 'H')] - cells[(cond, cell, 'L')]
    return ((g('F', 'R') - g('F', 'C')) - (g('M', 'R') - g('M', 'C'))) / 2


def summary(vals):
    n, m, sd, _ = tstat(vals)
    return m, m - TCRIT * sd / math.sqrt(n)


obs = [t1(c) for c in ds.values() if None not in c.values()]
m, lo = summary(obs)
print(f'observed, complete groups only: T1 = {100 * m:+.2f} pts, lower bound {100 * lo:+.2f}, groups {len(obs)}')
rng = random.Random(20261225)
for label, p_h, p_l in (('coin flip in F/R', 0.5, 0.5), ('follows final variance in F/R as reliably as it follows history in F/C', 31 / 32, 1 / 32)):
    means, passed = [], 0
    for _ in range(10000):
        vals = []
        for c in ds.values():
            d = dict(c)
            d[('F', 'R', 'H')] = rng.random() < p_h
            d[('F', 'R', 'L')] = rng.random() < p_l
            for k, v in d.items():
                if v is None:
                    d[k] = rng.random() < 0.5
            vals.append(t1(d))
        m, lo = summary(vals)
        means.append(m)
        passed += lo > 0
    print(f'{label}: mean T1 = {100 * sum(means) / len(means):+.1f} pts; lower bound above zero in {passed / 100:.1f}% of 10,000 simulations')

print()
print('=== 12. history format (two-point vs four-point with equal endpoints), free / D / F ===')


def fmt(prompt):
    line = [x for x in prompt.split('\n') if x.startswith('第1次')][0]
    return 'two-point' if line.count('或') == 2 else 'four-point'


for cell in ('C', 'R'):
    for m in MODELS:
        for f in ('two-point', 'four-point'):
            s = [x['r'] for x in recs if x['r']['cell'] == cell and valid(x['r'][m]) and fmt(x['r']['prompt']) == f]
            vm = sum(r[m] == r['variance_rank'] for r in s)
            pm = sum(r[m] == r['pass_rank'] for r in s)
            print(f'cell {cell} {m} {f}: variance-match {vm}/{len(s)}, pass-match {pm}/{len(s)}')
