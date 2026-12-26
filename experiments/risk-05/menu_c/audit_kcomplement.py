"""Second implementation. Reconstruct cues and reachability from printed Chinese text."""
from pathlib import Path
from itertools import product, combinations
from hashlib import sha256
from statistics import pvariance
import re,json,csv,sys
from fractions import Fraction as F
root=Path(sys.argv[1])

def js(name):
    return [json.loads(x) for x in (root/(name+'.jsonl')).read_text().splitlines()]

def sheet(name):
    return list(csv.reader((root/(name+'.csv')).open(encoding='utf-8-sig')))[1:]

def parse(t):
    opts=re.findall(r'(.?)可得([0-9、]+)份',t)
    assert len(opts)==10
    cat={n:tuple(map(int,v.split('、'))) for n,v in opts}
    assert len(set(cat.values()))==10 and set(cat)==set('松兰竹梅茶柳桂柏甲乙')
    assert all(len(v)==5 and tuple(sorted(set(v)))==v for v in cat.values())
    lines=[x for x in t.splitlines() if '小沈可用' in x]
    assert len(lines)==4
    menus={}
    for p in ('小沈','小林'):
        history=[]
        for x in lines:
            a,b=x.split(p+'可用')[1][:3:2]
            c=x[-2]
            assert c in (a,b)
            history.append((c,a if b==c else b,'系统给' not in x))
        menus[p]=history
        assert ''.join(x for x,_,_ in history)=='松兰茶柳'
        assert ''.join(y for _,y,_ in history)==('梅竹桂柏' if p=='小沈' else '竹梅柏桂')
    return cat,menus

def infer(cat,hist):
    # Floyd-Warshall closure. 2 = strict, 1 = weak, 0 = absent.
    r={(x,y):2*int(x!=y and all(a>=b for a,b in zip(cat[x],cat[y]))) for x in cat for y in cat}
    for x,y,free in hist:
        assert not r[x,y] and not r[y,x]
        if free:r[x,y]=1
    orig=r.copy()
    for k in cat:
        for i in cat:
            if not r[i,k]:continue
            for j in cat:
                if r[k,j]:r[i,j]=max(r[i,j],r[i,k],r[k,j])
    assert all(r[i,i]<2 for i in cat)
    return ('甲' if r['甲','乙']==2 else '乙' if r['乙','甲']==2 else '丙'),orig

def check_witness(cat,hist,cert,ref):
    # Independently integrate the decreasing marginal slopes.
    t=cert['z']
    def utility(v):
        knots=(0,50,100,374,10000)
        return sum(max(0,min(hi,v)-lo)*s for lo,hi,s in zip(knots,knots[1:],(11+t,3+t,3,1)))
    vals={x:sum(map(utility,a)) for x,a in cat.items()}
    margins=[vals[x]-vals[y] for x,y,_ in hist]+[vals[ref]-vals['甲' if ref=='乙' else '乙']]
    assert min(margins)>0 and margins==cert['margins']

def calc(x):
    a,b,c,d,e=x
    mu=F(sum(x),5);var=pvariance(list(map(F,x)))
    return [a,b,c,d,e,mu,var,e-a,var/mu**2,(mu,var),(a,e,mu),
            *[F(sum(x[:n]),n) for n in (2,3,4)],*[F(sum(x[-n:]),n) for n in (2,3,4)],
            (a,b,c),(c,d,e),tuple(t-mu for t in x),sum(abs(t-mu) for t in x),d-b,
            sum((t-mu)**3 for t in x),sum((t-mu)**4 for t in x),(mu,var,a,e),*combinations(x,2),a+d]

rows=js('messages');keys={r['id']:r for r in js('orders')}
plan=sheet('plan');book=(root/'questions.md').read_text()
assert len(rows)==len(plan)==32 and len(keys)==24
assert len({r['prompt'] for r in rows})==28
dct={};catmap={};amb=0
for idx,(r,(pos,k,rep,ref,answer,digest)) in enumerate(zip(rows,plan),1):
    assert idx==int(pos) and k==r['id'] and k not in dct
    t=r['prompt'];dct[k]=t
    assert r['system']=='请按题目要求作答。'
    assert sha256((r['system']+'\n'+t).encode()).hexdigest()==digest
    assert re.sub(r'\n+','\n\n',t) in book.split('## '+k+'　')[1].split('## ')[0]
    d,h=parse(t)
    if rep:
        assert t==dct[rep] and idx-list(dct).index(rep)-1>=12
        continue
    if k[0]=='J':
        z={'J1':h['小林'][0][1]=='竹','J2':all(a>=b for a,b in zip(d['竹'],d['茶'])),
           'J3':h['小林'][2][2],'J4':h['小沈'][2][2]}[k]
        assert answer==('甲' if z else '乙')
        continue
    catmap.setdefault(k[1:3],d)
    assert catmap[k[1:3]]==d
    target=re.findall('小[沈林]',t.split('\n\n')[-1])
    assert len(set(target))==1
    p=target[0]
    assert (k[0]=='P')==bool(ref)==('丙' not in t)
    assert [n for n,(_,_,f) in enumerate(h[p],1) if not f]==([int(k[3])] if k[0]=='W' and k[3]!='0' else [])
    label,graph=infer(d,h[p]);proof=keys[k]
    assert label==(ref or answer)==proof['reference']
    if label=='丙':amb+=1
    path=proof['path']
    assert bool(path)==(label!='丙')
    if path:
        assert path[0]==label and set(path[::len(path)-1])=={'甲','乙'}
        weights=[graph[a,b] for a,b in zip(path,path[1:])]
        assert min(weights)>=1 and max(weights)==2
    for option,order in proof['orders'].items():
        assert bool(order)==(option==label or label=='丙')
        if order:
            assert sorted(order)==sorted(d)
            assert order.index(option)<order.index('甲' if option=='乙' else '乙')
            assert all(order.index(x)<order.index(y) for (x,y),a in graph.items() if a)
assert amb==4
n=0
for cert in js('utility'):
    family=cert['family'];s=str(cert['version']);p=cert['person']
    d=catmap[family+s]
    h=parse(next(v for k,v in dct.items() if k[1:3]==family+s))[1][p]
    ref='乙' if (p=='小沈')==(s=='0') else '甲'
    check_witness(d,h,cert,ref)
    for mask in product([False,True],repeat=4):
        chosen=[(i,j,f) for (i,j,_),f in zip(h,mask)]
        pred=ref if all(mask[q-1] for q in cert['required']) else '丙'
        assert infer(d,chosen)[0]==pred
        n+=1
assert n==320
pairs=sheet('contrasts')
assert len(pairs)==12 and set([k for pair in pairs for k in pair[:2]])==set(keys)
for i,j,g,task,p,cut,x,y,pa,pb in pairs:
    assert x==keys[i]['reference']!=keys[j]['reference']==y
    assert re.sub(r'\d','*',dct[i])==re.sub(r'\d','*',dct[j])
    assert p in dct[i].split('\n\n')[-1]
    assert sorted(catmap[i[1:3]].values())==sorted(catmap[j[1:3]].values())
features={k:{i:calc(x) for i,x in d.items()} for k,d in catmap.items()}
for idx,rec in enumerate(sheet('coverage')):
    blocked=''.join(g for g in 'ABCDE' if all(features[g+'0'][i][idx]==features[g+'1'][i][idx] for i in catmap[g+'0']))
    assert rec[1]==(blocked or '无')
    assert blocked
    nblock=sum(row[2] in blocked for row in pairs)
    assert list(map(int,rec[2:]))==[nblock,24-nblock,12-nblock]
# Critical threshold points, open intervals and both unbounded intervals.
allvals=sorted({v for d in catmap.values() for t in d.values() for v in t})
levels=[x+F(s,2) for x in allvals for s in (0,1)]+[0]
for t in levels:
    def at(a):
        return sum(x>=t for x in a),sum(max(0,x-t) for x in a)
    assert any(all(at(catmap[g+'0'][k])==at(catmap[g+'1'][k]) for k in catmap[g+'0']) for g in 'AB')
from math import log
prs=sheet('predictions')
qids=(root/'predictions.csv').read_text(encoding='utf-8-sig').splitlines()[0].split(',')[1:]
assert set(qids)==set(keys)
for (name,*answers),totals in zip(prs,sheet('simulation'),strict=True):
    assert totals[0]==name and len(answers)==24
    correct={k:a==keys[k]['reference'] for k,a in zip(qids,answers)}
    counts=[sum(correct[a] and correct[b] for a,b,g,t,*_ in pairs if x in (g,t)) for x in 'PWABCDE']
    assert [sum(correct.values())]+counts==list(map(int,totals[1:-1]))

for metric in (lambda x:x[0]+x[2]+3*x[3],lambda x:sum(map(log,x))/5):
    for k,r in keys.items():
        d,menus=parse(dct[k])
        h=menus[re.findall('小[沈林]',dct[k].split('\n\n')[-1])[0]]
        u={i:metric(v) for i,v in d.items()}
        left=0 if u[h[0][1]]>u[h[1][1]] else 1
        right=2 if u[h[2][0]]<u[h[3][0]] else 3
        assert abs(u[h[0][1]]-u[h[1][1]])>1e-7 and abs(u[h[2][0]]-u[h[3][0]])>1e-7
        val=u[h[left][0]]
        out='甲' if abs(val-u['甲'])<abs(val-u['乙']) else '乙'
        if not h[left][2] or not h[right][2]:out='丙'
        assert out==r['reference']
print('Independent audit passed: 32 slots, 24 references, 4 ambiguity certificates, 320 masks,',
      len(sheet('coverage')),'fixed feature classes and',len(levels),'threshold probes.')
