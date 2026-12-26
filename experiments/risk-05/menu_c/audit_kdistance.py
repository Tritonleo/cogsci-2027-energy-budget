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
    co=cert['knots']
    assert co and all(w>0 for x,w in co) and sorted(co)==co
    def utility(v):
        # Sum integer marginal utilities, using a unit baseline beyond the final knot.
        return sum(1+sum(w for x,w in co if unit<=x) for unit in range(1,v+1))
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
           'J3':sum(abs(x-y) for x,y in zip(d['兰'],d['甲']))<sum(abs(x-y) for x,y in zip(d['兰'],d['乙'])),'J4':h['小沈'][2][2]}[k]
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
witnesses={}
for cert in js('utility'):
    family=cert['family'];s=str(cert['version']);p=cert['person']
    d=catmap[family+s]
    h=parse(next(v for k,v in dct.items() if k[1:3]==family+s))[1][p]
    ref='乙' if (p=='小沈')==(s=='0') else '甲'
    assert witnesses.setdefault(ref,cert['knots'])==cert['knots']
    check_witness(d,h,cert,ref)
    for mask in product([False,True],repeat=4):
        chosen=[(i,j,f) for (i,j,_),f in zip(h,mask)]
        assert cert['broken']==(family=='F' and ref=='甲')
        pred=ref if not cert['broken'] and all(mask[q-1] for q in cert['required']) else '丙'
        assert infer(d,chosen)[0]==pred
        n+=1
assert n==384
pairs=sheet('contrasts')
assert len(pairs)==12 and set([k for pair in pairs for k in pair[:2]])==set(keys)
for i,j,g,task,p,cut,x,y,pa,pb,l0,l1,d0,d1 in pairs:
    assert (x!=l0)==(g in "CF") and (y!=l1)==(g=="C")
    assert x==keys[i]['reference']!=keys[j]['reference']==y
    assert re.sub(r'\d','*',dct[i])==re.sub(r'\d','*',dct[j])
    assert p in dct[i].split('\n\n')[-1]
    assert sorted(catmap[i[1:3]].values())==sorted(catmap[j[1:3]].values())
features={k:{i:calc(x) for i,x in d.items()} for k,d in catmap.items()}
for idx,rec in enumerate(sheet('coverage')):
    blocked=''.join(g for g in 'ABCDEF' if all(features[g+'0'][i][idx]==features[g+'1'][i][idx] for i in catmap[g+'0']))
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
distance_ids=set('PA12 WA01 PB11 WB02 PD01 PE02 WE00'.split())
steps={r[0]:r for r in sheet('log_steps')}
locs={r[0]:r for r in sheet('local_steps')}
assert len(locs)==24
for suffix in ('00','10'):
    orig,mod=[dct['W'+x+suffix] for x in 'EF']
    assert orig.replace('柏可得46、48、124、378、470','柏可得46、48、124、375、470')==mod!=orig
    assert locs['WE'+suffix][2:11]==locs['WF'+suffix][2:11]
    assert steps['WE'+suffix][2:11]==steps['WF'+suffix][2:11]
for (name,*answers),totals in zip(prs,sheet('simulation'),strict=True):
    assert totals[0]==name and len(answers)==24
    correct={k:a==keys[k]['reference'] for k,a in zip(qids,answers)}
    group=lambda k:0 if k in distance_ids else 1 if k[1]=='C' else 2 if k=='WF00' else 3
    counts=[sum(correct[k] for k in keys if group(k)==j) for j in range(4)]
    assert [sum(correct.values())]+counts==list(map(int,totals[1:6]))
    byid=dict(zip(qids,answers))
    assert totals[6:]==[byid[k] for k in ['WE00','WF00','WE10','WF10']]

from math import prod
pred={name:dict(zip(qids,ans,strict=True)) for name,*ans in prs}
assert len(steps)==24 and len(pred)==13
for i,j,g,task,p,cut,x,y,pa,pb,l0,l1,d0,d1 in pairs:
    assert pred['局部支配加最近匹配'][i]==d0 and pred['局部支配加最近匹配'][j]==d1
    assert pred['对数匹配'][i]==l0 and pred['对数匹配'][j]==l1
    assert tuple(keys[k]['path'] for k in (i,j))==(pa,pb)
for k,r in keys.items():
    d,menus=parse(dct[k])
    who=re.findall('小[沈林]',dct[k].split('\n\n')[-1])[0]
    h=menus[who]
    # Alternative reconstruction: compare all nondecreasing quantile differences.
    links=[]
    for a,b in product([0,1],[2,3]):
        v1,v2=d[h[a][1]],d[h[b][0]]
        if min(x-y for x,y in zip(v1,v2))>=0 and sum(v1)>sum(v2):
            links.append((a,b))
    (pre,post),=links
    f=h[pre][0];z=h[post][1]
    gap=lambda j:[abs(a-b) for a,b in zip(d[f],d[j])]
    cut=not (h[pre][2] and h[post][2])
    def check(name,metric):
        a,b=[metric(j) for j in '甲乙']
        assert a!=b
        ans='丙' if cut else '甲' if a<b else '乙'
        assert pred[name][k]==ans
        return ans
    near=check('局部支配加最近匹配',lambda j:sum(gap(j)))
    check('局部加欧氏距离',lambda j:sum(x*x for x in gap(j)))
    check('局部加最高项半权',lambda j:sum(gap(j))-gap(j)[-1]/2)
    check('局部加逐项对数距离',lambda j:sum(abs(log(x/y)) for x,y in zip(d[f],d[j])))
    opt=[i for i,j in ('甲乙','乙甲') if all(a>=b for a,b in zip(d[i],d[f])) and all(a>=b for a,b in zip(d[z],d[j]))]
    assert ('丙' if cut or len(opt)!=1 else opt[0])==pred['只核两端支配'][k]==r['reference']
    if k in distance_ids:
        assert {r['reference'],near}==set('甲乙')
        assert gap(r['reference'])==[0,0,0,2,22]
        assert gap(near)==[5,10,0,2,1]
    elif k!='WF00':assert near==r['reference']
    row=locs[k]
    assert row[2]==who and row[4:13]==[str(pre+1),h[pre][1],str(post+1),h[post][0],f,
                                      str(sum(gap('甲'))),str(sum(gap('乙'))),r['reference'],near]
    for name,metric in [('第一加第三加三倍第四',lambda x:x[0]+x[2]+3*x[3]),
                        ('对数匹配',lambda x:sum(map(log,x))/5)]:
        u={i:metric(v) for i,v in d.items()}
        left=0 if u[h[0][1]]>u[h[1][1]] else 1
        right=2 if u[h[2][0]]<u[h[3][0]] else 3
        assert abs(u[h[0][1]]-u[h[1][1]])>1e-7 and abs(u[h[2][0]]-u[h[3][0]])>1e-7
        val=u[h[left][0]]
        out='甲' if abs(val-u['甲'])<abs(val-u['乙']) else '乙'
        if not h[left][2] or not h[right][2]:out='丙'
        assert out==pred[name][k]
        if name=='对数匹配':
            row=steps[k]
            assert row[1:3]==[k[1],who]
            assert int(row[3])==next((idx for idx,(_,_,b) in enumerate(h,1) if not b),0)
            assert row[4:9]==[str(left+1),h[left][1],h[left][0],str(right+1),h[right][0]]
            assert all(abs(float(row[j])-abs(val-u[x]))<1e-8 for j,x in enumerate('甲乙',9))
            assert row[11:]==[r['reference'],out]
            if k[1]=='C':
                assert out!=r['reference']
                assert all(u[x]>u[y] for x in '竹梅' for y in '松兰')
            elif k=='WF00':assert (out,near,r['reference'])==('甲','乙','丙')
            else:assert out==r['reference']
assert sum(r['reference']!=pred['对数匹配'][k] and '丙' not in [r['reference'],pred['对数匹配'][k]] for k,r in keys.items())==6
assert len(js('offset_proof'))==20
for cert in js('thresholds'):
    c=cert['coefficients_low_to_high']
    lo,hi=F(cert['lower']),F(cert['upper'])
    assert 0<hi-lo<F(1,10**8)
    def evaluate(t):
        return prod(t+x for x in cert['left'])-prod(t+x for x in cert['right'])
    assert evaluate(lo)>0>evaluate(hi)
    assert all(evaluate(i)==sum(a*i**j for j,a in enumerate(c)) for i in range(len(c)+1))
# Check actual log distances at samples on both sides of each positive root.
for g in 'ABDEF':
    for b in (0,18,19,56,57,1000):
        d=catmap[g+'0']
        l={key:sum(log(x+b)/5 for x in vec) for key,vec in d.items()}
        choices=''.join(min('甲乙',key=lambda y:abs(l[i]-l[y])) for i in '松兰')
        want='甲乙' if b<=18 else ('乙乙' if b<=56 or g in 'BEF' else '甲甲')
        assert choices==want

for cert in js('offset_proof'):
    d=catmap['C0' if cert['group']=='all' else cert['group']+'0']
    coeffs=cert['coefficients_low_to_high']
    assert coeffs[0]>0 and min(coeffs)>=0
    assert len(coeffs)==5*len(cert['greater'])+1
    # Polynomial identity via more distinct evaluation points than its degree.
    for w in range(len(coeffs)+1):
        def value(names):return prod(w+x for i in names for x in d[i])
        assert value(cert['greater'])-value(cert['less'])==sum(c*w**i for i,c in enumerate(coeffs))
for g,s,name,*rest in sheet('numbers'):
    v=catmap[g+s][name]
    assert tuple(map(int,rest[:5]))==v
    assert [sum(v),sum(a*a for a in v)]==list(map(int,rest[5:7]))
    assert float(rest[7])==sum(v)/5 and float(rest[8])==pvariance(v)
    assert int(rest[9])==prod(v) and abs(float(rest[10])-sum(map(log,v))/5)<1e-8
print('Verified 32 messages, 384 record masks, 4 ambiguous cases, 7 distance reversals,',
      '8 original log contrasts, 1 three-way disagreement, 8 shared directions,',
      len(sheet('coverage')), 'fixed feature classes and',len(levels),'threshold probes.')
