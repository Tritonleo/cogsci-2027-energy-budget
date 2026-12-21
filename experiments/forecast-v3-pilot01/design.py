"""Synthetic questions only. No client, credentials, or recorded outcomes."""
from pathlib import Path
import json
import random
from itertools import product

BASE=Path(__file__).resolve().parent
X=[20,35,65,80]
SYSTEM='Follow the instructions in the question.'
DOMAIN=('risk','number')
EFFORT=('low','high')
END='Return a single integer between 0 and 100, without the percent sign or any explanation.'
# block, source, target, amount, query x, target mean, deviation pattern
CASES={'A':('K','L',120,35,64,[-7,7,7,-7]),'B':('L','K',160,65,42,[3,-6,6,-3])}
BASIS=[34,43,61,70]
# The sign only specifies source data. Requests contain no case names or sign.
TASKS=[('F1','A',1,'forecast'),('F2','A',-1,'forecast'),
       ('F3','B',1,'forecast'),('F4','B',-1,'forecast'),
       ('R1','A',-1,'lookup'),('R2','B',1,'average'),
       ('C1','A',1,'adjust'),('C2','B',-1,'adjust')]


def build(name,block,sign,task,domain):
    old,new,stake,x,avg,delta=CASES[block]
    vals=[a+sign*d for a,d in zip(BASIS,delta)]
    assert sum(vals)==208 and sum(v*(z-50) for z,v in zip(X,vals))==1350
    keep=stake*x//100
    assert keep*100==stake*x
    show=keep if new=='K' else stake-keep
    if domain=='risk':
        intro=('In a fictional study each person picks a sure option or a gamble. The gamble keeps the entire stake '
               'with probability x% and keeps nothing otherwise. The sure option keeps x% of the stake. '
               'K describes how many points are kept for sure. L describes how many points are lost for sure. '
               'The percentage of people who pick the gamble is y.')
        detail=(f'The stake is {stake} points. The sure option is described as '
                f'{"keeping" if new=="K" else "losing"} {show} points.')
    else:
        intro=('In a fictional dataset each record has two formats and a percentage output. Each quantity is '
               'split into a first part of x% of the total and a second part containing the rest. '
               'K describes the size of the first part. L describes the size of the second part. '
               'The percentage output for each record is y.')
        detail=(f'The total is {stake} units. The entry is described as having {show} units in the '
                f'{"first" if new=="K" else "second"} part.')
    table=[f'For format {old} the four observations are']+[f'x = {p}%, y = {v}%.' for p,v in zip(X,vals)]
    nextmean=f'For format {new}, the mean of y over these four x values is {avg}%, with equal weights.'
    q={'forecast':f'What is your best estimate of y for format {new} at x = {x}%?',
       'lookup':f'What is the listed y for format {old} at x = {x}%?',
       'average':f'What is the stated mean of y for format {new}?',
       'adjust':f'At x = {x}%, start with the listed y for {old}. Subtract the mean y for {old} and add the mean y for {new}. What number do you get?'}[task]
    prompt='\n'.join([intro,*table,nextmean,detail,q,END])
    k=X.index(x)
    pair=vals[k]+avg-52
    key={'forecast':None,'lookup':vals[k],'average':avg,'adjust':pair}[task]
    return dict(id=name+'-'+domain,task=task,domain=domain,case=block,system=SYSTEM,prompt=prompt,
                old=old,new=new,amount=stake,x=x,values=vals,copy=vals[k],mean=avg,
                linear=BASIS[k]+avg-52,shift=pair,key=key)


def bank():
    return [build(*t,d) for t,d in product(TASKS,DOMAIN)]


def schedule():
    rng=random.Random(2026121601)
    groups=[]
    for eff,dom in product(EFFORT,DOMAIN):
        ids=[q['id'] for q in bank() if q['domain']==dom]
        rng.shuffle(ids)
        groups.append([dict(arm=eff,id=i) for i in ids])
    out=[]
    for group in zip(*groups,strict=True):
        g=list(group)
        rng.shuffle(g)
        out.extend(g)
    return out


if __name__=='__main__':
    for filename,rows in [('questions',bank()),('schedule',schedule())]:
        (BASE/(filename+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
