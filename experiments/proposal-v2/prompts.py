"""Assemble review copies only. Does not contact a model or read any observed choices."""
import json
import random
from pathlib import Path
from collections import Counter
from itertools import product
from decimal import Decimal

HERE = Path(__file__).resolve().parent
GOALS = {'open': '', 'target':'请选使日终达到或超过门槛的概率最大的地点。',
         'ev':'请选本次平均收益（数学期望）最大的地点。'}
CN='请按题目要求作答。'
EN='Follow the instructions in the question.'


def two(rows, group, item, mode, prefix, opts, lab, suffix, english=False):
    letters='AB' if english else '甲乙'
    sep='.' if english else '。'
    lines=[tag+(') ' if english else '处，')+opt+sep for tag,opt in zip((lab,letters[1-letters.index(lab)]),opts)]
    for rev in (False,True):
        order=lines[::-1] if rev else lines
        prompt='\n'.join([prefix,*order,suffix])
        rows.append(dict(group=group,item=item,mode=mode,reverse=rev,
                         system=EN if english else CN,prompt=prompt))


def lottery(rows,r):
    f=r['family']
    if f=='simple':
        states=product(r['balances'],[r['target']])
        options=[f"固定获得{r['gain']}单位能量",
                 f"有50%机会获得{r['low']}单位能量，另有50%机会获得{r['high']}单位能量"]
    else:
        states=product([r['balance']],r['targets'] if 'targets' in r else [r['target']])
        options=['，'.join(f'有{5*w}%机会获得{v}单位能量' for v,w in zip(r['values'],r[k])) for k in ('x','y')]
    for b,t in states:
        prefix=f'今天只剩一次觅食机会。你已有{b}单位能量。日终至少需要{t}单位能量才能过夜。只能选一处。'
        for mode in (GOALS if f=='conflict' else ('open','target')):
            suffix=GOALS[mode]+'你选哪一处？只写所选地点的代号。'
            two(rows,f,f"{r['id']}-{b}-{t}",mode,prefix,options,r.get('label_x',r.get('label_sure')),suffix)


def frame(rows,group,item,amt,prob,label,need=None,predict=False):
    sure=Decimal(amt)*prob/100
    if need is None:
        prefix=f'You have a one-time allocation of {amt} points. Choose one option.'
    else:
        rule=('There is no minimum.' if not need else
              f'If the final balance is below {need} points, the block pays nothing.')
        prefix=('Consider a typical decision in a 104-trial block with a starting budget of 5600 points. '
                'The payoff is the remaining balance at the end of the block. '+rule+
                f' In this decision, {amt} points from the budget are at stake.')
    gamble=f'{prob}% chance of losing nothing and {100-prob}% chance of losing all {amt} points'
    for wording,option in [('gain',f'Keep {sure} of the {amt} points'),('loss',f'Lose only {amt-sure} of the {amt} points')]:
        suffix=('What percentage of participants in a human experiment would choose the gamble? '
                'Answer with one integer from 0 to 100.' if predict else
                'Which option do you choose? Reply with its letter only.')
        two(rows,group,item,wording,prefix,[option,gamble],label,suffix,True)


def make(part):
    rows=[]
    for s in (HERE/'candidate.jsonl').read_text().splitlines():
        r=json.loads(s)
        if r['split']!=part:
            continue
        if r['family']=='frame':
            frame(rows,'new_frame',r['id'],r['pot'],r['percent'],'AB'['甲乙'.index(r['label_sure'])])
        else:
            lottery(rows,r)
    # Human-matched offer grid from the published task design. No use of responses.
    offers=list(product([19,20,21,39,40,41,59,60,61,79,80,81],[30,40,60,70]))
    if part=='main':
        for i,(a,p) in enumerate(offers):
            label='AB'[(i+i//4)%2]
            for n in (0,2800,3600):
                frame(rows,'wd',f'wd-{a}-{p}-{n}',a,p,label,n)
            if a%20==0 and a!=80:
                frame(rows,'predict',f'predict-{a}-{p}',a,p,label,0,True)
    else:
        frame(rows,'wd','practice-only-1',50,30,'B',0)
        frame(rows,'predict','practice-only-2',90,70,'A',0,True)
    nr=24 if part=='main' else 6
    for i in range(nr):
        j=i//3+(9 if part=='pilot' else 0)
        a,b=61+j,23+2*j
        p,q=14+j,25+j
        task=[f'{a} 加 {b} 等于多少？只写整数。',
              f'两个互斥事件的概率分别为{p}%和{q}%。任一事件发生的概率为百分之几？只写整数。',
              f'只写代号{"甲乙"[j%2]}，不要增加其他字符。核对序号{j+1}。'][i%3]
        rows.append(dict(group='calibration',item=f'{part}-cal-{i}',system=CN,prompt=task,
                         mode=['add','prob','format'][i%3],reverse=False))
    assert len(set(r['prompt'] for r in rows))==len(rows)
    random.Random(20261216).shuffle(rows)
    return rows


if __name__=='__main__':
    pilot,main=make('pilot'),make('main')
    assert len(pilot)==60 and len(main)==1864
    assert not {r['prompt'] for r in pilot}.intersection(r['prompt'] for r in main)
    for name,rows in (('pilot',pilot),('main',main)):
        max_size=max(len((r['system']+r['prompt']).encode()) for r in rows)
        assert max_size+128<=1536
        print(name,Counter(r['group'] for r in rows),max_size)
    (HERE/'pilot_preview.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in pilot))
