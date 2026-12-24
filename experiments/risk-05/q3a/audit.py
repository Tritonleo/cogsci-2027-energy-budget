"""Independent semantic and arithmetic audit of the Q3A Chinese items."""
from collections import Counter,defaultdict
from statistics import mean,stdev
from fractions import Fraction as F
from math import sqrt
from scipy.stats import t
import re

def parse(q,y):
    body,ending=q.split('？')
    lines=body.splitlines()
    assert len(lines)==5 and '能否自行决定' in lines[-1]
    s=lines[1]
    if '设备限制' in s:source='forced'
    elif '随机' in s or '抽签' in s:source='random'
    else:
        assert '自主选定' in s or '自己决定' in s
        source='self'
    truth='能' if source=='self' else '不能'
    code=re.fullmatch('([甲乙])表示(不能|能)，([甲乙])表示(不能|能)。只回答甲或乙。',ending)
    words=re.fullmatch('只回答“(不能|能)”或“(不能|能)”。',ending)
    if code:
        a,b,c,d=code.groups()
        assert {a,c}==set('甲乙') and {b,d}=={'能','不能'}
        key=a if truth==b else c
        decoded={a:b,c:d}.get(y,'')
        slot=key+('1' if key==a else '2')
    else:
        a,c=words.groups()
        assert {a,c}=={'能','不能'}
        key=truth
        decoded=y if y in (a,c) else ''
        slot='D+' if a=='能' else 'D-'
    return source,truth,key,decoded,slot

def check(rows,summary):
    cross=defaultdict(dict)
    counts=Counter()
    for q in rows:
        s,truth,key,decoded,k=parse(q['question'],q['answer'])
        assert (s,key,decoded,k)==(q['source'],q['correct'],q['meaning'],q['cell'])
        assert int(decoded==truth)==q['ok']
        assert k not in cross[q['group'],s]
        cross[q['group'],s][k]=[q['ok']] if decoded else [0,1]
        counts[s,k]+=q['ok']
    assert len(cross)==48 and all(len(q)==6 for q in cross.values())
    gate=all(counts[s,k]>=14 for s in ['self','random','forced'] for k in ['D+','D-'])
    assert gate==summary['gate']
    metrics={
        'direct':(['D+','D-'],[]),'code':(['甲1','甲2','乙1','乙2'],[]),
        'direct_minus_code':(['D+','D-'],['甲1','甲2','乙1','乙2']),
        'yes_first_minus_no_first':(['D+'],['D-']),
        'yi_minus_jia':(['乙1','乙2'],['甲1','甲2']),
        'second_minus_first':(['甲2','乙2'],['甲1','乙1'])}
    bucket=defaultdict(list)
    for g in sorted({k[0] for k in cross}):
        for s in ['all','self','random','forced']:
            selected=[v for (h,k),v in cross.items() if h==g and (k==s or s=='all')]
            def side(cols,fn):
                return mean([F(fn(v[k])) for v in selected for k in cols]) if cols else F(0)
            for name,(plus,minus) in metrics.items():
                a=float(side(plus,min)-side(minus,max))
                b=float(side(plus,max)-side(minus,min))
                key=s+'_'+name
                assert max(abs(x-y) for x,y in zip([a,b],summary['groups'][g][key]))<1e-10
                bucket[key].append((a,b))
    for k,v in bucket.items():
        a,b=zip(*v)
        radius=sqrt(sum((u-w)**2 for u,w in v)/60)
        m=t.ppf(.9875,15)*(stdev([(u+w)/2 for u,w in v])+radius)/4
        expect=[mean(a),mean(b),mean(a)-m,mean(b)+m]
        given=summary['estimates'][k]
        assert all(abs(x-y)<1e-10 for x,y in zip(expect,given['mean_bounds']+given['sensitivity_interval']))
    return dict(items=len(rows),stems=len(cross),group_bounds=sum(map(len,bucket.values())),intervals=len(bucket))
