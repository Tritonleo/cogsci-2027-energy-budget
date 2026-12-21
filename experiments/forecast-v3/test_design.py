"""Independent numerical and pairing checks for the unsent intervention."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys
import numpy as np
from diagnostics import generators, metrics, K, S, G, J
from models import AMOUNTS, OUT, P, SEED, participants
from design import HERE, V


def records(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def check_real(bank,y):
    indices=np.random.default_rng(SEED).permutation(27)
    halves=[indices[:13],indices[13:]]
    assert not set(halves[0])&set(halves[1])
    assert len(records('A_gold.csv'))==160
    for r in records('A_gold.csv'):
        _,a,t,p,h=r['id'].split('-')
        a,h,t,p=int(a),int(h),'KL'.index(t),int(p)
        ai=list(AMOUNTS).index(a)
        pi=list(P).index(p)
        same_group={j for j in range(12) if j//3==ai//3}
        keep=sorted(set(range(12))-same_group)
        train=y[halves[h]][:,keep]
        answer=y[halves[1-h],ai,pi,t].mean()
        assert abs(float(r['actual'])-answer)<1e-6
        mu=round(float(train[:,:,:,t].mean()),1)
        src=train[:,:,:,1-t].mean((0,1)).round(1)
        assert mu==float(r['mean']) and src[pi]==float(r['copy'])
        assert abs(mu+src[pi]-src.mean()-float(r['shift']))<1e-6
        q=bank[r['id']]
        base=bank[r['id'][:-1]+'bare']
        assert q.splitlines()[-3:]==base.splitlines()[-3:]
        assert f'values = {mu:g}%' in q
        assert all(f'x = {j:g}, y = {v:g}%' in q for j,v in zip(P,src))
        assert a not in (20,40)
    # Independent, deterministic mean of hidden, opposite half and other amount group.
    cv={r['rule']:float(r['rmse']) for r in records('transfer.csv') if r['target']=='both'}
    m={r['rule']:float(r['rmse']) for r in records('scores.csv')}
    assert cv['mean']==m['mean_F']
    assert cv['cap60']<cv['shift']<cv['line']<cv['copy']<cv['mean']


def check_synthetic(bank):
    assert np.allclose(V@P,0) and np.allclose(V.sum(1),0) and V[0]@V[1]==0
    rows=records('B_key.csv')
    assert Counter(r['domain'] for r in rows)==dict(risk=280,number=280)
    for r in rows:
        q=bank[r['id']]
        assert 'fictional' in q
        if r['id'].startswith('Q-'): continue
        assert q.splitlines()[2:7]==bank[r['id'].replace('risk','number')].splitlines()[2:7]
        src={int(k):int(v) for k,v in re.findall(r'x = (\d+), y = (\d+)%',q)}
        x=np.array([src[j] for j in P])
        mu=float(r['mean'])
        assert float(r['source'])==src[int(r['p'])]
        assert float(r['additive'])==mu+float(r['source'])-x.mean()
        assert 0<float(r['additive'])<100 and f'values = {mu:g}%' in q
        expected=.6 if int(r['block'])<4 else .8
        assert abs(np.polyfit(P,x,1)[0]-expected)<1e-8
    for block in range(8):
        for domain in ('risk','number'):
            sub=[r for r in rows if r['id'].startswith('B-') and r['domain']==domain and int(r['block'])==block]
            assert len(sub)==32
            assert [tuple(map(int,(r['k'],r['s'],r['g'],r['p']))) for r in sub]==list(zip(K,S,G,P[J]))
            for key,expected in [('source',[1,1,0,0,0,1]),('mean',[0,0,0,0,1,1]),('additive',[1,1,0,0,1,2])]:
                np.testing.assert_allclose(metrics(np.array([float(r[key]) for r in sub])),expected,atol=1e-10)
    for k,v in generators().items():
        # Alternative computation from paired mean differences.
        a=v.reshape(2,2,2,4)
        u=[np.dot(a[m,1].mean(0)-a[m,0].mean(0),z)/(2*z@z) for m,z in enumerate(V)]
        b=(a[:,:,1].mean()-a[:,:,0].mean())/20
        assert np.allclose(metrics(v)[[0,1,4,5]],[*u,b,b+np.mean(u)])
    print('PASS: 800 review questions, disjoint people & amounts, paired tables, slope, cue contrasts')


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    bank={r['id']:r['question'] for r in map(json.loads,(HERE/'review.jsonl').read_text().splitlines())}
    assert len(bank)==800
    check_real(bank,participants(sys.argv[1]))
    check_synthetic(bank)
