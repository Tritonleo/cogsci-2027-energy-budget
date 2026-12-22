"""E1 cross-check using menu arithmetic and exact matched rows. Post hoc comparisons only."""
from collections import defaultdict,Counter
from itertools import product
from statistics import mean
import json
import collect_e1 as c
from analyze_e1 import OUT,write,FX
from score import summarize
def check(k):
    qs=[q for q in c.read(c.BASE/'draft.jsonl') if q['menu'].startswith('1.')]
    ms={m['id']:m for m in c.read(c.BASE/'menus.jsonl') if m['study']==1}
    a={r['ticket']:r for r in c.read(c.RAW/f'{k}-answers.jsonl')}
    published=json.loads((OUT/f'{k}-summary.json').read_text())
    labels={};costs=defaultdict(list);alt=Counter();seen=set()
    for i,q in enumerate(qs,1):
        t=f'E1-{i:04d}';r=a[t];usage=r['usage']
        p,o=usage['prompt_tokens'],usage['completion_tokens']
        costs[q['module']].append((p+4*o)/1e6 if k=='DS' else (p*.03+o*.13)*float(FX)/1e6)
        if q['module']!='core' or q['role']!='D':continue
        mid=q['menu'];m=ms[mid];v=q['cell'];cut=m['cut']
        opts=dict(zip((m['A'],m['B']),m['cells'][v]))
        success=lambda option:sum(p for p,x in opts[option] if x>=cut)
        ev=lambda option:sum(p*x for p,x in opts[option] if x>=cut)
        var=lambda option:100*sum(p*x*x for p,x in opts[option])-sum(p*x for p,x in opts[option])**2
        best=max(opts,key=success);rich=max(opts,key=ev)
        if (mid,v) not in seen:
            seen.add((mid,v));assert rich!=best
            alt['larger_raw_variance']+=int(var(rich)>var(best))
            alt['smaller_raw_minimum']+=int(opts[rich][0][1]<opts[best][0][1])
            alt['larger_conditional_mean']+=int(ev(rich)*success(best)>ev(best)*success(rich))
        y=r['answer'].strip()
        val=int(y==best) if r['finish']=='stop' and y in ('甲','乙') else None
        labels[mid,q['source'],q['condition'],q['history'],v]=val
    def bounds(a,b,f):
        delta=[]
        for h in 'LH':
            x,y=(labels[a,b,f,h,v] for v in 'CR')
            delta.append([(i-j)*(1 if h=='L' else -1) for i in ([x] if x!=None else [0,1]) for j in ([y] if y!=None else [0,1])])
        return [sum(z)/2 for z in product(*delta)]
    def dif(u,v):
        z=[x-y for x,y in product(u,v)]
        return min(z),max(z)
    t1=[dif(bounds(m,'free','F'),bounds(m,'free','M')) for m in sorted(ms)]
    A=[dif(bounds(m,'free','F'),bounds(m,'random','F')) for m in sorted(ms)]
    for z,x in [(t1,published['frozen']['D']),(A,published['frozen']['source']['D']['A'])]:
        for key,val in summarize(z).items():assert x[key]==val
    projections={key:mean(costs[key])*n for key,n in [('core',2560),('check',128),('repeat',320)]}
    return t1,A,dict(alternatives_out_of_64=alt,projected_E2_CNY=projections,projected_sum=sum(projections.values()))
if __name__=='__main__':
    ds,dsa,d=check('DS');q,qa,u=check('Q')
    delta=lambda x,y:summarize([(a-e,b-f) for (a,b),(f,e) in zip(x,y)])
    write(OUT/'crosscheck.json',dict(DS=d,Q=u,exploratory_T1_DS_minus_Q=delta(ds,q),exploratory_A_DS_minus_Q=delta(dsa,qa)))
