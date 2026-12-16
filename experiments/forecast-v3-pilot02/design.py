"""Only two old tables from the pilot01 follow-up proposal. No live calls."""
from pathlib import Path
from itertools import product
from random import Random
import json

BASE=Path(__file__).resolve().parent
SYSTEM='Follow the instructions in the question.'
ARMS=['low','high']
DOMAINS=['risk','number']
FORMATS=['opposite','same']
TABLES={'A':{20:28,35:46,65:60,80:66},'B':{20:26,35:46,65:68,80:60}}
ORDERS={'original':[20,35,65,80],'swapped':[20,35,80,65]}
SEED=2026121602

def material(domain,word,table,order):
    flip=word=='opposite'
    show=78 if flip else 42
    if domain=='risk':
        intro=('In a fictional study each person picks a sure option or a gamble. The gamble keeps the entire stake '
               'with probability x% and keeps nothing otherwise. The sure option keeps x% of the stake. '
               'K describes how many points are kept for sure. '
               +('L describes how many points are lost for sure. ' if flip else
                 'L describes how many points are retained for sure. ')+
               'The percentage of people who pick the gamble is y.')
        detail=f'The stake is 120 points. The sure option is described as {"losing" if flip else "retaining"} {show} points.'
    else:
        intro=('In a fictional dataset each record has two formats and a percentage output. Each quantity is '
               'split into a first part of x% of the total and a second part containing the rest. '
               'K describes the size of the first part. '
               +('L describes the size of the second part. ' if flip else
                 'L describes the amount in the first part. ')+
               'The percentage output for each record is y.')
        detail=('The total is 120 units. The entry is described as having 78 units in the second part.' if flip else
                'The total is 120 units. The entry is described as having 42 units in the first part.')
    ys=TABLES[table]
    prompt='\n'.join([intro,'For format K the four observations are',
              *[f'x = {x}%, y = {ys[x]}%.' for x in ORDERS[order]],
              'For format L, the mean of y over these four x values is 58%, with equal weights.',
              detail,'What is your best estimate of y for format L at x = 35%?',
              'Return a single integer between 0 and 100, without the percent sign or any explanation.'])
    return dict(id='-'.join([table,order,word,domain]),domain=domain,wording=word,
                table=table,order=order,system=SYSTEM,prompt=prompt)

def bank():
    return [material(*p) for p in product(DOMAINS,FORMATS,TABLES,ORDERS)]

def schedule():
    rng=Random(SEED)
    stacks=[]
    for arm,d,w in product(ARMS,DOMAINS,FORMATS):
        pairs=[dict(arm=arm,id=q['id']) for q in bank() if q['domain']==d and q['wording']==w]
        rng.shuffle(pairs)
        stacks.append(pairs)
    out=[]
    for r in zip(*stacks,strict=True):
        block=list(r)
        rng.shuffle(block)
        out.extend(block)
    return out

if __name__=='__main__':
    for name,items in [('questions',bank()),('schedule',schedule())]:
        (BASE/(name+'.jsonl')).write_text(''.join(json.dumps(q)+'\n' for q in items))
