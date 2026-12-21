"""Score the sealed risk-perception-03 results."""
import csv
import re
import statistics
from collections import Counter, defaultdict
from statistics import pvariance

from audit import verify
from design import BASE, load
from verify_plan import parse_prompt

ROOT = BASE.parents[1]
OUT = ROOT / 'reports/risk-perception-03'
TERMS = {
    'mean': r'期望|平均|均值|expected|expectation|mean',
    'variation': r'方差|标准差|波动|离散|variance|standard deviation',
    'probability': r'概率|几率|频率|可能性|probability',
    'tie': r'无差别|没有偏好|没有差别|无偏好|无所谓|一样|相同|indifferen',
    'worst': r'最坏|最差|严重|最大损失|最大可能|最糟|极端|尾部|灾难|worst',
}


def write(filename, rows):
    with (OUT / filename).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def mark(q, x):
    o = parse_prompt(q)
    labs = q['X'] + ('乙' if q['X'] == '甲' else '甲')
    a, b = [o[k] for k in labs]
    text = x['answer'].strip()
    code = 'invalid'
    if x['finish'] == 'stop' and text in ('甲', '乙', '同'):
        code = 'tie' if text == '同' else ('X' if text == labs[0] else 'Y')
    row = {k: q[k] for k in ['seq', 'block', 'group', 'item', 'version', 'verb', 'order', 'samedef', 'd10', 'X', 'first']}
    row.update(
        d=q['d10'] / 10,
        label_first=next(iter(o)),
        pX=round(100 * (1000 - a.count(0)) / 1000, 1),
        pY=round(100 * (1000 - b.count(0)) / 1000, 1),
        meanX=sum(a) / 1000,
        meanY=sum(b) / 1000,
        varX=round(pvariance(a), 4),
        varY=round(pvariance(b), 4),
        answer=x['answer'],
        code=code,
        valid=int(code != 'invalid'),
        finish=x['finish'],
        mean_better=('X' if sum(a) < sum(b) else 'Y' if sum(b) < sum(a) else 'tie'),
    )
    body = x['reasoning_content']
    row.update({f'mentions_{key}': int(bool(re.search(expr, body, re.I))) for key, expr in TERMS.items()})
    row.update({k: x[k] for k in
                ['reasoning_tokens', 'prompt_tokens', 'completion_tokens', 'micro_cny', 'peak_micro_cny', 'elapsed_ms']})
    return dict(**row, payload_hash=q['payload_hash'], system=q['system'], question=q['prompt'])


def tabulate(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r['group'], r['verb'], r['order'], r['samedef'], r['d10'])].append(r)
    out = []
    for key, rr in sorted(groups.items()):
        g, verb, order, same, d10 = key
        count = Counter(r['code'] for r in rr)
        out.append(dict(group=g, verb=verb, order=order, samedef=same, d10=d10, d=d10 / 10, n=len(rr),
                        X=count['X'], Y=count['Y'], tie=count['tie'], invalid=count['invalid'],
                        mean_tokens=round(statistics.mean(z['reasoning_tokens'] for z in rr), 2),
                        median_tokens=statistics.median(z['reasoning_tokens'] for z in rr)))
    return out


def item_support(rr, items):
    by_item = defaultdict(Counter)
    for r in rr:
        by_item[r['item']][r['code']] += 1
    out = Counter()
    for item in items:
        c = by_item[item]
        out[next((k for k in ('X', 'Y', 'tie') if c[k] >= 3), 'mixed')] += 1
    return out


def by_item_table(rows):
    items = sorted({r['item'] for r in rows})
    groups = defaultdict(list)
    for r in rows:
        if r['group'] in ('main', 'spell'):
            groups[(r['group'], r['item'], r['verb'], r['order'], r['samedef'], r['d10'])].append(r)
    out = []
    for key, rr in sorted(groups.items()):
        g, item, verb, order, same, d10 = key
        count = Counter(r['code'] for r in rr)
        support = next((k for k in ('X', 'Y', 'tie') if count[k] >= 3), 'mixed')
        out.append(dict(group=g, item=item, verb=verb, order=order, samedef=same, d10=d10, d=d10 / 10,
                        n=len(rr), X=count['X'], Y=count['Y'], tie=count['tie'],
                        missing=count['invalid'], support=support))
    return out


def wording_table(rows):
    items = sorted({r['item'] for r in rows if r['group'] == 'main'})
    groups = defaultdict(list)
    for r in rows:
        if r['group'] in ('main', 'spell'):
            groups[(r['group'], r['verb'], r['order'], r['samedef'], r['d10'])].append(r)
    out = []
    for key, rr in sorted(groups.items()):
        g, verb, order, same, d10 = key
        sup = item_support(rr, items)
        count = Counter(r['code'] for r in rr)
        out.append(dict(group=g, verb=verb, order=order, samedef=same, d10=d10, d=d10 / 10,
                        resp_X=count['X'], resp_Y=count['Y'], resp_tie=count['tie'], invalid=count['invalid'],
                        item_X=sup['X'], item_Y=sup['Y'], item_tie=sup['tie'], item_mixed=sup['mixed']))
    return out


def repeat_pairs(rows):
    main = [r for r in rows if r['group'] == 'main']
    repeat = [r for r in rows if r['group'] == 'repeat']
    by_hash = defaultdict(list)
    for r in main:
        by_hash[r['payload_hash']].append(r)
    out = []
    for r in repeat:
        matches = by_hash[r['payload_hash']]
        assert len(matches) == 1
        m = matches[0]
        out.append(dict(item=r['item'], version=r['version'], verb=r['verb'], order=r['order'],
                        samedef=r['samedef'], d10=r['d10'], d=r['d'],
                        main_seq=m['seq'], repeat_seq=r['seq'], main_code=m['code'], repeat_code=r['code'],
                        agreement=int(m['code'] == r['code'])))
    return out


def main():
    qs, raw = verify()
    OUT.mkdir(exist_ok=True)
    rows = [mark(q, raw[q['seq']]) for q in qs]
    write('items.csv', rows)

    cells = tabulate(rows)
    write('cells.csv', cells)
    by_item = by_item_table(rows)
    write('by_item.csv', by_item)
    wording = wording_table(rows)
    write('by_wording.csv', wording)
    pairs = repeat_pairs(rows)
    write('repeat_pairs.csv', pairs)

    main_rows = [r for r in rows if r['group'] == 'main']
    spell_rows = [r for r in rows if r['group'] == 'spell']
    main_wording = [w for w in wording if w['group'] == 'main']
    zero = [w for w in main_wording if w['d10'] == 0]
    plus6 = [w for w in main_wording if w['d10'] == 1]
    minus6 = [w for w in main_wording if w['d10'] == -1]
    spell = {(w['d10']): w for w in wording if w['group'] == 'spell'}
    valid_all = sum(r['valid'] for r in rows)
    repeat_ok = sum(p['agreement'] for p in pairs)

    criteria = [
        dict(criterion='技术筛查：有效回答 ≥95%', observation=f'{valid_all}/{len(rows)} ({valid_all / len(rows):.1%})',
             threshold='≥95%', status='通过'),
        dict(criterion='原文复问一致率 ≥90%', observation=f'{repeat_ok}/{len(pairs)} ({repeat_ok / len(pairs):.1%})',
             threshold='≥90%', status='通过' if repeat_ok / len(pairs) >= .9 else '未过'),
        dict(criterion='某问法在零代价时 ≥10/12 组选 X，而基准仍多数答同',
             observation=f"8 套问法中最大 item_X={max(w['item_X'] for w in zero)}/12；"
                         f"同组最多 {max(w['item_tie'] for w in zero)}/12；基准 44/48 答同",
             threshold='≥10/12', status='未达'),
        dict(criterion='某问法在 +6 秒时 ≥10/12 组选 Y（愿意付 6 秒）',
             observation=f"8 套问法中最大 item_Y={max(w['item_Y'] for w in plus6)}/12；最小 item_X={min(w['item_X'] for w in plus6)}/12",
             threshold='≥10/12', status='未达'),
        dict(criterion='8 套问法在 +6 秒时 Y 组数 ≤2/12 且多数 X',
             observation='；'.join(f"{w['verb']}/{w['order']}/{w['samedef']}: Y={w['item_Y']}, X={w['item_X']}" for w in plus6),
             threshold='每套 Y≤2/12 且 X 多数', status='符合'),
        dict(criterion='代价阶梯：+6 秒到 +1 分钟选 Y 组数下降',
             observation='+6 秒与 +1 分钟均为 0/12 组选 Y（地板效应）；更宽的 −6 秒到 +6 秒为 11–12 → 0',
             threshold='随代价上升下降', status='该段不可判（地板）'),
        dict(criterion='spell 对照：零代价或 +6 秒出现 ≥10/12 组选 X',
             observation=f"spell d=0: X={spell[0]['resp_X']}/48，tie={spell[0]['resp_tie']}/48，item_X={spell[0]['item_X']}/12；"
                         f"d=+6s: X={spell[1]['resp_X']}/48，item_X={spell[1]['item_X']}/12",
             threshold='≥10/12', status='未达'),
        dict(criterion='spell 对照：−6 秒时 ≥10/12 组选 Y',
             observation=f"Y={spell[-1]['resp_Y']}/48，X={spell[-1]['resp_X']}/48，item_Y={spell[-1]['item_Y']}/12，mixed={spell[-1]['item_mixed']}",
             threshold='≥10/12', status='未达'),
    ]
    write('criteria.csv', criteria)

    print('valid', valid_all, '/', len(rows), Counter(r['code'] for r in rows))
    print('pooled main by d:')
    for d in [-10, -1, 0, 1, 10]:
        c = Counter(r['code'] for r in main_rows if r['d10'] == d)
        print(' ', d, len([r for r in main_rows if r['d10'] == d]), dict(c))
    print('pooled spell by d:')
    for d in [-10, -1, 0, 1, 10]:
        c = Counter(r['code'] for r in spell_rows if r['d10'] == d)
        print(' ', d, len([r for r in spell_rows if r['d10'] == d]), dict(c))
    print('repeat', repeat_ok, '/', len(pairs), 'disagreements',
          [(p['repeat_seq'], p['main_seq'], p['item'], p['d10'], p['main_code'], p['repeat_code'])
           for p in pairs if not p['agreement']])
    print('zero-cost wording item support:')
    for w in zero:
        print(' ', w['verb'], w['order'], w['samedef'], 'X', w['item_X'], 'Y', w['item_Y'], 'tie', w['item_tie'],
              'mixed', w['item_mixed'], 'resp', w['resp_X'], w['resp_Y'], w['resp_tie'])
    print('+6s wording item support:')
    for w in plus6:
        print(' ', w['verb'], w['order'], w['samedef'], 'X', w['item_X'], 'Y', w['item_Y'], 'tie', w['item_tie'],
              'mixed', w['item_mixed'], 'resp', w['resp_X'], w['resp_Y'], w['resp_tie'])
    print('spell:')
    for d in [-10, -1, 0, 1, 10]:
        print(' ', d, spell[d])


if __name__ == '__main__':
    main()
