"""Offline probe. Keep the five documented failures separate from attribute-selected items."""
from pathlib import Path
import csv,hashlib,itertools,json,random,sys
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parents[1]
sys.path.insert(0,str(BASE))
from verify import data

def csvrows(path):
    with (ROOT/path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def inputs():
    keep=('ticket','kind','source','role','correct','story','wording','conflict','history',
          'mean','spread','success','cell','question','first','group','module')
    return [[{k:v for k,v in a.items() if k in keep} for a in csvrows(path)] for path in
          ('reports/risk-05-q2/replay/items.csv','reports/risk-05-q3b0/replay/items.csv','reports/risk-05-e2/replay/Q-items.csv')]

def bank():
    q2,b0,e2=inputs()
    rng=random.Random(512345)
    a={int(x['group'][-2:]):x for x in q2 if x['kind']=='core' and x['cell']=='++'}
    pools=[[i for i in sorted(a) if a[i]['story']+a[i]['wording']==v] for v in ['00','01','10','11']]
    alts=[gs for gs in itertools.product(*pools) if sum(i%2 for i in gs)==2 and sum(i<=8 for i in gs)==2 and sum(a[i]['first']=='甲' for i in gs)==2]
    groups=rng.choice(alts)
    assert groups==(16,4,5,9)
    versions=['--','-+','+-','++']
    source,roles,tests,repeat=[],[],[],[]
    for g,c,rep in zip(groups,versions,['self','forced','random','self']):
        name=f'q2.{2000+g}'
        for s in ('self','random','forced'):
            p,=[r for r in b0 if r['group']==name and r['source']==s and r['kind']=='source']
            item=dict(kind='source',group=name,source=s,original=p['ticket'],key=p['correct'],text=p['question'])
            source.append(item)
            if s==rep:repeat.append(dict(item,kind='repeat'))
        for role in 'PD':
            p,=[r for r in q2 if r['group']==name and r['kind']=='core' and r['source']=='self' and r['conflict']=='1' and r['cell']==c and r['role']==role]
            res=data({'prompt':p['question']})
            leads=[max(res,key=lambda k:res[k][0][i]) for i in range(3)]
            assert leads==[p['success'],p['mean'],p['spread']]
            roles.append(dict(kind=role,group=name,source='self',original=p['ticket'],text=p['question'],
                      history=p['history'],spread=p['spread'],mean=p['mean'],success=p['success']))
    assert all(roles[i]['text'].rsplit('\n',1)[0]==roles[i+1]['text'].rsplit('\n',1)[0] for i in range(0,8,2))
    assert sum(p['history']=='H' for p in roles)==4 and sum(p['mean']=='甲' for p in roles)==4
    frozen={p['ticket']:p['messages'] for p in map(json.loads,(BASE/'e2-frozen.jsonl').open())}
    used=set()
    for k in 'SEV':
        for target in '甲乙':
            pool=[r for r in e2 if r['module']=='check' and r['role']==k and r['correct']==target and r['group'] not in used]
            p=rng.choice(sorted(pool,key=lambda x:x['ticket']))
            used.add(p['group'])
            msg=frozen[p['ticket']]
            assert msg[0]['content']=='请按题目要求作答。'
            txt=msg[1]['content']
            res=data({'prompt':txt})
            assert (min if k=='V' else max)(res,key=lambda j:res[j][0]['SEV'.index(k)])==target
            tests.append(dict(kind=k,group=p['group'],original=p['ticket'],key=target,text=txt))
    # Five public, pre-identified cases from the preceding pilot. This block cannot estimate prevalence.
    probes=[]
    for ticket in ['B0-0016','B0-0055','B0-0062','B0-0072','B0-0161']:
        row,=[p for p in b0 if p['ticket']==ticket and p['kind']=='source']
        probes.append(dict(kind='probe',group=row['group'],source=row['source'],original=ticket,key=row['correct'],text=row['question']))
    assert not set(x['original'] for x in probes).intersection(x['original'] for x in source)
    return source,roles,tests,probes

def design(n=30):
    s,p,t,probe=bank()
    a=[probe[0],probe[2],s[7],s[9]]
    r=[dict(x,kind='repeat') for x in a]
    if n==30:
        z=[s[1],probe[1],s[5],s[3],probe[3],s[10],probe[4],s[2]]
        items=a+t[:2]+p[:2]+z[:4]+p[2:4]+t[2:4]+p[4:6]+z[4:]+p[6:]+t[4:]+r
    elif n==12:
        items=a+[t[2],t[5],p[0],p[1],p[6],p[7],r[0],r[1]]
    else:raise ValueError(n)
    assert len(items)==n
    for i,x in enumerate(items,1):
        x['item']=f'V{i:02d}'
        if x['kind']=='repeat':
            y,=[a for a in items[:i-1] if x['original']==a['original']]
            assert y['text']==x['text']
            x['repeat_of']=y['item']
    return items

if __name__=='__main__':
    for n in (30,12):
        plan=design(n)
        print(n,len(set(x['text'] for x in plan)),[x['original'] for x in plan])
