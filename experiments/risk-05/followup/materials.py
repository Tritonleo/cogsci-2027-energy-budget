"""Generate a balanced 16-family draft locally. Only the numeric menus are saved."""
import argparse
import hashlib
import json
import random
import re
import sys
from itertools import combinations, product
from pathlib import Path

from pairs import BASE
sys.path.insert(0, str(BASE))
from stimuli import moments, prompt, six_outcomes
from verify import data, read


def five(rng, unit, greater, gs, ge):
    # E2's 5-level construction, with a new random stream.
    for _ in range(10000):
        p, k, a = rng.randrange(67, 80), rng.randrange(3, 9), rng.randrange(9, 24)
        b = a-rng.randrange(6, 10)*(1 if greater else -1)

        def row(z, u=0, v=0):
            t = 2*p-150+z+2*k+3*u-v
            return [[100-p-u, 0], [t, unit], [p-k-z-t, 2*unit],
                    [z+u, 3*unit], [k, 4*unit]]

        cells = {s+e: [row(a, u, v), row(b)] for s, u in zip('+-', (gs, -gs))
                 for e, v in zip('+-', (ge, -ge))}
        if all(3 <= p <= 58 for ab in cells.values() for r in ab for p, x in r):
            return cells
    raise RuntimeError('No admissible menu')


def probabilities(cells):
    return {tuple(p for p, x in row) for ab in cells.values() for row in ab}


def validate(cells, greater, gs, ge):
    fixed = set()
    for cell, (a, b) in cells.items():
        x, y = moments(a), moments(b)
        assert x[2] != y[2] and (x[2] > y[2]) == bool(greater)
        assert abs(x[0]-y[0]) == gs and abs(x[1]-y[1]) == ge*a[1][1]
        assert ''.join('+' if x[j] > y[j] else '-' for j in (0, 1)) == cell
        fixed.add((x[2], y[2], tuple(map(tuple, b))))
        assert [t for p, t in a] == [t for p, t in b]
        top = sum(p-q for (p, _), (q, _) in zip(a[-2:], b[-2:]))
        assert top and ((x[2]-y[2])*top > 0) == (len(a) == 5)
        gaps = [sum(p-q for (p, _), (q, _) in zip(a[:i], b[:i])) for i in range(1, len(a))]
        if not min(gaps) < 0 < max(gaps):
            return False
    return len(fixed) == 1


def make():
    seen = set().union(*(probabilities(m['cells']) for m in read('menus.jsonl')))
    rng, used, design = random.Random(510325), set(), []
    menus = []
    for i, (x, y, z, w) in enumerate(product(range(2), repeat=4)):
        # Pairwise orthogonal binary factors, not a full eight-factor experiment.
        label, order, fmt, reverse = x ^ y ^ z, x ^ z ^ w, x ^ y ^ w, y ^ z ^ w
        design.append((x, y, z, w, label, order, fmt, reverse))
        a, b = '乙甲' if label else '甲乙'
        gs, ge = (3, 5)[y], (4, 5)[z]
        for attempt in range(200):
            unit = rng.randrange(44, 81)
            if w:
                cells = six_outcomes(3000+i+16*attempt, unit, x, gs, ge, used)['cells']
            else:
                cells = five(rng, unit, x, gs, ge)
            if not seen.intersection(probabilities(cells)) and validate(cells, x, gs, ge):
                seen.update(probabilities(cells))
                break
        else:
            raise RuntimeError('No fresh distribution')
        menus.append(dict(id=f'pilot.{1001+i}', study=2, cut=1, A=a, B=b, order=order,
                          format=fmt, reverse=reverse, name=['小林','小宁','小许','小沈'][2*(x ^ y) + (y ^ z)],
                          cells=cells))
    for j, k in combinations(range(8), 2):
        assert all(sum((r[j], r[k]) == ab for r in design) == 4 for ab in product(range(2), repeat=2))
    return menus


def verify_text(menus):
    unique = set()
    digest = hashlib.sha256()
    for menu in menus:
        for c, h in product(menu['cells'], 'LH'):
            all_numbers = set()
            for story, wording in product(range(2), repeat=2):
                form = dict(menu, story=story, wording=wording)
                p, d = (prompt(form, c, r, h) for r in 'PD')
                assert p.rsplit('\n', 1)[0] == d.rsplit('\n', 1)[0]
                for s in (p, d):
                    unique.add(s)
                    digest.update(s.encode()+b'\n')
                    all_numbers.add(tuple(re.findall('[0-9]+', s)))
                    parsed = data({'prompt': s})
                    for key, row in zip((menu['A'], menu['B']), menu['cells'][c]):
                        assert parsed[key][2] == list(map(tuple, row))
                    for line in s.splitlines()[2:4]:
                        old = {k: list(map(int, v.split('或'))) for k, v in
                               re.findall(r'([竹松梅兰])可得到([0-9或]+)', line)}
                        assert len(old) == 2 and len(set(map(sum, old.values()))) == 1
                        low = min(old, key=lambda k: sum(t*t for t in old[k]))
                        assert (line[-2] == low) == (h == 'L')
            assert len(all_numbers) == 1
    assert len(unique) == 1024
    print('Unsent drafts:', len(unique), 'text SHA256:', digest.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    menus = make()
    verify_text(menus)
    with (out/'draft16.jsonl').open('x') as f:
        for m in menus:
            print(json.dumps(m, ensure_ascii=False), file=f)
