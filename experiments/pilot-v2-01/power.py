"""Prospective sensitivity only. No pilot outcomes used or read.

The exact percentile bootstrap for signed integer cluster sums is obtained by
raising the empirical probability generating function to the sample size.
For study 1 multiply the two polynomials for equal-sized strata. All assumptions
here describe synthetic scenarios, not estimates of how real models behave.
"""
import csv
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'reports'/'pilot-v2-01'
SEED=2026121601
REPS=10000


def paired(rng,shape,gap,discordance,rho):
    # Difference in paired binary outcomes (+1, 0, -1); copied order with prob rho.
    assert abs(gap)<=discordance
    u=rng.random((*shape,2))
    d=(u<((discordance+gap)/2)).astype('i1')-(u>=1-(discordance-gap)/2).astype('i1')
    copy=rng.random(shape)<rho
    return d[...,0]+np.where(copy,d[...,0],d[...,1])


def bootstrap_reject(d,maximum,strata=1):
    reps,n=d.shape
    size=1<<(2*n*maximum).bit_length()
    poly=1
    for group in np.split(d,strata,axis=1):
        h=np.stack([(group==k).mean(axis=1) for k in range(-maximum,maximum+1)],axis=1)
        poly=poly*np.fft.rfft(h,n=size,axis=1)**group.shape[1]
    pmf=np.fft.irfft(poly,n=size,axis=1)
    mid=n*maximum
    # A two-sided 97.5% interval must strictly exclude zero.
    return (pmf[:,:mid+1].sum(axis=1)<.0125-1e-12)|(pmf[:,mid:].sum(axis=1)<.0125-1e-12)


def main():
    rng=np.random.default_rng(SEED)
    grid=[]
    for task,n in [('strategy',24),('frame',48),('strategy',192),('strategy',384)]:
        for q in (.2,.4):
            for rho in (.5,1.):
                for gap in ((0,.05,.10,.15) if n<100 else (0,.10,.15)):
                    hits=0
                    for start in range(0,REPS,500):
                        shape=(500,n)
                        if task=='strategy':
                            d=paired(rng,shape,gap,q,rho)
                            reject=bootstrap_reject(d,2,2)
                        else:
                            # Independent gain/loss differences. The frame contrast changes by gap.
                            d=paired(rng,shape,gap/2,q,rho)-paired(rng,shape,-gap/2,q,rho)
                            reject=bootstrap_reject(d,4)
                        hits+=int(reject.sum())
                    grid.append([task,n,q,rho,int(gap*100),REPS,hits,round(hits/REPS,4)])
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'power.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['task','clusters','discordance','order_correlation','true_gap_pp','simulations','excluded_zero','fraction'])
        w.writerows(grid)


if __name__=='__main__':
    main()
