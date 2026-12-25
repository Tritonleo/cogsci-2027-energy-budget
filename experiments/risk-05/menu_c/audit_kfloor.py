"""Independent text-to-constraints audit for K v2. Standard library, no model."""
import sys
import json
import csv
import re
from pathlib import Path
from itertools import product
from hashlib import sha256
from statistics import pvariance

root=Path(sys.argv[1])
def load(name):
    return {r['id']:r for r in map(json.loads,(root/(name+'.jsonl')).read_text().splitlines())}
rows=load('messages')
proofs=load('orders')
witness=load('utility')
plan=list(csv.DictReader((root/'plan.csv').open(encoding='utf-8-sig')))
assert [x['id'] for x in plan]==list(rows) and len(rows)==32
assert len(proofs)==24 and len(witness)==8
assert len({r['prompt'] for r in rows.values()})==28
md=(root/'questions.md').read_text()
def closure(names,edges):
    # Floyd-Warshall with strict / weak propagation. No topological-sort dependency.
    reach={(a,b):0 for a in names for b in names}
    for a,b,s in edges:reach[a,b]=max(reach[a,b],s)
    for m in names:
        for i in names:
            if reach[i,m]:
                for j in names:
                    if reach[m,j]:reach[i,j]=max(reach[i,j],reach[i,m],reach[m,j])
    assert not any(reach[k,k]==2 for k in names)
    return '甲' if reach['甲','乙']==2 else '乙' if reach['乙','甲']==2 else '丙'

def amounts(t):
    chunks=re.findall(r'([松兰竹梅茶柳桂柏甲乙])可得(\d+)、(\d+)、(\d+)、(\d+)份',t)
    assert len(chunks)==10
    return {a:list(map(int,x)) for a,*x in chunks}
def histories(t,p):
    hist=[]
    for line in t.splitlines():
        if p+'可用' not in line:continue
        i,j=line.split(p+'可用')[1][:3:2]
        selected=line[-2]
        assert selected in {i,j}
        hist.append((selected,j if selected==i else i,'都选了' in line))
    assert len(hist)==4
    return hist
def sign(n):return (n>0)-(n<0)
def feat(v):return [*v,sum(v),v[1]+v[2],pvariance(v)]
cases=ambiguous=0
for pos,item in enumerate(plan,1):
    k=item['id']
    r=rows[k]; t=r['prompt']
    assert r['system']=='请按题目要求作答。'
    assert sha256((r['system']+'\n'+t).encode()).hexdigest()==item['sha256']
    assert t.replace('\n\n','\n').replace('\n','\n\n') in md
    assert int(item['slot'])==pos and len(t.split('\n\n'))==5
    assert '三个' not in t and '三项' not in t
    if k.startswith('R'):
        assert t==rows[item['repeat_of']]['prompt']
        assert pos-list(rows).index(k[1:])-1>=12
        continue
    d=amounts(t)
    assert all(len(set(v))==4 and sorted(v)==v for v in d.values())
    a,b=(histories(t,p) for p in ['小沈','小林'])
    for (i,j,f),(i2,j2,f2) in zip(a,b):
        assert i==i2 and f==f2 and j!=j2
        assert all(sign(u-v)==sign(u-w)!=0 for u,v,w in zip(feat(d[i]),feat(d[j]),feat(d[j2])))
    if k.startswith('J'):
        key={'J1':'甲' if b[0][1]=='竹' else '乙',
             'J2':'甲' if all(x>=y for x,y in zip(d['竹'],d['茶'])) else '乙',
             'J3':'甲' if a[2][-1] else '乙','J4':'甲' if b[2][-1] else '乙'}[k]
        assert item['scored_key']==key
        continue
    last=t.split('\n\n')[-1]
    assert ('小沈' in last)!=('小林' in last)
    choices=a if '小沈' in last else b
    dom=[(i,j,2) for i in d for j in d if i!=j and all(x>=y for x,y in zip(d[i],d[j]))]
    all_edges=dom+[(x,y,1) for x,y,f in choices if f]
    proof=proofs[k]
    target=closure(d,all_edges)
    assert proof['reference']==target==(item['reference_only'] or item['scored_key'])
    assert bool(item['scored_key'])==(k[0]=='W')
    assert (target=='丙')==(not proof['path'])
    if target=='丙':ambiguous+=1
    for x,order in proof['orders'].items():
        assert bool(order)==(x==target or target=='丙')
        if order:
            assert sorted(order)==sorted(d)
            assert order.index(x)<order.index('乙' if x=='甲' else '甲')
            assert all(order.index(i)<order.index(j) for i,j,_ in all_edges)
    if k[0]=='P':
        cert=witness[k]
        for flags in product([False,True],repeat=4):
            edges=dom+[(x,y,1) for (x,y,_),free in zip(choices,flags) if free]
            expect=target if all(flags[j-1] for j in cert['required_rows']) else '丙'
            assert closure(d,edges)==expect
            cases+=1
        z=cert['u_coefficient']
        # Same utility via piecewise marginal slopes.
        def total(key):
            return sum((2+z)*min(61,v)+(1+z)*min(max(0,v-61),111)+max(0,v-172) for v in d[key])
        diffs=[total(i)-total(j) for i,j,_ in choices]
        diffs.append(total(target)-total('乙' if target=='甲' else '甲'))
        assert diffs==cert['four_history_margins_then_target'] and min(diffs)>0
assert cases==128 and ambiguous==6
pairs=list(csv.reader((root/'contrasts.csv').open(encoding='utf-8-sig')))[1:]
assert len(pairs)==12 and set(sum([v[:2] for v in pairs],[]))==set(proofs)
for i,j,x,y,u,v,*rest in pairs:
    assert x!=y and x==u==v and x==proofs[i]['reference'] and y==proofs[j]['reference']
    a,b=rows[i]['prompt'],rows[j]['prompt']
    assert re.sub('、[0-9]+、[0-9]+、','、',a)==re.sub('、[0-9]+、[0-9]+、','、',b)
    assert sorted(re.findall(r'\d+',a))==sorted(re.findall(r'\d+',b))
    for name,t in amounts(a).items():
        s=amounts(b)[name]
        assert t[0]==s[0] and t[-1]==s[-1] and sum(s)==sum(t)
assert sum({x[2],x[3]}=={'甲','乙'} for x in pairs)==6
print('Independent audit OK: 32 prompts, 128 subsets, 6 ambiguity certificates, 12 fixed-floor contrasts.')
