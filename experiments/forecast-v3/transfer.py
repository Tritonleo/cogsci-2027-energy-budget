"""Leave participants and amount families out, hide all four target-frame cells."""
import sys
import numpy as np
from models import P, AMOUNTS, OUT, SEED, participants
from validate import folds, split_people, save_csv


def profiles(src, avg):
    def project(x):
        z=x.astype(float)-np.mean(x)
        return avg+(src@z)[...,None]*z/(z@z)
    centered=src-src.mean(-1,keepdims=True)
    return {'mean':np.broadcast_to(avg,src.shape),'line':project(P),
            'shift':avg+centered,'copy':src,'half_shift':avg+.5*centered,
            'step':project(P>50),'cap60':project(np.minimum(P,60))}


def transfer(y):
    x=split_people(y).reshape(-1,2,12,4,2)
    results={}
    for family,tr,te in folds(AMOUNTS):
        train=x[:,:,tr].mean(2)
        for target,frame in enumerate(['keep','loss']):
            src=train[...,1-target]
            avg=train[...,target].mean(-1,keepdims=True)
            test=x[:,::-1,te][...,target]
            assert test.shape==(2000,2,3,4)
            for k,q in profiles(src,avg).items():
                err=q.clip(0,100)[:,:,None,:]-test
                results.setdefault(k,[]).append((family,frame,err))
    rows=[]
    for k,records in results.items():
        for f in ('both','keep','loss'):
            v=np.stack([e for _,fr,e in records if f in (fr,'both')])
            rows.append(dict(target=f,rule=k,rmse=np.sqrt(np.mean(v**2)),mae=np.mean(abs(v))))
    save_csv('transfer.csv',rows)
    person=y.mean(axis=1)
    rng=np.random.default_rng(SEED)
    b=person[rng.integers(0,27,(10000,27))].mean(1)
    def curve(x):
        z=x[...,1,:]-x[...,0,:]+x[...,2,:]-x[...,3,:]
        return np.stack([z[...,0],z[...,1],z[...,1]-z[...,0]],axis=-1)
    q=np.quantile(curve(b),[.025,.975],axis=0)
    save_csv('frame_curves.csv',[dict(contrast=k,pp=c,lower=l,upper=h)
            for k,c,l,h in zip(('C_keep','C_loss','C_loss_minus_keep'),curve(person.mean(0)),*q,strict=True)])
    # Exact unweighted 10-amount target, no real answers included in review prompts.
    hold=~np.isin(AMOUNTS,[20,40])
    save_csv('targets.csv',[dict(amount=a,p=p,frame=f,pp=t)
        for a,b in zip(AMOUNTS[hold],y.mean(0)[hold],strict=True)
        for p,row in zip(P,b,strict=True) for f,t in zip(('keep','loss'),row,strict=True)])


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    OUT.mkdir(exist_ok=True,parents=True)
    transfer(participants(sys.argv[1]))
