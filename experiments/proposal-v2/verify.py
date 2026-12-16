"""Independent enumeration of 20 equiprobable tickets. Does not import the generator."""
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import pvariance

here=Path(__file__).resolve().parent


def check(rows):
    counts=Counter()
    lottery_seen=set()
    collisions=Counter()
    checks=Counter()
    inner=Counter()
    labels=Counter()
    for r in rows:
        f=r['family']
        counts[r['split'],f]+=1
        if f=='frame':
            assert r['keep'] == r['pot']-r['lose'] == Fraction(r['pot']*r['percent'],100)
            assert 0<r['percent']<100
            continue
        if f=='simple':
            assert r['low']<r['gain']<r['high'] and r['low']+r['high']==2*r['gain']
            expected=[]
            for b in r['balances']:
                assert b+r['low']<r['target']<b+r['high']
                expected.append('sure' if b+r['gain']>=r['target'] else 'variable')
            assert r['answers']==expected==['variable','sure']
            continue
        v=r['values']
        assert v==sorted(set(v)) and len(v)==(5 if f=='transfer5' else 4)
        tickets={}
        for lab in 'XY':
            freq=r[lab.lower()]
            assert len(freq)==len(v) and sum(freq)==20 and min(freq)>0
            assert tuple(freq) not in lottery_seen
            lottery_seen.add(tuple(freq))
            tickets[lab]=[z+r['balance'] for z,n in zip(v,freq) for _ in range(n)]
        x,y=tickets.values()
        def winner(u,v):
            assert u!=v
            return 'X' if u>v else 'Y'
        def choose(t):
            return winner(sum(z>=t for z in x),sum(z>=t for z in y))
        if f=='conflict':
            assert r['answers']==dict(ev=winner(sum(x),sum(y)),threshold=choose(r['target']))
            assert len(set(r['answers'].values()))==2
            continue
        assert sum(x)==sum(y)
        assert (pvariance(x)==pvariance(y))==(f!='control4')
        seq=[choose(t) for t in r['targets']]
        assert seq==r['answers'] and len(seq)==len(v)-1
        changes=sum(x!=y for x,y in zip(seq,seq[1:]))
        assert changes=={'matched4':2,'control4':1}.get(f,changes) and changes>0
        if r['split']!='main':
            continue
        for threshold,ans in zip(r['targets'],seq):
            first=min(t for t in x if t>=threshold)
            u,w=x.count(first),y.count(first)
            checks[f]+=1
            labels[f]+=(ans=='X')==(r['label_x']=='甲')
            if u!=w and winner(u,w)!=ans:
                collisions[f]+=1
                if threshold in r["targets"][1:-1]:
                    inner[f]+=1
    assert len(rows)==len({r['id'] for r in rows})==145
    assert {k:n for (s,k),n in counts.items() if s=='main'}==dict(
        simple=48,matched4=16,control4=16,transfer5=16,conflict=16,frame=24)
    assert checks==dict(matched4=48,control4=48,transfer5=64)
    assert all(2*labels[f]==n for f,n in checks.items())
    assert inner==dict(control4=8,transfer5=8)
    assert collisions==dict(control4=12,transfer5=12)
    return counts,collisions


if __name__=='__main__':
    rows=[json.loads(s) for s in (here/'candidate.jsonl').read_text().splitlines()]
    print(check(rows))
