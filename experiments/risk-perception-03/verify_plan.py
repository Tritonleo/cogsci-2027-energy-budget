"""Recover both options from the displayed Chinese text, in 1000 slots of tenths of a minute."""
from collections import Counter
from statistics import pvariance
import re
from design import *

HASH = 'b744f1ff39f9eff713a62c2fea8cb1238a91ca36a7ae7ca8e811e294e8119014'
N = 2208


def parse_prompt(q):
    t = q['prompt'].splitlines()
    assert t[0] == STEM
    opts = {}
    for line in t[1:-1]:
        key = line[2]
        m = re.search(r'(\d+(?:\.\d+)?)%(?:的机会|的情况会)少运行([0-9.]+)分钟', line)
        pm = int(round(float(m[1]) * 10))
        tt = int(round(float(m[2]) * 10))
        a = [tt] * pm + [0] * (1000 - pm)
        c1 = re.search(r'另有(\d+(?:\.\d+)?)%的机会不损失运行时间', line)
        if c1:
            assert int(round(float(c1[1]) * 10)) == 1000 - pm
        c2 = re.search(r'(\d+(?:\.\d+)?)%的情况下可以完整运行', line)
        if c2:
            assert int(round(float(c2[1]) * 10)) == 1000 - pm
        assert len(a) == 1000 and min(a) >= 0 and max(a) <= 2400 and 0 < pm < 1000
        opts[key] = a
    assert set(opts) == {'甲', '乙'}
    return opts


def validate():
    path = BASE / 'plan.jsonl'
    assert sha(path.read_bytes()) == HASH and path.read_bytes() == render()
    qs = load(path)
    assert len(qs) == N
    assert Counter(q['group'] for q in qs) == Counter(main=1920, spell=240, repeat=48)
    assert Counter(Counter(q['payload_hash'] for q in qs).values()) == {1: 2112, 2: 48}
    assert max(len(payload(q)) for q in qs) < 2048
    seen = set()
    for i, q in enumerate(qs, 1):
        assert i == q['seq'] and sha(payload(q)) == q['payload_hash']
        opts = parse_prompt(q)
        a, b = [opts[k] for k in ('甲乙' if q['X'] == '甲' else '乙甲')]
        assert (q['prompt'].splitlines()[1][2] == q['X']) == (q['first'] == 'X')
        for dist, key in ((a, 'x'), (b, 'y')):
            alt = [v for p, v in q[key] for _ in range(p)]
            assert sorted(alt + [0] * (1000 - len(alt))) == sorted(dist)
        assert a.count(0) < b.count(0) and max(a) < max(b) and pvariance(a) < pvariance(b)
        assert sum(b) - sum(a) == q['d10'] * 1000
        if q['group'] == 'repeat':
            assert q['payload_hash'] in seen
        if q['group'] in ('main', 'spell'):
            assert q['payload_hash'] not in seen
            seen.add(q['payload_hash'])
    main = [q for q in qs if q['group'] == 'main']
    cells = Counter((q['item'], q['verb'], q['order'], q['samedef'], q['d10'], q['version']) for q in main)
    assert len(cells) == 1920 and set(cells.values()) == {1}
    assert set(q['order'] for q in main) == set(ORDERS)
    assert set(q['samedef'] for q in main) == set(SAMES)
    assert set(q['verb'] for q in main) == set(VERBS)
    spell = [q for q in qs if q['group'] == 'spell']
    assert Counter((q['verb'], q['order'], q['samedef']) for q in spell) == {('prefer', 'loss', 'nopref'): 240}
    assert all(('另有' in q['prompt'] and '其余情况' not in q['prompt']) for q in spell)
    assert all(('另有' not in q['prompt']) for q in main)
    print('groups', Counter(q['group'] for q in qs), 'unique payloads', len(seen))
    print('checked', len(qs), 'requests')
    print(qs[0]['prompt'])
    return qs


if __name__ == '__main__':
    validate()
