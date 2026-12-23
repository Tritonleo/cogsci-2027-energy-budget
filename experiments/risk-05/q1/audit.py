"""Recheck the Q1 scoring directly from the displayed Chinese and final letters."""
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
    assert len(lines)==9
    assert p['messages'][0]=={'role':'system','content':'请按题目要求作答。'}
    assert all(x not in text for x in ['系统随机','方差','期望值'])
    role='P' if '本人选择' in lines[-1] or '自己决定' in lines[-1] else 'D'
    form=('0' if '样品' in lines[0] else '1')+('0' if '独立权衡' in lines[-2] else '1')
    old=[]
    for line in lines[2:4]:
        choices={k:list(map(int,s.split('或'))) for k,s in
                 re.findall(r'([竹松梅兰])可得到([0-9或]+)',line)}
        assert len(choices)==2 and len(set(mean(v) for v in choices.values()))==1
        old.append('H' if max(choices,key=lambda k:stdev(choices[k]))==line[-2] else 'L')
    assert old[0]==old[1]==p['history'] and role==p['role']
    assert form==str(p['story'])+str(p['wording'])
    current=data({'prompt':text})
    leads=[max(current,key=lambda k:current[k][0][i]) for i in range(3)]
    assert leads==[p['success'],p['mean'],p['spread']]
    assert all(current['甲'][0][i]!=current['乙'][0][i] for i in range(3))
    matched=leads[2] if old[0]=='H' else ('乙' if leads[2]=='甲' else '甲')
    stats={k:[float(z) for z in v[0][:3]] for k,v in current.items()}
    return form,role,matched,leads,stats


def bound(vec):
    lows,highs=zip(*vec)
    center=[(a+b)/2 for a,b in vec]
    half=[(b-a)/2 for a,b in vec]
    m=t.ppf(.9875,15)*(stdev(center)+sqrt(sum(x*x for x in half)/15))/4
    return (mean(lows),mean(highs)), (mean(lows)-m,mean(highs)+m)


def crosscheck(answers,result):
    low=defaultdict(float)
    high=defaultdict(float)
    forms=['00','01','10','11']
    groups=set()
    for p in verify():
        form,role,matched,(s,e,v),_=inspect(p)
        g=p['group']
        groups.add(g)
        y=answers[p['ticket']]
        def add(f,k,target,weight):
            values=[weight*int(y==target)] if y in ('甲','乙') else [0.,weight]
            low[g,f,k]+=min(values)
            high[g,f,k]+=max(values)
        label='conflict' if matched!=e else 'aligned'
        add(form,role+'_'+label,e,.25)
        add(form,'D_minus_P_'+label,e,.25 if role=='D' else -.25)
        add(form,role+'_mean',e,.125)
        name='same' if s==e else 'split'
        sign=1 if matched==v else -1
        w=sign if role=='P' else -sign
        add(form,role+'_W_'+name,v,sign*.5)
        add(form,role+'_W',v,sign*.25)
        add(form,'gap_'+name,v,w*.5)
        add(form,'W_gap',v,w*.25)
        weight=w*.5 if name=='same' else -w*.5
        add(form,'T2',v,weight)
        add('interaction','T2',v,weight if form in ('00','11') else -weight)
        add('wording','T2',v,weight*.5 if form[1]=='0' else -weight*.5)
        add('sample_diff' if form[0]=='0' else 'warehouse_diff','T2',v,
            weight if form[1]=='0' else -weight)
        add('overall','T2',v,weight*.25)
    assert len(groups)==16
    counts=Counter()
    for (g,f,k),a in low.items():
        assert result['groups'][g][f][k]==(a,high[g,f,k])
        counts[f,k]+=1
    for (f,k),count in counts.items():
        assert count==16
        bounds,interval=bound([(low[g,f,k],high[g,f,k]) for g in sorted(groups)])
        checks=result['intervals'][f][k]
        assert all(abs(a-b)<1e-10 for a,b in zip(bounds,checks['mean_bounds']))
        assert all(abs(a-b)<1e-10 for a,b in zip(interval,checks['sensitivity_interval']))
    return {'group_bounds':len(low),'intervals':len(counts),'prompts':len(answers)}
