"""Supplementary sensitivity: how often is a discrete boundary identifiable?
This does not choose the main P1 sample size. The fixed design has 12 strata per
grid point. Conditional resampling probabilities are integrated exactly within
strata by probability generating functions rather than a second Monte Carlo loop.
"""
import numpy as np
from design import ROOT,D
from check import emit_csv

def bootstrap_above(counts,r):
    """Pr(resampled rate > 0.5) after within-variant resampling, shape (...,12)."""
    n=12*r
    assert counts.shape[-1]==12
    hist=np.stack([(counts==j).sum(axis=-1) for j in range(r+1)],axis=-1)
    keys,reverse=np.unique(hist.reshape(-1,r+1),axis=0,return_inverse=True)
    # The generating polynomial of a stratum with x original successes is
    # ((1-x/r)+x/r*z)**r. Only identical histograms need the same convolution.
    z=np.exp(-2j*np.pi*np.arange(n//2+1)/(n+1))
    spec=np.ones((len(keys),len(z)),dtype=complex)
    for j in range(1,r+1):
        unit=1-j/r+(j/r)*z
        powers=unit[None,:]**(r*np.arange(13)[:,None])
        spec*=powers[keys[:,j]]
    pmf=np.fft.irfft(spec,n=n+1,axis=-1)
    assert pmf.min()>-1e-9 and np.max(abs(pmf.sum(axis=1)-1))<1e-9
    above=pmf[:,n//2+1:].sum(axis=1)
    return np.clip(above[reverse].reshape(counts.shape[:-1]),0,1)

def crossing_mass(p):
    """Unconditional mass of each unique upward split, excluding no crossing."""
    left=np.cumprod(1-p,axis=-1)[...,:-1]
    right=np.cumprod(p[...,::-1],axis=-1)[...,::-1][...,1:]
    return left*right

def limits(mass,values,q):
    idx=np.argsort(values)
    cdf=mass[:,idx].cumsum(axis=1)
    return values[idx[np.argmax(cdf>=q,axis=1)]]

def scenario(grid,c,n,contrast,shift,seed,simulations):
    # Ideal abrupt step with common plateau probabilities for all strata.
    rng=np.random.default_rng(seed)
    expected=np.array([0,-c if shift else 0])[:,None]
    p=.5+np.where(grid[None,:]>expected,1.,-1.)*contrast/2
    counts=rng.binomial(n//12,p[...,None],size=(simulations,2,len(grid),12))
    raw=crossing_mass((counts.sum(axis=-1)>n//2).astype(float))
    loc=(raw.sum(axis=-1)==1).all(axis=1)
    above=bootstrap_above(counts,n//12)
    m=crossing_mass(above)
    joint=(m[:,1,:,None]*m[:,0,None,:]).reshape(simulations,-1)
    prob=joint.sum(axis=1)
    ready=loc & (prob>=.95)
    conditional=joint/np.maximum(prob[:,None],1e-20)
    low=(grid[:-1,None]-grid[None,1:]).ravel()
    high=(grid[1:,None]-grid[None,:-1]).ravel()
    L=limits(conditional,low,.025)
    U=limits(conditional,high,.975)
    aligned=ready & (L>=-c-2.5) & (U<=-c+2.5) & (U<0)
    zero=ready & (L>=-2.5) & (U<=2.5) & (L>-c)
    return dict(n=n,contrast=contrast,true_displacement=(-c if shift else 0),reps=simulations,
                both_located=loc.mean(),eligible=ready.mean(),
                close_to_minus_c=aligned.mean(),close_to_zero=zero.mean(),
                correct_classification=(aligned if shift else zero).mean())

def main():
    out=ROOT/'reports/power-v1.3'
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for pair in D['pairs']:
        for n in [36,48,72]:
            for step in [.2,.3,.4,.6,1.]:
                for shift in [True,False]:
                    spec=scenario(np.array(pair['s']),pair['cost'],n,step,shift,
                                  [20261218,n,int(step*100),int(shift),pair['sigma']],5000)
                    rows.append(dict(sigma=pair['sigma'],c=pair['cost'],**spec))
    emit_csv(out/'boundary_sensitivity.csv',rows)
    print('Boundary sensitivity:',len(rows),'scenarios',sum(x['reps'] for x in rows),'datasets')

if __name__=='__main__':
    main()
