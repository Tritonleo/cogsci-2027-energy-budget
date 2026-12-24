"""Dry design only. Construct 16 equal-mean triples, with no trial or model input."""
from fractions import Fraction as F
from itertools import product
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
import csv
import sys


def moments(p):
    assert len(p)==5 and sum(p)==100 and min(p)>=5
    mass=[(40*i,F(v,100)) for i,v in enumerate(p)]
    avg=sum(x*t for x,t in mass)
    var=sum((x-avg)**2*t for x,t in mass)
    down=sum(min(0,x-avg)**2*t for x,t in mass)
    success=avg/(1-mass[0][1])
    return avg,var,down,success


def candidates(delta):
    for z,p,q,s,t in product(range(5,21,5), range(5,66,5), range(5,86,5), [5,10,15], [20,30]):
        r = 100-z-p-q-s
        # C,R are two versions of the same option. B remains fixed.
        c = (z,p,q,r,s)
        rev = (z,p+t,q-2*t,r+t,s)
        b = (z+delta,p-3*delta+t//2,q+3*delta-t,r-delta+t//2,s)
        if min(*c,*rev,*b)<5:
            continue
        a,h,k=map(moments,(c,rev,b))
        assert a[0]==h[0]==k[0] and a[1]<k[1]<h[1] and 2*k[1]==a[1]+h[1]
        assert c[0]==rev[0]<b[0] and a[3]==h[3]<k[3]
        if min(sqrt(k[1])-sqrt(a[1]),sqrt(h[1])-sqrt(k[1]))>=3.5:
            yield (c,rev,b)


def design():
    # Balance failure gap and direction of downside risk where possible.
    chosen=[]
    for d in (5,10):
        pool=list(candidates(d))
        count=defaultdict(Counter)
        def factors(x):
            c,r,b=x
            return [c[0],c[-1],moments(c)[0],r[1]-c[1],
                    (moments(r)[2]>moments(b)[2]),r[2]>b[2]]
        for _ in range(8):
            candidate=min(pool,key=lambda x:(sum(count[i][v] for i,v in enumerate(factors(x))),x))
            chosen.append(candidate)
            pool.remove(candidate)
            for i,v in enumerate(factors(candidate)):
                count[i][v]+=1
    assert len(set(chosen))==len(chosen)==16
    for idx,tri in enumerate(chosen,1):
        for name,p in zip(('A_C','A_R','B'),tri):
            a,v,down,success=moments(p)
            yield dict(group=idx,variant=name,**{f'p{40*i}_pct':q for i,q in enumerate(p)},
                       mean=float(a),variance=float(v),sd=round(sqrt(v),3),
                       downside=float(down),positive_mean=round(float(success),3))


if __name__=='__main__':
    rows=list(design())
    with Path(sys.argv[1]).open('x',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
