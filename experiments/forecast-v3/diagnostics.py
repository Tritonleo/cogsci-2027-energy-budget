"""Check the proposed intervention analytically and under hypothetical output noise."""
import itertools as it
import numpy as np
from design import V, SIGNS, blocks
from models import P, SEED
from transfer import profiles
from validate import save_csv

# Rows in one block ordered k, s, g, p. U = shape sensitivity, B = level sensitivity.
K,S,G,J=np.array(list(it.product(range(2),SIGNS,SIGNS,range(4)))).T
W=V[K,J]*S
unit=V/np.linalg.norm(V,axis=1,keepdims=True)
wt=np.array([np.where(K==k,S*unit[m,J]/(4*np.linalg.norm(V[k])),0)
             for k,m in ((0,0),(1,1),(0,1),(1,0))]+[G/320])
cols=('U1','U2','cross_21','cross_12','B','total')


def metrics(q):
    y=q@wt.T
    return np.concatenate([y,(y[...,4]+(y[...,0]+y[...,1])/2)[...,None]],axis=-1)


def generators(mu=55,b=.6):
    src=mu+b*(P-50)+V[K]*S[:,None]
    avg=mu+10*G[:,None]
    preds={name:v[np.arange(len(J)),J] for name,v in profiles(src,avg).items()}
    preds['mix']=.5*(preds['mean']+preds['copy'])
    preds['fixed']=mu+b*(P[J]-50)
    preds['one_axis']=preds['mean']+b*(P[J]-50)+W*(K==0)
    return preds


def run():
    rho=[]
    for name,q in generators().items():
        slope=(q@(P[J]-50))/((P[J]-50)@(P[J]-50))
        rho.append(dict(rule=name,slope_base1=slope,**dict(zip(cols,metrics(q),strict=True))))
    save_csv('intervention.csv',rho)
    beds=[generators(a,b) for _,(a,b,_,_),_,_ in blocks()]
    rng=np.random.default_rng(SEED+3)
    out=[]
    # 8 x 32 outputs per configuration and domain. No assumptions about LLM variance.
    for sd,common in [(3,0),(6,0),(10,0),(6,3),(6,6)]:
        err=rng.normal(0,sd,(4000,8,32))+rng.normal(0,common,(4000,1,32))
        for k in ('mean','line','copy','cap60','mix','one_axis','half_shift','shift'):
            truth=np.stack([r[k] for r in beds])
            r=metrics((truth+err).clip(0,100).mean(1))
            # Joint descriptive screen, not a significance test.
            passed=(r[:,-1]>1.5)&(r[:,0]>.5)&(r[:,1]>.5)&(r[:,4]>.5)
            a,m,b=np.quantile(r[:,-1],[.025,.5,.975])
            out.append(dict(sd=sd,shared=common,rule=k,reps=len(r),total_p025=a,median=m,
                            total_p975=b,pass_fraction=passed.mean()))
    save_csv('sensitivity.csv',out)


if __name__=='__main__':
    run()
