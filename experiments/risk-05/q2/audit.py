"""Independently derive contrasts from the literal Chinese and the two response labels."""
from collections import Counter, defaultdict
from math import sqrt
from statistics import stdev, mean
import re
from scipy.stats import t
from protocol import verify
from verify import data


def inspect(p):
    text=p['messages'][1]['content']
    lines=text.splitlines()
    assert p['messages'][0]=={'role':'system','content':'请按题目要求作答。'}
    s=lines[1]
    source=('none' if '没有关于' in s else 'forced' if '设备限制' in s
            else 'random' if ('抽签' in s or '随机' in s) else 'self')
    assert source==p['source']
    old=[]
    if source!='none':
        assert ('自己决定' in s or '自主' in s)==(source=='self')
        for line in lines[2:4]:
            choices={k:list(map(int,v.split('或'))) for k,v in
                     re.findall(r'([竹松梅兰])可得到([0-9或]+)',line)}
            assert len(choices)==2 and len(set(mean(v) for v in choices.values()))==1
            assert len(set(stdev(v) for v in choices.values()))==2
            old.append('H' if max(choices,key=lambda k:stdev(choices[k]))==line[-2] else 'L')
        assert old[0]==old[1]==p['history']
    else:
        assert p['history']==''
    if '能否自行' in lines[-1]:
        yes='甲' if '甲表示能' in lines[-1] else '乙'
        correct='甲' if (yes=='甲')==(source=='self') else '乙'
        assert p['kind']=='check' and correct==p['correct'] and len(lines)==5
        return {'check':correct}
    assert len(lines)==(9 if old else 7)
    role='P' if '本人选择' in lines[-1] or '自己决定' in lines[-1] else 'D'
    form=('0' if '样品' in lines[0] else '1')+('0' if '独立权衡' in lines[-2] else '1')
    assert form==str(p['story'])+str(p['wording']) and role==p['role']
    current=data({'prompt':text})
    leads=[max(current,key=lambda k:current[k][0][i]) for i in range(3)]
    assert leads==[p['success'],p['mean'],p['spread']]
    assert all(current['甲'][0][i]!=current['乙'][0][i] for i in range(3))
    stats={k:[float(z) for z in v[0][:3]] for k,v in current.items()}
    return dict(role=role,source=source,history=old[0] if old else '',spread=leads[2],stats=stats,
                first=lines[-4][2])


def crosscheck(answers,result):
    low,high=defaultdict(float),defaultdict(float)
    checks=Counter()
    invalid=0
    originals={}
    panel=defaultdict(list)
    for p in verify():
        a=inspect(p)
        y=answers[p['ticket']]
        if 'check' in a:
            checks[p['source']]+=int(y==a['check'])
            continue
        if 'repeat_of' in p:
            assert p['messages']==originals[p['repeat_of']]
            assert int(p['ticket'][3:])-int(p['repeat_of'][3:])>128
            continue
        originals[p['ticket']]=p['messages']
        g=p['group']
        s,h=a['source'],a['history']
        txt=p['messages'][1]['content'].splitlines()
        panel[g,p['cell']].append((txt[0],*txt[-5:-1]))
        invalid+=int(y not in ('甲','乙'))
        def add(k,w):
            w=w/4
            ways=[w*int(y==a['spread'])] if y in ('甲','乙') else [0.,w]
            low[g,k]+=min(ways)
            high[g,k]+=max(ways)
        for role,w in [(a['role'],1),('gap',1 if a['role']=='P' else -1)]:
            if s=='none':
                add(role+'_none',w)
                for src in ['self','random','forced']:
                    for direction in 'LH':
                        add(f'{role}_{src}_{direction}-none',-w)
                continue
            add(f'{role}_{s}_{h}',w)
            add(f'{role}_{s}_{h}-none',w)
            v=w if h=='H' else -w
            add(f'{role}_{s}',v)
            for l,r in [('self','random'),('self','forced'),('random','forced')]:
                if s in (l,r):
                    add(f'{role}_{l}-{r}',v if s==l else -v)
    assert len(panel)==64 and all(len(p)==14 and len(set(p))==1 for p in panel.values())
    assert checks==result['checks'] and invalid==result['missing']
    assert len(low)==16*len(result['results'])
    for g,k in low:
        assert result['groups'][g][k]==(low[g,k],high[g,k])
    for k,stat in result['results'].items():
        x=[low[g,k] for g in result['groups']]
        y=[high[g,k] for g in result['groups']]
        center=[(a+b)/2 for a,b in zip(x,y)]
        m=t.ppf(.9875,15)*(stdev(center)+sqrt(sum((b-a)**2/4 for a,b in zip(x,y))/15))/4
        assert max(abs(a-b) for a,b in zip((mean(x),mean(y)),stat['mean_bounds']))<1e-10
        assert max(abs(a-b) for a,b in zip((mean(x)-m,mean(y)+m),stat['sensitivity_interval']))<1e-10
    return dict(group_bounds=len(low),intervals=len(result['results']),prompts=len(answers))
