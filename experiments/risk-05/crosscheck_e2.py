"""Read-only risk-05 v0.3 audit. --archive reads only the two final-answer projections."""
import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean, stdev

BASE = Path(__file__).resolve().parent
DRAFT = 'bfa848731ae407e0752c9cce59f9bbcd0ccac34db71ba6aa9df54a54ea2613af'
MENUS = '0e282ce8620d65b6f2b22753cf9c6d4939045f1c57196f5fd9965d8dfe57da10'
ORDERED = '24cbf06630b13fb2e9b69fd542a25246339749a7ca890726e3da85280155cba1'
SAME, SPLIT = ('++', '--'), ('+-', '-+')
SOURCES = ('free', 'random')
ALL = {f'2.{i:02d}' for i in range(1, 129)}
# v0.3 CONTROL2 and repeat groups are indexed from zero.
PAIRED = {f'2.{i+1:02d}' for i in (
    0, 6, 10, 13, 18, 34, 43, 49, 57, 58, 61, 62, 65, 68, 73, 76,
    78, 83, 85, 88, 92, 95, 99, 101, 103, 104, 111, 112, 116, 118, 119, 123)}
REPEATED = {f'2.{i+1:02d}' for i in (
    0, 11, 22, 29, 34, 41, 52, 63, 71, 76, 81, 90, 101, 110, 115, 120)}


def require(ok, where):
    if not ok:
        raise ValueError(f'E2 crosscheck failed at {where}')


def lines(name, expected=None):
    raw = (BASE / name).read_bytes().replace(b'\r\n', b'\n')
    if expected:
        require(hashlib.sha256(raw).hexdigest() == expected, name)
    return [json.loads(line) for line in raw.splitlines()]


def distribution(row):
    # Exact integer scales: percent success, 100*mean, 1,000,000*variance.
    p, x = zip(*row)
    require(sum(p) == 100 and min(p) > 0 and len(p) in (5, 6)
            and x[1] > 0 and x == tuple(i*x[1] for i in range(len(x))), 'distribution')
    mu = sum(prob * value for prob, value in row)
    return 100-p[0], mu, sum(prob * (100*value-mu)**2 for prob, value in row)


def options(q):
    rows = {}
    for line in q['prompt'].splitlines():
        if line.startswith('方案'):
            rows[line[2]] = [[int(p), int(x)] for p, x in re.findall(r'(\d+)% 得(\d+)', line)]
    require(set(rows) == set('甲乙'), q['id'])
    return rows


def inspect_menu(m, questions):
    g, a, b = m['id'], m['A'], m['B']
    require(m['cut'] == 1 and set(m['cells']) == set(SAME+SPLIT), g)
    fixed = []
    for cell in SAME+SPLIT:
        q = questions[g+'.'+cell+'.F.L.P']
        rows = options(q)
        left, right = rows[a], rows[b]
        require([left, right] == m['cells'][cell] and list(rows)[m['order']] == a, q['id'])
        x, y = distribution(left), distribution(right)
        ds, de, dv = (i-j for i, j in zip(x, y))
        size, unit = len(left), left[1][1]
        require(size == len(right) and left[-1] == right[-1] and dv != 0, g)
        require(abs(ds) in (3, 5) and abs(de) in (4*unit, 5*unit)
                and (ds > 0, de > 0) == (cell[0] == '+', cell[1] == '+'), q['id'])
        cdf = [sum(u[0]-v[0] for u, v in zip(left[:i], right[:i])) for i in range(1, size)]
        require(min(cdf) < 0 < max(cdf), q['id'])
        tail = left[-2][0] - right[-2][0]
        require(tail and (tail*dv > 0) == (size == 5), q['id'])
        fixed.append((abs(ds), abs(de), x[2], y[2], right, size, unit))
    require(all(f == fixed[0] for f in fixed), g)
    return (a if dv > 0 else b), size, (a, m['order'], dv > 0, abs(ds), abs(de)//unit)


def check_question(q, m, questions):
    g, c, h, r, s = (q[k] for k in ('menu', 'cell', 'history', 'role', 'source'))
    p, key = q['prompt'], q['id']
    suffix = '.rnd' if s == 'random' else ''
    if r == 'U':
        ref = questions[f'{g}.++.F.{h}.D{suffix}']['prompt'].splitlines()
        lines = p.splitlines()
        require(key == g+'.U'+suffix and s in SOURCES and lines[:3] == ref[1:4]
                and lines[1:] == questions[g+'.U']['prompt'].splitlines()[1:], key)
        return next(l[0] for l in lines[-3:-1] if ('系统' in l) == (s == 'random'))
    rows = options(q)
    if q['module'] == 'check':
        require(r in ('S', 'E', 'V') and key == f'{g}.{c}.{r}' and s == 'none'
                and sorted(rows.values()) == sorted(m['cells'][c]), key)
        k = 'SEV'.index(r)
        require(('概率更高', '期望值更高', '方差更小')[k] in p, key)
        return (min if k == 2 else max)(rows, key=lambda lab: distribution(rows[lab])[k])
    require(key == f'{g}.{c}.F.{h}.{r}{suffix}' and q['condition'] == 'F', key)
    a, b = m['A'], m['B']
    require([rows[a], rows[b]] == m['cells'][c] and list(rows)[m['order']] == a, key)
    require(('本人选择' in p or '自己决定' in p) == (r == 'P')
            and ('系统随机' in p) == (s == 'random')
            and ('自由选择' in p or '自愿选定' in p) == (s == 'free'), key)
    # Collapse only the manipulation under comparison.
    def paired(cell=c, history=h, role=r):
        return questions[f'{g}.{cell}.F.{history}.{role}{suffix}']['prompt']
    def without_history(text):
        return re.sub('采用了[竹松梅兰]', '采用了?', text)
    def without_a(text):
        return [l for l in text.splitlines() if not l.startswith('方案'+a)]
    require(p.splitlines()[:-1] == paired(role='P').splitlines()[:-1]
            and without_history(p) == without_history(paired(history='L'))
            and without_a(p) == without_a(paired(cell='++')), key)
    for line in p.splitlines()[2:4]:
        past = {lab: list(map(int, xs.split('或'))) for lab, xs in
                re.findall(r'([竹松梅兰])可得到([\d或]+)', line)}
        require(len(past) == 2 and len({sum(v) for v in past.values()}) == 1
                and all(len(v) == 2+2*m['format'] for v in past.values()), key)
        squares = {lab: sum(x*x for x in v) for lab, v in past.items()}
        require(len(set(squares.values())) == 2 and
                (max if h == 'H' else min)(past, key=squares.get) == line[-2], key)
    if s == 'random':
        free = questions[key[:-4]]['prompt']
        require(p.split('。', 2)[2] == free.split('。', 2)[2] and
                p.splitlines()[0] == free.splitlines()[0], key)


def material():
    draft = [q for q in lines('draft.jsonl', DRAFT) if q['menu'].startswith('2.')]
    menus = {m['id']: m for m in lines('menus.jsonl', MENUS) if m['study'] == 2}
    packets = lines('e2-frozen.jsonl')
    ids = {q['id']: q for q in draft}
    require(set(menus) == ALL and len(packets) == len(draft) == len(ids) == 3008, 'counts')
    require(len({q['prompt'] for q in draft}) == 2688, 'distinct prompts')
    shapes = {g: inspect_menu(m, ids) for g, m in menus.items()}
    for groups in (ALL, PAIRED):
        n = len(groups)
        require(Counter(shapes[g][1] for g in groups) == {5:n//2, 6:n//2}, 'sizes')
        layouts = Counter(shapes[g][2] for g in groups)
        require(len(layouts) == 32 and set(layouts.values()) == {n//32}, 'layouts')
    plan, pos, core = {}, {}, {}
    lag, checks, repeats = [], Counter(), set()
    for i, (q, packet) in enumerate(zip(draft, packets), 1):
        ticket, key = f'E2-{i:04d}', q['id']
        msg = [dict(role='system', content='请按题目要求作答。'), dict(role='user', content=q['prompt'])]
        digest = hashlib.sha256(json.dumps(msg, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        require(q['system'] == msg[0]['content'] and packet == dict(ticket=ticket, sha256=digest, messages=msg), ticket)
        plan[ticket] = (q, digest)
        pos[key] = i
        if q['module'] == 'repeat':
            orig = q['repeat_of']
            require(ids[orig]['module'] == 'core' and orig in pos and
                    q == dict(ids[orig], id=orig+'.r', repeat_of=orig, module='repeat'), key)
            lag.append(i - pos[orig] - 1)
            repeats.add(orig)
            continue
        g = q['menu']
        correct = check_question(q, menus[g], ids)
        if q['module'] == 'check':
            require(correct == q['correct'], key)
            checks[q['role'], q['source']] += 1
        else:
            require(q['module'] == 'core', key)
            core[q['source'], g, q['cell'], q['role'], q['history']] = ticket
    ordered = hashlib.sha256(''.join(d for q, d in plan.values()).encode()).hexdigest()
    require(ordered == ORDERED, 'message order')
    expected = {(s, g, c, r, h) for s in SOURCES
                for g, c, r, h in product(ALL if s == 'free' else PAIRED, SAME+SPLIT, 'PD', 'LH')}
    require(set(core) == expected and len(core) == 2560, 'paired factorial')
    require(checks == {('S','none'):32, ('E','none'):32, ('V','none'):32,
                       ('U','free'):16, ('U','random'):16}, 'checks')
    require(len(lag) == len(repeats) == 320 and min(lag) >= 128 and
            repeats == {plan[t][0]['id'] for k, t in core.items() if k[1] in REPEATED}, 'repeats')
    data = dict(rows=len(plan), ordered_sha256=ordered, free=2048, random=512,
                paired_groups=len(PAIRED), repeats=len(lag), min_intervening=min(lag), checks=sum(checks.values()))
    return plan, core, {g:(v[0], menus[g]['A']) for g,v in shapes.items()}, data


def diff(x, y):
    return x[0]-y[1], x[1]-y[0]


def avg(spans):
    return tuple(map(mean, zip(*spans)))


def group(row, high, a):
    # Independent paired differences on disjoint response slots. Missing = either choice.
    def chosen(c, r, h, target=high):
        y = row[c, r, h]
        return (0, 1) if y is None else (int(y == target),)*2
    def w(c, r):
        return diff(chosen(c, r, 'H'), chosen(c, r, 'L'))
    out = {}
    for r in 'PD':
        out[r+'_same'] = avg(w(c, r) for c in SAME)
        out[r+'_split'] = avg(w(c, r) for c in SPLIT)
        out[r+'_pooled'] = avg((out[r+'_same'], out[r+'_split']))
    out['P_minus_D_same'] = diff(out['P_same'], out['D_same'])
    out['T2'] = diff(out['P_minus_D_same'], diff(out['P_split'], out['D_split']))
    out['split_minus_same_D'] = diff(out['D_split'], out['D_same'])
    against = []
    for c in SAME:
        joint = a if c == '++' else ('甲' if a == '乙' else '乙')
        h = 'L' if high == joint else 'H'
        against.append(diff(chosen(c, 'D', h, joint), chosen(c, 'P', h, joint)))
    out['D_minus_P_joint_against_history'] = avg(against)
    return out


def weights():
    # Probe each of the 16 slots separately, including both variance orientations.
    for high in '甲乙':
        low = '乙' if high == '甲' else '甲'
        row = dict.fromkeys(product(SAME+SPLIT, 'PD', 'HL'), low)
        for (c, r, h) in row:
            row[c, r, h] = high
            z = group(row, high, '甲')
            sign = (-1)**sum((c in SPLIT, r == 'D', h == 'L'))
            require(z['T2'] == (sign/2,)*2 and z[r+'_pooled'] == ((.25 if h == 'H' else -.25),)*2,
                    (c, r, h))
            row[c, r, h] = low
    require(group(dict.fromkeys(row), high, '甲')['T2'] == (-4, 4), 'missing response bounds')


def primary(groups):
    intervals = [g['T2'] for g in groups.values()]
    clean = [lo for lo, hi in intervals if lo == hi]
    mid = [(lo+hi)/2 for lo, hi in intervals]
    radius = [(hi-lo)/2 for lo, hi in intervals]
    require(len(intervals) == 128, 'T2 denominator')
    # Two-sided 97.5% Student interval, t(127) quantile at .9875.
    margin = 2.268287428545921 * (stdev(mid) + math.hypot(*radius)/math.sqrt(127)) / math.sqrt(128)
    lo, hi = avg(intervals)
    return dict(complete=len(clean), complete_only=mean(clean) if clean else None,
                mean_bounds=(lo, hi), sensitivity_interval=(lo-margin, hi+margin))


def archive(name, plan, core, leaders):
    answers, runs = {}, set()
    for rec in lines('e2-data/'+name+'-answers.jsonl'):
        t = rec['ticket']
        require(t in plan and t not in answers and rec['sha256'] == plan[t][1], t)
        require(rec['configuration'] == name and type(rec['sent']) is bool and
                isinstance(rec['run_id'], str) and rec['run_id'].strip(), t)
        runs.add(rec['run_id'])
        y = rec.get('answer')
        if not rec['sent']:
            y = 'unsent'
        elif rec.get('finish') != 'stop':
            y = 'length' if rec.get('finish') == 'length' else 'error'
        else:
            y = y.strip() if isinstance(y, str) and y.strip() in ('甲', '乙') else 'format'
        answers[t] = y
    require(len(runs) == 1, name)
    correct, quality = Counter(), Counter()
    choices = {}
    for t, (q, _) in plan.items():
        y = answers.get(t, 'unsent')
        choices[t] = y if y in ('甲', '乙') else None
        quality['valid' if choices[t] else y] += 1
        if q['module'] == 'check':
            k = q['role'] if q['role'] != 'U' else 'U_'+q['source']
            correct[k] += int(y == q['correct'])
    by_source = defaultdict(dict)
    missing = Counter()
    for (s, g, c, r, h), t in core.items():
        by_source[s, g][c, r, h] = choices[t]
        if choices[t] is None:
            missing[s] += 1
            if g in PAIRED and s == 'free':
                missing['matched_free'] += 1
    free = {g:group(by_source['free', g], *leaders[g]) for g in ALL}
    rnd = {g:group(by_source['random', g], *leaders[g]) for g in PAIRED}
    main = primary(free)
    direction = {k:avg(v[k] for v in free.values()) for k in (
        'P_same', 'P_minus_D_same', 'split_minus_same_D', 'D_minus_P_joint_against_history')}
    delta = {k:avg(diff(free[g][k], rnd[g][k]) for g in PAIRED) for k in (
        'T2', 'P_pooled', 'D_pooled', 'P_same', 'D_same', 'P_split', 'D_split')}
    eligible = not quality['unsent'] and missing['free'] <= 40
    source_quality = (not quality['unsent'] and missing['matched_free'] <= 10 and missing['random'] <= 10
                      and all(correct['U_'+s] >= 14 for s in SOURCES))
    return dict(run_id=runs.pop(), quality=quality, missing=missing, checks=correct, T2=main,
                eligible=eligible, arithmetic_gate=all(correct[r] >= 28 for r in 'SEV'),
                direction_bounds=direction, direction_ok=all(x[0] > 0 for x in direction.values()),
                source_delta_bounds=delta, source_quality_ok=source_quality,
                source_direction_ok=all(delta[r+'_pooled'][0] > 0 for r in 'PD'))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--archive', action='store_true')
    args = cli.parse_args()
    plan, core, leaders, out = material()
    weights()
    out['T2_slot_weight'] = 1/(2*len(ALL))
    if args.archive:
        chain = True
        for name in ('DS', 'Q'):
            result = archive(name, plan, core, leaders)
            result['confirmatory'] = chain and result['eligible']
            chain = result['confirmatory'] and result['T2']['sensitivity_interval'][0] > 0
            result['T2_supported'] = chain
            out[name] = result
    print(json.dumps(out, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
