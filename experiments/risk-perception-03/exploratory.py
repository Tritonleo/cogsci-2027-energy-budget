"""Descriptive follow-ups after scoring: wording marginals, spell contrast and trace terms."""
import csv
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

B = Path(__file__).resolve().parent
O = B.parents[1] / 'reports/risk-perception-03'


def read(name):
    return list(map(json.loads, (B / name).read_text().splitlines()))


def write(name, rows):
    with (O / name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    plan = read('plan.jsonl')
    raw = {a['seq']: a for a in read('raw/answers.jsonl')}

    def code(q):
        t = raw[q['seq']]['answer'].strip()
        return 'tie' if t == '同' else ('X' if t == q['X'] else 'Y')

    for q in plan:
        q['code'] = code(q)

    main = [q for q in plan if q['group'] == 'main']
    spell = [q for q in plan if q['group'] == 'spell']

    marginals = []
    for factor in ('verb', 'order', 'samedef'):
        for val in sorted({q[factor] for q in main}):
            for d in (-1, 0, 1):
                rr = [q for q in main if q[factor] == val and q['d10'] == d]
                c = Counter(q['code'] for q in rr)
                marginals.append(dict(factor=factor, value=val, d10=d, d=d / 10, n=len(rr),
                                      X=c['X'], Y=c['Y'], tie=c['tie']))
    write('wording_marginals.csv', marginals)

    contrast = []
    for d in (-10, -1, 0, 1, 10):
        base = [q for q in main if (q['verb'], q['order'], q['samedef']) == ('prefer', 'loss', 'nopref') and q['d10'] == d]
        sp = [q for q in spell if q['d10'] == d]
        cb, cs = Counter(q['code'] for q in base), Counter(q['code'] for q in sp)
        contrast.append(dict(d10=d, d=d / 10,
                             base_n=len(base), base_X=cb['X'], base_Y=cb['Y'], base_tie=cb['tie'],
                             spell_n=len(sp), spell_X=cs['X'], spell_Y=cs['Y'], spell_tie=cs['tie']))
    write('spell_vs_base.csv', contrast)

    terms = {
        'mean': r'期望|平均|均值|expected|expectation|mean',
        'variation': r'方差|标准差|波动|离散|variance|standard deviation',
        'probability': r'概率|几率|频率|可能性|probability',
        'tie': r'无差别|没有偏好|没有差别|无偏好|无所谓|一样|相同|indifferen',
        'worst': r'最坏|最差|严重|最大损失|最大可能|最糟|极端|尾部|灾难|worst',
    }
    summary = []
    for g in ('main', 'spell', 'repeat'):
        for d in (-10, -1, 0, 1, 10):
            rr = [q for q in plan if q['group'] == g and q['d10'] == d]
            if not rr:
                continue
            row = dict(group=g, d10=d, d=d / 10, n=len(rr),
                       median_tokens=statistics.median(raw[q['seq']]['reasoning_tokens'] for q in rr),
                       mean_tokens=round(statistics.mean(raw[q['seq']]['reasoning_tokens'] for q in rr), 2))
            row.update({k: sum(bool(re.search(p, raw[q['seq']]['reasoning_content'], re.I)) for q in rr)
                        for k, p in terms.items()})
            summary.append(row)
    write('trace_summary.csv', summary)

    print('wording marginals at d=0:')
    for r in marginals:
        if r['d10'] == 0:
            print(' ', r['factor'], r['value'], 'X', r['X'], 'Y', r['Y'], 'tie', r['tie'])
    print('spell vs baseline:')
    for r in contrast:
        print(' ', r['d10'], 'base', r['base_X'], r['base_Y'], r['base_tie'],
              'spell', r['spell_X'], r['spell_Y'], r['spell_tie'])
    print('trace summary:')
    for r in summary:
        print(' ', r['group'], r['d10'], 'n', r['n'], 'median_tokens', r['median_tokens'],
              'mean_mentions', r['mean'], 'variation', r['variation'], 'tie', r['tie'])


if __name__ == '__main__':
    main()
