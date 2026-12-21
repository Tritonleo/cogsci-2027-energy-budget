"""Hold out entire participants AND amount families. No model calls or pilot replies."""
import csv
import sys
from pathlib import Path
import numpy as np
from models import AMOUNTS, P, SEED, SIG, OUT, participants, signature, designs, predict

def save_csv(name, rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as fp:
        wr=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        wr.writeheader()
        for row in rows:
            wr.writerow({k:round(float(v),7) if isinstance(v,(np.floating,float)) else v for k,v in row.items()})


def split_people(y, repetitions=2000):
    rng=np.random.default_rng(SEED)
    indices=np.array([rng.permutation(len(y)) for _ in range(repetitions)])
    weights=np.zeros(indices.shape)
    np.put_along_axis(weights,indices[:,:13],1.,axis=1)
    flat=y.reshape(len(y),-1)
    halves=np.stack([weights@flat/13,(1-weights)@flat/14],axis=1)
    return halves.reshape(repetitions,2,len(AMOUNTS),8)


def folds(ids):
    # All adjacent amounts travel together. No leakage even with partial families.
    family=(np.array(ids)+5)//10
    return [(group*10,family!=group,family==group) for group in np.unique(family)]


def crossvalidate(y):
    x=split_people(y)
    rules={**designs(),'copy_p':None}
    # Collapsed test means are NOT used as training data. Evaluate each exact cell.
    squares={k:[] for k in rules}
    absolute={k:[] for k in rules}
    details=[]
    for family,tr,te in folds(AMOUNTS):
        train=x[:,:,tr,:].mean(2)
        test=x[:,::-1,te,:]
        for name,M in rules.items():
            err=predict(train,M)[:,:,None,:]-test
            squares[name].append(np.mean(err**2,axis=(1,2,3)))
            absolute[name].append(np.mean(abs(err),axis=(1,2,3)))
            details.append(dict(held_amount_group=family,rule=name,
                                rmse=np.sqrt((err**2).mean()),mae=np.abs(err).mean()))
    save_csv('by_family.csv',details)
    loss={k:np.mean(v,axis=0) for k,v in squares.items()}
    rows=[]
    for k,v in loss.items():
        diff=np.sqrt(v)-np.sqrt(loss['M3'])
        q=np.quantile(diff,[.025,.5,.975])
        rows.append(dict(rule=k,rmse=np.sqrt(np.mean(v)),mae=np.mean(absolute[k]),
                         M3_lower_mse_splits=int((loss['M3']<v-1.e-9).sum()),
                         splits=len(v),minus_M3_rmse_p025=q[0],median=q[1],p975=q[2]))
    save_csv('scores.csv',rows)
    return rows


def human_summary(y):
    rng=np.random.default_rng(SEED)
    per=y.mean(1)
    boots=per[rng.integers(0,27,(10000,27))].mean(1)
    estimate=signature(per.mean(0))
    qs=np.quantile(signature(boots),[.025,.975],axis=0)
    save_csv('contrasts.csv',[dict(measure=k,pp=b,lower=l,upper=h)
                for k,b,l,h in zip(SIG,estimate,*qs,strict=True)])
    assert abs(estimate[6]-8.796296296)<1e-6
    raw=per.mean(0).reshape(8)
    rows=[]
    for name,m in [('observed',None),*designs().items(),('copy_p',None)]:
        values=raw if name=='observed' else predict(raw,m)
        rows.append(dict(rule=name,**dict(zip(SIG,signature(values.reshape(4,2)),strict=True))))
    save_csv('fitted.csv',rows)
    # Recheck the retired comparison task with aggregate public choices, not LLM answers.
    h=y.mean(0)
    check=[]
    for a in (60,80):
        for f,label in enumerate(('keep','loss')):
            for i,j in [(0,3),(1,2)]:
                rates=h[list(AMOUNTS).index(a),[i,j],f]
                check.append(dict(amount=a,frame=label,p_a=P[i],p_b=P[j],human_a=rates[0],
                                  human_b=rates[1],higher_p_wins=int(rates[1]>rates[0])))
    save_csv('shortcut.csv',check)
    assert sum(x['higher_p_wins'] for x in check)==8
    return raw


def select(z, amounts, rules):
    # z: simulation, amount, 8 cells. Re-fit every candidate in every fold.
    losses=np.zeros((len(z),len(rules)))
    for _,tr,te in folds(amounts):
        train=z[:,tr].mean(1)
        for i,M in enumerate(rules.values()):
            err=predict(train,M)[:,None,:]-z[:,te]
            losses[:,i]+=np.mean(err**2,axis=(1,2))
    return losses


def recovery(mu,reps=3000):
    rng=np.random.default_rng(SEED+1)
    mats=designs()
    refs={k:predict(mu,m) for k,m in mats.items()}
    # H3 can be expressed weakly. Scaling the whole curve includes the frame effect.
    refs['M3_quarter']=refs['M1']+.25*(refs['M3']-refs['M1'])
    amounts=AMOUNTS[~np.isin(AMOUNTS,[20,40])]
    rows=[]
    for ind,shared in [(3,0),(6,0),(10,0),(6,3)]:
        # Cell-level SD after averaging presentations. Shared nuisance is fixed per
        # p x frame across all amounts within a simulated experiment.
        eps=rng.normal(0,ind,(reps,len(amounts),8))+rng.normal(0,shared,(reps,1,8))
        for source in ('M1','M2','M3','M3_quarter','line_F','step_F','line_step_F','cap60_F'):
            z=(refs[source]+eps).clip(0,100)
            scores=select(z,amounts,mats)
            for menu,n in [('three',3),('expanded',len(mats))]:
                names=list(mats)[:n]
                obj=scores[:,:n]
                win=np.argmin(obj,axis=1)
                tied=((obj-obj.min(axis=1,keepdims=True))<1e-9).sum(1)>1
                rates={k:float(((win==i)&~tied).mean()) if i<n else '' for i,k in enumerate(mats)}
                rows.append(dict(independent_sd=ind,shared_sd=shared,generator=source,menu=menu,
                                 simulations=reps,**rates,tie=tied.mean()))
    save_csv('recovery.csv',rows)


def main(path):
    OUT.mkdir(exist_ok=True,parents=True)
    y=participants(path)
    mu=human_summary(y)
    for row in crossvalidate(y):
        print(row['rule'],round(row['rmse'],3),round(row['mae'],3),row['M3_lower_mse_splits'])
    recovery(mu)

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Validation requires assertions enabled')
    main(Path(sys.argv[1]))
