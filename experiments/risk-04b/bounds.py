"""Implement planned extreme-case analysis when an answer is missing.
Use the same fixed menu and version weights at all endpoints. Never score a missing response as Y.
"""
from score import *
import csv
from questions import OUT,storecsv
def endpoints(lo,hi):
    # Each metric, except C, is linear in the individual cell means.
    names=['GP','GD','Delta','C','K','M','Fgain','gap+6','gap-6']
    for r in 'PDF':
        for c in (['+6'] if r=='F' else ['+6','-6']):
            names += [r+y+c for y in ['B','A','G','pre']]
    n=lo.shape[0]
    t0=np.zeros((1,3,2,2,2))
    eye=np.eye(24).reshape(24,3,2,2,2)
    zero=stats(t0)
    unit=stats(eye)
    a=np.column_stack([unit[k]-zero[k][0] for k in names])
    L=lo.reshape(n,-1);U=hi.reshape(n,-1)
    assert np.isnan(L[:,20:]).all() and np.isfinite(L[:,:20]).all()
    L=np.nan_to_num(L);U=np.nan_to_num(U)
    s=L@a.clip(min=0)+U@a.clip(max=0)
    e=U@a.clip(min=0)+L@a.clip(max=0)
    ret={k:(s[:,j],e[:,j]) for j,k in enumerate(names)}
    x,y=ret['Dpre+6'];u,v=ret['Ppre+6']
    ret['C']=(x-np.maximum(v,.5),y-np.maximum(u,.5))
    return ret
def summarise(rows):
    L=tensor(rows,ITEMS,0)
    U=tensor(rows,ITEMS,1)
    rng=np.random.default_rng(2026122013)
    samples=np.column_stack([rng.integers(0,6,(10000,6)),rng.integers(6,12,(10000,6))])
    R=endpoints(L.mean(0,keepdims=True),U.mean(0,keepdims=True))
    boots=endpoints(L[samples].mean(1),U[samples].mean(1))
    assert np.allclose([q[0] for q in R['Delta']],interval(rows))
    records=[]
    for k,(lo,hi) in R.items():
        records.append(dict(metric=k,lower=round(lo[0],8),upper=round(hi[0],8),
            bootstrap_lower=round(float(np.percentile(boots[k][0],2.5)),8),
            bootstrap_upper=round(float(np.percentile(boots[k][1],97.5)),8)))
    return records
def subsections(rows):
    strata=[('all',rows,ITEMS)]
    for letter in 'LN':
        strata.append((letter,rows,[k for k in ITEMS if k.startswith(letter)]))
    for k in ITEMS:strata.append((k,rows,[k]))
    for part,vals in [('X','甲乙'),('first','XY'),('wording',(0,1))]:
        for val in vals:strata.append((part+'='+str(val),[r for r in rows if r[part]==val],ITEMS))
    for name,rr,items in strata:
        R=endpoints(*[tensor(rr,items,v).mean(0,keepdims=True) for v in (0,1)])
        for metric,(lo,hi) in R.items():
            yield dict(subgroup=name,metric=metric,lower=round(lo[0],8),upper=round(hi[0],8))
def cells(rows):
    for k,t in sorted(table(rows).items()):
        role,cost,when,z=k
        total=sum(t.values());valid=total-t['?']
        yield dict(role=role,cost_X=cost,when=when,z=z,n=total,valid=valid,missing=t['?'],low_spread_X=t['X'],
            high_spread_Y=t['Y'],tie=t['='],answer_A=t['甲'],answer_B=t['乙'],one=t['一'],two=t['二'],neither=t['无'])
def check_b():
    # Closed-form recovery and endpoint coverage under independent, asymmetrically missing cells.
    qs=load(BASE/'plan.jsonl')
    rng=np.random.default_rng(21)
    for q in qs:q['res']=rng.choice(list('XY'))
    v=stats(tensor(qs,ITEMS).mean(0,keepdims=True))
    for m in summarise(qs):assert abs(m['lower']-v[m['metric']][0])<1e-7 and m['lower']==m['upper']
    for q in qs:
        if rng.random()<.2:q['res']='?'
    for m in summarise(qs):assert m['lower']-1e-7<=v[m['metric']][0]<=m['upper']+1e-7
def write(rows):
    OUT.mkdir(exist_ok=True,parents=True)
    storecsv('effects.csv',summarise(rows));storecsv('strata.csv',list(subsections(rows)))
    storecsv('cells.csv',list(cells(rows)))
    (OUT/'checks.json').write_text(json.dumps(dict(profile=compute(rows),old=bridge(rows)),ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    check_b()
    if (FOLDER/'end.json').exists():write(get())
