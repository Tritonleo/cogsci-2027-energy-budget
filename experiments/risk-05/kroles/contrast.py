"""Post hoc offline example. Does not call any API."""
from pathlib import Path
import sys,json
from fractions import Fraction as F
def calc(p):
    assert sum(p)==100 and min(p)>0
    mu=sum(F(q*y,100) for q,y in zip(p,range(0,201,50)))
    var=sum(F(q,100)*(y-mu)**2 for q,y in zip(p,range(0,201,50)))
    return dict(percent=p,completion=100-p[0],mean=float(mu),variance=float(var),conditional=round(float(mu*100/(100-p[0])),6))
def run(p):
    a,b,c=[calc(q) for q in ([20,26,6,10,38],[26,8,24,4,38],[30,10,10,30,20])]
    for k in ('mean','variance'):assert a[k]==b[k]>c[k]
    assert a['completion']>b['completion']>c['completion'] and a['conditional']<c['conditional']<b['conditional']
    for x in (a,b):
        gaps=[sum(x['percent'][:i])-sum(c['percent'][:i]) for i in range(1,5)]
        assert min(gaps)<0<max(gaps)
    with (p/'counterexample.json').open('x') as f:
        json.dump(dict(paid_requests=0,outcomes=[0,50,100,150,200],A1=a,A2=b,B=c),f,indent=2)
        f.write('\n')
    print(a,b,c)
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[3]/'reports/risk-05-kroles/extension')
