"""Offline scorer. No provider requests. Never counts repeats as primary responses."""
from protocol import *
from itertools import product
import csv,score
from collections import defaultdict
from statistics import mean
def assess(path):
    plan=e.schedule(1)
    run,ans=e.verified_responses(path,plan)
    assert len(ans)==N
    result=e.analyze(plan,ans)
    via_menus=score.score({q['id']:ans[t] for t,q in plan.items()})[1]
    assert all(result['D'][k]==v for k,v in via_menus.items())
    grouped=defaultdict(dict)
    for t,q in plan.items():
        if q['module']!='core':continue
        y=e.classify(ans[t])
        s=e.predict(q)['success']
        grouped[q['menu'],q['role'],q['source']][q['condition']+q['history']+q['cell']]=int(y==s) if y in ('甲','乙') else None
    assert len(grouped)==128
    desc={}
    for r,s in product('DP',['free','random']):
        xs=[v for (g,role,src),v in grouped.items() if (r,s)==(role,src)]
        assert len(xs)==32
        for f,v in product('FM','CR'):
            a,b=f+'L'+v,f+'H'+v
            ds=[(x[a],x[b]) for x in xs]
            counts=Counter('incomplete' if None in z else str(z[0])+str(z[1]) for z in ds)
            bounds=[sum((u if u is not None else k)-(w if w is not None else 1-k) for u,w in ds)/32 for k in (0,1)]
            desc['_'.join([s,r,f,v])]=dict(transitions=dict(counts),L=[sum(x[a]==1 for x in xs),sum(x[a]!=None for x in xs)],
                H=[sum(x[b]==1 for x in xs),sum(x[b]!=None for x in xs)],LminusH=bounds)
    def diff(a,b):return [a[0]-b[1],a[1]-b[0]]
    def B(r,s,f):
        x,y=[desc['_'.join([s,r,f,v])]['LminusH'] for v in 'CR']
        return [i/2 for i in diff(x,y)]
    for r in 'DP':
        assert diff(B(r,'free','F'),B(r,'free','M'))==result[r]['mean_bounds']
        assert diff(B(r,'free','F'),B(r,'random','F'))==result['source'][r]['A']['mean_bounds']
    return dict(frozen=result,completion=desc,model=run[0])
if __name__=='__main__':
    for path in map(Path,sys.argv[1:]):
        z=assess(path)
        name=z['model']
        x=z['frozen']
        if name in ('DS','Q'):
            old=json.loads((path.parent/(name+'-summary.json')).read_text())['frozen']
            assert json.loads(json.dumps(x))==old
        print(name,'T1',x['D']['mean_bounds'],'A',x['source']['D']['A']['mean_bounds'])
        print(name,'C and R',[z['completion']['free_D_F_'+s]['LminusH'] for s in 'CR'])
