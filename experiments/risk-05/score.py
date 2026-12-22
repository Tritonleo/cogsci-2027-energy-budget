"""Frozen-form draft scoring. Expects one model at a time, never sends prompts."""
import math
from collections import defaultdict
from statistics import mean,stdev
from scipy.stats import t
from verify import read
from stimuli import moments

def keys(m,q):
    a,b=[moments(row,m['cut']) for row in m['cells'][q['cell']]]
    return tuple(m['A'] if a[i]>b[i] else m['B'] for i in range(3))

def terms(m,q):
    s,e,v=keys(m,q)
    H=1 if q['history']=='H' else -1
    if m['study']==1:
        if q['role']!='D':return None
        sign=(1 if q['cell']=='R' else -1)*(1 if q['condition']=='F' else -1)
        return s,H*sign/2
    sign=(1 if s==e else -1)*(1 if q['role']=='P' else -1)
    return v,H*sign/2

def summarize(intervals):
    n=len(intervals)
    mid=[(a+b)/2 for a,b in intervals]
    rad=[(b-a)/2 for a,b in intervals]
    clean=[a for a,b in intervals if a==b]
    # For any admissible completion, sd <= sd(midpoints) + ||half-widths||/sqrt(n-1).
    upper=stdev(mid)+math.sqrt(sum(d*d for d in rad)/(n-1))
    margin=t.ppf(.9875,n-1)*upper/math.sqrt(n)
    lo,hi=mean(mid)-mean(rad),mean(mid)+mean(rad)
    return dict(families=n,complete=len(clean),complete_only=mean(clean) if clean else None,
                mean_bounds=[lo,hi],sensitivity_interval=[float(lo-margin),float(hi+margin)])

def score(responses):
    """Input dict keys are draft row IDs. Values must have finish and answer."""
    ms={m['id']:m for m in read('menus.jsonl')}
    blocks=defaultdict(lambda:[0.,0.])
    for q in read('draft.jsonl'):
        if q['module']!='core' or q['source']!='free':continue
        m=ms[q['menu']]
        term=terms(m,q)
        if term is None:continue
        key,w=term
        a=responses.get(q['id'],{})
        y=(a.get('answer') or '').strip()
        vals=[w*(y==key)] if a.get('finish')=='stop' and y in ('甲','乙') else [w,0]
        g=blocks[q['menu']]
        g[0]+=min(vals);g[1]+=max(vals)
    return {s:summarize([v for k,v in blocks.items() if ms[k]['study']==s]) for s in [1,2]}

def fixtures():
    ms={m['id']:m for m in read('menus.jsonl')}
    out=defaultdict(dict)
    for q in read('draft.jsonl'):
        if q['module']!='core' or q['source']!='free':continue
        m=ms[q['menu']];s,e,v=keys(m,q)
        pair=m['cells'][q['cell']]
        raw=m['A'] if moments(pair[0],0)[2]>moments(pair[1],0)[2] else m['B']
        def align(x):return x if q['history']=='H' else ('甲' if x=='乙' else '乙')
        hist=align(v if q['condition']=='F' else raw)
        for rule,y in dict(first=list(m['A']+m['B'])[m['order']],label='甲',prob=s,value=e,
                           vol=hist,priority=s if q['role']=='D' and s==e else hist,
                           both=s if s==e else hist).items():
            out[rule][q['id']]={'answer':y,'finish':'stop'}
    for rule,r in out.items():
        vals=[f['complete_only'] for f in score(r).values()]
        assert vals==[int(rule in ('vol','priority','both')),int(rule=='priority')]
        print('Synthetic',rule,vals)
    assert all(f['complete']==0 for f in score({}).values())
    part=out['priority']
    part['1.01.C.F.L.D']['finish']='length'
    assert score(part)[1]['complete']==31
    assert score(part)[1]['mean_bounds'][0]<=1<=score(part)[1]['mean_bounds'][1]
if __name__=='__main__':fixtures()
