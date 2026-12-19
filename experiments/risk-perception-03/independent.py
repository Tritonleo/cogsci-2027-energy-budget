"""Independent check from displayed Chinese text and returned answer strings."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import pvariance
import json
import re

B = Path(__file__).resolve().parent
O = B.parents[1] / 'reports/risk-perception-03'


def read(name):
    return list(map(json.loads, (B / name).read_text().splitlines()))


def parse(text):
    lines = text.splitlines()
    opts = {}
    for line in lines[1:-1]:
        key = line[2]
        assert key in '甲乙'
        m = re.search(r'(\d+(?:\.\d+)?)%(?:的机会|的情况会)少运行([0-9.]+)分钟', line)
        assert m
        pm = int(round(float(m[1]) * 10))
        tt = int(round(float(m[2]) * 10))
        d = [tt] * pm + [0] * (1000 - pm)
        assert len(d) == 1000 and 0 < pm < 1000
        opts[key] = d
    assert set(opts) == {'甲', '乙'}
    return opts


def main():
    plan = read('plan.jsonl')
    records = {r['seq']: r for r in read('raw/answers.jsonl')}
    assert len(plan) == len(records) == 2208
    codes = {}
    main_by_hash = {}
    repeat = []
    for q in plan:
        o = parse(q['prompt'])
        labs = '甲乙' if q['X'] == '甲' else '乙甲'
        x, y = o[labs[0]], o[labs[1]]
        assert q['prompt'].splitlines()[1][2] == (q['X'] if q['first'] == 'X' else labs[1])
        assert sum(x) < sum(y) or sum(x) == sum(y) or sum(y) - sum(x) == q['d10'] * 1000
        assert sum(y) - sum(x) == q['d10'] * 1000
        assert pvariance(x) < pvariance(y)
        assert max(x) < max(y)
        r = records[q['seq']]
        a = r['answer'].strip()
        assert r['finish'] == 'stop' and a in ('甲', '乙', '同')
        code = 'tie' if a == '同' else ('X' if a == q['X'] else 'Y')
        codes[q['seq']] = code
        if q['group'] == 'main':
            main_by_hash[q['payload_hash']] = q['seq']
        elif q['group'] == 'repeat':
            repeat.append(q)
    # Recompute the key counts directly from prompts and answer strings.
    main = [q for q in plan if q['group'] == 'main']
    spell = [q for q in plan if q['group'] == 'spell']
    pooled = {d: Counter(codes[q['seq']] for q in main if q['d10'] == d) for d in (-10, -1, 0, 1, 10)}
    assert pooled[0] == Counter({'tie': 368, 'X': 16})
    assert pooled[1] == Counter({'X': 381, 'Y': 2, 'tie': 1})
    assert pooled[-1] == Counter({'Y': 367, 'X': 9, 'tie': 8})
    sp = {d: Counter(codes[q['seq']] for q in spell if q['d10'] == d) for d in (-10, -1, 0, 1, 10)}
    assert sp[-1] == Counter({'Y': 38, 'X': 9, 'tie': 1})
    assert sp[0] == Counter({'tie': 43, 'X': 5})
    assert sp[1] == Counter({'X': 48})
    agree = 0
    for q in repeat:
        assert main_by_hash[q['payload_hash']]
        agree += codes[q['seq']] == codes[main_by_hash[q['payload_hash']]]
    assert agree == 47
    # Item-level 3-of-4 support for the pre-specified wording screens.
    # Must be checked for each of the 8 complete wording combinations, not factor marginals.
    for verb in ('prefer', 'adopt'):
        for order in ('loss', 'noloss'):
            for same in ('nopref', 'nodiff'):
                for d, target in ((0, 'X'), (1, 'Y')):
                    items = defaultdict(Counter)
                    for q in main:
                        if (q['verb'], q['order'], q['samedef']) == (verb, order, same) and q['d10'] == d:
                            items[q['item']][codes[q['seq']]] += 1
                    major = sum(c[target] >= 3 for c in items.values())
                    assert major == 0
                # At +6 seconds every one of the 8 wordings has all 12 items majority X.
                items = defaultdict(Counter)
                for q in main:
                    if (q['verb'], q['order'], q['samedef']) == (verb, order, same) and q['d10'] == 1:
                        items[q['item']][codes[q['seq']]] += 1
                assert sum(c['X'] >= 3 for c in items.values()) == 12
    print('independent parsed requests', len(plan))
    print('pooled main', pooled)
    print('spell', sp)
    print('repeat agreement', agree, '/', len(repeat))
    print('valid', len([q for q in plan if codes[q['seq']] in ('X', 'Y', 'tie')]))
    print('verified')


if __name__ == '__main__':
    main()
