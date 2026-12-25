"""K v2. Offline materials and scoring only. From repo root run
python3 -B experiments/risk-05/menu_c/kfloor.py NEW_DIRECTORY
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from graphlib import TopologicalSorter, CycleError
from itertools import combinations, permutations
from pathlib import Path
from statistics import median

import kmini as old

PEOPLE = old.PEOPLE
REF = old.PAIR.copy()
REPS = ('PA1','PC1','WA12','WC12')
ORDER = old.ORDER[:24] + 'J4 RPC1 J2 RWA12 J1 RPA1 J3 RWC12'.split()
READ = [k+i for k in REF for i in '12'] + list(old.CHECKS) + ['R'+k for k in REPS]
assert len(ORDER)==len(set(ORDER))==32 and set(ORDER)==set(READ)
assert all(ORDER.index('R'+k)-ORDER.index(k)>=12 for k in REPS)
BASE = dict(松=(76,86,251,257),兰=(61,67,270,342),
            竹=(14,136,213,400),梅=(13,100,249,401),
            茶=(10,134,211,398),柳=(11,170,175,397),
            桂=(78,88,253,259),柏=(63,69,272,344),
            甲=(77,87,252,258),乙=(62,68,271,343))
CONTRASTS = [(p+i,q+i) for p,q in [('PA','PC'),('PB','PD')]+
             [('WA'+k,'WC'+k) for k in '0123'] for i in '12']
assert len(set(sum(CONTRASTS,())))==24

def catalog(t):
    d=BASE.copy()
    if t in 'CD':
        for x,y in ['竹梅','茶柳']:
            a,b=d[x],d[y]
            d[x],d[y]=(a[0],*b[1:3],a[3]),(b[0],*a[1:3],b[3])
    return d

def panel(k):
    return old.CHECKS[k][0] if k.startswith('J') else k[1]

def read(text):
    cat={k:tuple(map(int,s.split('、'))) for k,s in re.findall(r'(.)可得([0-9、]+)份',text)}
    assert set(cat)==set(BASE) and len(set(cat.values()))==10
    assert all(len(x)==4 and tuple(sorted(set(x)))==x for x in cat.values())
    moves={p:[] for p in PEOPLE}
    for line in text.rsplit('\n\n',1)[0].splitlines():
        if not line.startswith(tuple('第'+k+'次，' for k in '一二三四')):continue
        c=re.search(r'(?:都选了|都分配了)(.)。',line)[1]
        for p,x,y in re.findall(r'(小.)可用(.)和(.)',line):
            assert c in (x,y) and x!=y
            moves[p].append((c,x if y==c else y,'系统给' not in line))
    assert all(len(z)==4 for z in moves.values())
    return cat,moves

def edges(cat):
    return {(i,j) for i,j in permutations(cat,2) if
           all(x>=y for x,y in zip(cat[i],cat[j])) and cat[i]!=cat[j]}

def solve(cat,moves):
    # A strict path must include at least one dominance edge. Our full graph
    # is acyclic even when all weak choice edges are tightened to strict.
    d=edges(cat)
    e=d|{(i,j) for i,j,free in moves if free}
    def order(extra):
        g=TopologicalSorter()
        for k in sorted(cat):g.add(k)
        for i,j in sorted(e|extra):g.add(j,i)
        try: seq=''.join(g.static_order())
        except CycleError:return ''
        assert set(seq)==set(cat) and all(seq.index(i)<seq.index(j) for i,j in e|extra)
        return seq
    assert order(set())
    orders={i:order({(i,j)}) for i,j in ('甲乙','乙甲')}
    def path(x,y,seen=()):
        if x==y:return ''.join(seen)+x
        for u,v in sorted(e):
            if u==x and v not in seen:
                route=path(v,y,seen+(x,))
                if route:return route
        return ''
    trails=[path(i,j) for i,j in ('甲乙','乙甲') if path(i,j)]
    if not trails:
        assert all(orders.values())
        return '丙','',orders
    assert len(trails)==1
    trail=trails[0]
    assert any(edge in d for edge in zip(trail,trail[1:]))
    assert orders[trail[0]] and not orders[trail[-1]]
    return trail[0],trail,orders

def feat(x):
    return (sum(x),4*sum(i*i for i in x)-sum(x)**2,*x,x[1]+x[2])

def cues(cat,moves,cue):
    # v1's rule and two fixed alternatives. No tie-breaking needed here.
    if cue=='floor':
        first=max(moves[:2],key=lambda r:cat[r[1]][0])
        last=min(moves[2:],key=lambda r:cat[r[0]][0])
        assert len({cat[x[1]][0] for x in moves[:2]})==len({cat[x[0]][0] for x in moves[2:]})==2
        get=lambda x:cat[x][0]
    else:
        if cue=='second':get=lambda x:cat[x][1]
        elif cue=='dispersion':get=lambda x:-feat(cat[x])[1]
        elif cue=='third':get=lambda x:-cat[x][2]
        else:raise ValueError(cue)
        first=max(moves[:2],key=lambda r:get(r[1]))
        last=min(moves[2:],key=lambda r:get(r[0]))
        assert len({get(x[1]) for x in moves[:2]})==len({get(x[0]) for x in moves[2:]})==2
    gap=lambda x:abs(get(x)-get(first[0]))
    assert gap('甲')!=gap('乙')
    return min('甲乙',key=gap) if first[2] and last[2] else '丙'

def mechanics(t,c,m):
    assert c==catalog(t)
    assert edges(c)=={tuple(x) for x in ('甲松','桂甲','桂松','乙兰','柏乙','柏兰',
                                       '竹茶' if t in 'AB' else '梅柳')}
    for person in PEOPLE:
        x=m[person]
        assert ''.join(i for i,j,s in x)=='松兰茶柳'
        assert set(j for i,j,s in x)==set('竹梅桂柏')
        assert not any({(i,j),(j,i)}&edges(c) for i,j,s in x)
    for (a,b,_),(d,e,_) in zip(*m.values()):
        assert a==d
        assert all((u-v)*(u-w)>0 for u,v,w in zip(feat(c[a]),feat(c[b]),feat(c[e])))

def utility(c,m,ref):
    # Examples are existence certificates, never hypotheses imposed by W.
    z=1 if ref=='乙' else 4
    def score(x):
        return sum(v+min(v,61)+z*min(v,172) for v in c[x])
    margins=[score(i)-score(j) for i,j,_ in m]+[score(ref)-score('甲' if ref=='乙' else '乙')]
    assert min(margins)>0
    return z,margins

def omit(m,indices):
    return [(x,y,i not in indices) for i,(x,y,_) in enumerate(m,1)]

def masks(c,m):
    full,_,_=solve(c,m)
    essential=tuple(i for i in range(1,5) if solve(c,omit(m,(i,)))[0]=='丙')
    assert len(essential)==2
    for n in range(5):
        for idx in combinations(range(1,5),n):
            val,_,_=solve(c,omit(m,idx))
            assert val==('丙' if set(essential).intersection(idx) else full)
    return essential

def build():
    src=old.generate()
    out={}
    audit=[]
    for k in READ:
        if k.startswith('R'):
            out[k]={**out[k[1:]],'id':k}
            continue
        row=src[k]
        t=panel(k)
        d=catalog(t)
        def change(match):
            label=match[1]
            return label+'可得'+'、'.join(map(str,d[label]))+'份'
        text=re.sub(r'(.)可得[0-9、]+份',change,row['prompt'])
        if k=='J2':
            text=text.rsplit('\n\n',1)[0]+'\n\n把竹和茶各自的四个结果从小到大排列。竹在每个位置上都不低于茶吗？甲表示是，乙表示否。只回答甲或乙。'
        system=row['system']
        c,m=read(text)
        mechanics(t,c,m)
        r=dict(id=k,system=system,prompt=text,reference=row['reference'])
        r['sha256']=hashlib.sha256((system+'\n'+text).encode()).hexdigest()
        if k.startswith('J'):
            assert '三个' not in text
            assert m['小林'][0][1]=='竹'
            if k=='J2':assert [a>b for a,b in zip(c['竹'],c['茶'])]==[True,False,True,True]
            if k=='J3':assert m['小沈'][2][2]
            if k=='J4':assert not m['小林'][2][2]
            assert r['reference']==dict(J1='甲',J2='乙',J3='甲',J4='乙')[k]
        else:
            p=PEOPLE[int(k[-1])-1]
            assert p in text.split('\n\n')[-1] and ('丙' in text)==k.startswith('W')
            for who in PEOPLE:
                assert [i for i,x in enumerate(m[who],1) if not x[2]]==(
                    [int(k[2])] if k.startswith('W') and k[2]!='0' else [])
            v,path,orders=solve(c,m[p])
            assert v==REF[k[:-1]][int(k[-1])-1]==r['reference']
            r.update({cue:cues(c,m[p],cue) for cue in ['floor','second','third','dispersion']})
            assert r['second']==r['third']==r['dispersion']==v
            assert old.cue_only(src[k],False,False)==v
            assert (v==r['floor'])==(t in 'AB')
            r.update(path=path,orders=orders)
            if k.startswith('P'):
                z,diff=utility(c,m[p],v)
                essential=masks(c,m[p])
                audit.append(dict(id=k,required_rows=essential,u_coefficient=z,
                                  four_history_margins_then_target=diff))
        out[k]=r
    assert len(set(r['sha256'] for r in out.values()))==28
    assert max(len((r['system']+r['prompt']).encode()) for r in out.values())<3000
    for i,j in CONTRASTS:
        a,b=out[i],out[j]
        assert a['reference']!=b['reference'] and a['floor']==b['floor']==a['reference']
        assert a['system']==b['system']
        assert [z for z,(x,y) in enumerate(zip(a['prompt'].split('\n\n'),b['prompt'].split('\n\n'))) if x!=y]==[1]
        c,m=read(a['prompt']);d,n=read(b['prompt'])
        assert m==n and sorted(sum(c.values(),()))==sorted(sum(d.values(),()))
        for key in c:
            x,y=c[key],d[key]
            assert (x[0],x[-1],sum(x),median(x))==(y[0],y[-1],sum(y),median(y))
            assert (x!=y)==(key in '竹梅茶柳')
    for i in REF:
        assert out[i+'1']['prompt'].split('\n\n')[:-1]==out[i+'2']['prompt'].split('\n\n')[:-1]
    return out,audit

def score(responses):
    """Score one configuration. Never use a rationale or fill in missing answers."""
    if len(responses)!=32 or {r['id'] for r in responses}!=set(ORDER):
        raise ValueError('One row per planned ID required, including missing values.')
    v={}
    for r in responses:
        k=r['id']
        x=(r.get('answer') or '').strip()
        allowed='甲乙丙' if k.lstrip('R').startswith('W') else '甲乙'
        v[k]=x if r.get('finish')=='stop' and len(x)==1 and x in allowed else '-'
    obs={p:v[p+'1']+v[p+'2'] for p in REF}
    match={p:int(obs[p]==REF[p]) for p in REF}
    P=sum(match[p] for p in old.P_IDS)
    f=sum(match[p] for p in ['WA0','WC0'])
    split=sum(match[p] for p in ['WA1','WC1','WA2','WC2'])
    last=match['WA3']+match['WC3']
    checks=sum(v[k]==old.CHECKS[k][-1] for k in old.CHECKS)
    reps=sum(v[k]!='-' and v[k]==v['R'+k] for k in REPS)
    missing=[k for k in ORDER if v[k]=='-']
    ok=not missing and checks==4 and reps>=3
    # Version contrasts by individual. Single votes are never substituted for pairs.
    counts={'P':Counter(),'W':Counter()}
    detail={}
    for a,b in CONTRASTS:
        x,y=v[a],v[b]
        i,j=(REF[s[:-1]][int(s[-1])-1] for s in (a,b))
        kind=('缺失' if '-' in [x,y] else '按关系换答' if (x,y)==(i,j)
              else '反向换答' if (x,y)==(j,i) else '同答' if x==y else '其他换答')
        counts[a[0]][kind]+=1
        detail[a+'-'+b]=kind
    w=f>=1 and split>=3 and last==2
    p=P>=3
    verdict=('质量未过' if not ok else '两项均达线' if w and p else
             '仅条件判断达线' if w else '仅自由预测达线' if p else '两项均未达线')
    return dict(observed=obs,free=P,full=f,selective=split,third=last,
                checks=checks,repeats=reps,missing=missing,verdict=verdict,
                contrasts=detail,counts=counts,
                repeated_contrasts={a+'-'+b:((v[a],v[b]),(v['R'+a],v['R'+b]))
                                    for a,b in CONTRASTS if a in REPS})

def simulate(rows):
    # Give every candidate perfect reading checks and exact repetitions.
    out=[]
    for name,rule in [('固定选甲',lambda k:'甲'),
                      ('旧版保底规则',lambda k:rows[k]['floor']),
                      ('只比较第二低收益',lambda k:rows[k]['second']),
                      ('只比较第三低收益',lambda k:rows[k]['third']),
                      ('只比较方差',lambda k:rows[k]['dispersion']),
                      ('把系统分配也当自选',lambda k:rows['P'+k[1]+k[-1]]['reference']),
                      ('遇分配就答丙',lambda k:'丙' if k.startswith('W') and k[2]!='0' else rows[k]['reference']),
                      ('个人关系推断',lambda k:rows[k]['reference'])]:
        answers={k:rows[k]['reference'] if k[0]=='J' else rule(k) for k in READ if k[0]!='R'}
        a=[dict(id=k,finish='stop',answer=answers[k.lstrip('R')]) for k in ORDER]
        s=score(a)
        out.append([name,s['free'],s['full'],s['selective'],s['third'],
                    s['counts']['P']['按关系换答'],s['counts']['W']['按关系换答'],s['verdict']])
    assert out[1][1:7]==[2,1,2,1,0,0]
    assert all(out[i][1:]==out[-1][1:] for i in (2,3,4))
    assert out[-1][1:7]==[4,2,4,2,4,8]
    for k,fields in [('PC1',dict(finish='length')),('WC12',dict(answer='乙。')),
                     ('J2',dict(answer='甲')),('PC2',dict(answer='丙'))]:
        assert score([dict(r,**fields) if r['id']==k else r for r in a])['verdict']=='质量未过'
    assert score([dict(r,answer='甲') if r['id'] in ('RPA1','RWC12') else r
                  for r in a])['verdict']=='质量未过'
    return out

def save(out):
    rows,witness=build()
    sims=simulate(rows)
    out.mkdir(parents=True,exist_ok=False)
    def csvfile(name,lines):
        with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(lines)
    def js(name,vals):
        (out/name).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in vals),encoding='utf-8')
    csvfile('plan.csv',[['slot','id','repeat_of','reference_only','scored_key','sha256']]+
            [[n,k,k[1:] if k.startswith('R') else '',rows[k]['reference'] if k[0]=='P' else '',
              rows[k]['reference'] if k[0] in 'WJ' else '',rows[k]['sha256']]
             for n,k in enumerate(ORDER,1)])
    csvfile('contrasts.csv',[['同一人物左题','同一人物右题','关系推断左','关系推断右','保底左','保底右','左关系链','右关系链']]+
            [[a,b,rows[a]['reference'],rows[b]['reference'],rows[a]['floor'],rows[b]['floor'],
              rows[a]['path'],rows[b]['path']] for a,b in CONTRASTS])
    csvfile('shortcuts.csv',[['离线规则','P人物对/4','W全自选/2','W交叉/4','W第三次/2','P定向换答/4',
                              'W定向换答/8','假定检查与复问无误时的结果']]+sims)
    js('messages.jsonl',[{p:rows[k][p] for p in ('id','system','prompt')} for k in ORDER])
    js('orders.jsonl',[{p:r[p] for p in ('id','reference','path','orders','floor','second','third','dispersion')}
                       for k,r in rows.items() if k[0] in 'PW'])
    js('utility.jsonl',witness)
    lines=['# K 组修订版　全部 32 问原文',
           '离线审阅稿，未发送。两家拟使用同一题本，各 32 问，按计划位置独立开新会话。以下按对照关系排列，复问也逐字展开。标题和计划位置不发给模型。每题的系统消息均为“请按题目要求作答。”']
    for k in READ:
        role={'P':'自由预测','W':'条件判断','J':'读题检查','R':'原样复问'}[k[0]]
        lines.extend([f'## {k}　{role}　计划第 {ORDER.index(k)+1} 问',rows[k]['prompt'].replace('\n','\n\n').replace('\n\n\n\n','\n\n')])
    (out/'questions.md').write_text('\n\n'.join(lines)+'\n',encoding='utf8')
    print('32 slots, 28 unique, 12 matched reversals. No requests.')
    for s in sims:print(s)

if __name__=='__main__':save(Path(sys.argv[1]))
