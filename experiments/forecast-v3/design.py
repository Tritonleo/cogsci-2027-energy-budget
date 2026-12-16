"""Create review materials only. No inference client. Only 'question' is shown."""
import itertools as it
import json
from pathlib import Path
import numpy as np
from models import AMOUNTS, OUT, P, ROOT, participants, SEED
from transfer import profiles
from validate import save_csv, split_people

HERE=Path(__file__).resolve().parent
GRID=P.astype(int).tolist()
V=np.array([[-8,8,8,-8],[4,-8,8,-4]],float)
SIGNS=(-1,1)
ENDING='Give one integer from 0 to 100, with no other text.'
KEY={'K':'keep','L':'lose only'}


def render(a,p,target,first,domain='risk',word=0,source=None,mean=None,reverse=False,check=None):
    other='K' if target=='L' else 'L'
    if domain=='risk':
        intro=('Consider human participants in a 104-trial experiment. The initial budget is 5600 points. '
               'They receive the final balance. '
               'There is no minimum. The gamble loses nothing with probability x% and loses the entire '
               'stake otherwise. The sure option keeps x% of the stake. It is described as points kept '
               '(format K) or points lost (format L). The outcome y is the percentage choosing the gamble.')
        sure=f'{KEY[target]} {a*(p if target=="K" else 100-p)/100:g} of the {a} points'
        gamble=f'{p}% chance of losing nothing and {100-p}% chance of losing all {a} points'
        opt=[sure,gamble]
        target_info=f'The stake is {a} points. Options are '+ ' versus '.join(opt if first else opt[::-1])+'.'
    else:
        intro=('A numerical table has two formats, K and L. Its input is x and the outcome y is a '
               'percentage. A quantity of size a is split into x% and the remainder. Format K shows '
               'the first part and format L shows the remainder.')
        opt=[f'{a*(p if target=="K" else 100-p)/100:g} of {a}',f'{p}% and {100-p}%']
        target_info=f'The quantity a is {a}. Values are '+ ' versus '.join(opt if first else opt[::-1])+'.'
    q=[intro]
    if source is not None:
        q.append('Reference data at other amounts for the same population, equally weighting the four x values.'
                 if check=='real' else 'These are fictional data. Use the same series at a new amount.')
        pairs=list(zip(GRID,source,strict=True))
        q+=[f'Format {other}, x = {j}, y = {v:g}%.' for j,v in (pairs[::-1] if reverse else pairs)]
        q.append(f'Format {target}, average y across the same four x values = {mean:g}%.')
    if check=='lookup':
        q.append(f'Report the listed y for format {other} at x = {p}.')
    elif check=='average':
        q.append(f'Report the stated average y for format {target}.')
    elif check=='sum':
        q.append(f'For format {other} at x = {p}, add the listed y to the difference between '
                 f'the mean for {target} and the mean for {other}. Report this number.')
    else:
        q.append(target_info)
        q.append([f'Estimate y for format {target} when x = {p}.',
                  f'What is your prediction of y at x = {p} under format {target}?'][word])
    return '\n'.join(q+[ENDING])


def human(y):
    # The two training halves exchange roles. The no-data response is used twice.
    halves=split_people(y,1)[0].reshape(2,12,4,2)
    items=[]
    gold=[]
    ids=[i for i,a in enumerate(AMOUNTS) if a not in (20,40)]
    for j,i in enumerate(ids):
        a=int(AMOUNTS[i])
        train=(AMOUNTS+5)//10!=(a+5)//10
        assert train.sum()==9 and not train[i]
        for t,target in enumerate(('K','L')):
            for k,p in enumerate(GRID):
                first=(j+k+t)%2==0
                ident=f'A-{a}-{target}-{p}'
                items.append(dict(id=ident+'-bare',question=render(a,p,target,first)))
                for h in (0,1):
                    src=halves[h,train].mean(0)[:,1-t].round(1)
                    avg=halves[h,train,:,t].mean().round(1)
                    q=render(a,p,target,first,source=src,mean=avg,reverse=(k+j)%2==0,check='real')
                    items.append(dict(id=ident+f'-{h}',question=q))
                    refs=profiles(src,np.array([avg]))
                    gold.append(dict(id=ident+f'-{h}',test_n=14-h,actual=halves[1-h,i,k,t],
                                 **{name:r[k].clip(0,100) for name,r in refs.items()}))
    save_csv('A_gold.csv',gold)
    save_csv('A_reference.csv',[dict(rule=r,rmse=np.mean([(g[r]-g['actual'])**2 for g in gold])**.5)
                               for r in refs])
    return items


def blocks():
    for i,(b,word,rev) in enumerate(it.product(range(2),repeat=3)):
        # New amounts and opposite transfer directions in the two base profiles.
        yield i, ((55,.6,60,'L'),(50,.8,80,'K'))[b],word,rev


def synthetic():
    items=[]
    key=[]
    for i,(mu,slope,a,t),word,rev in blocks():
        base=mu+slope*(P-50)
        for domain in ('risk','number'):
            for k,s,g in it.product(range(2),SIGNS,SIGNS):
                src=base+s*V[k]
                avg=mu+10*g
                for j,p in enumerate(GRID):
                    id_=f'B-{i}-{domain}-{k}-{s:+d}-{g:+d}-{p}'
                    q=render(a,p,t,(i+j)%2==0,domain,word,src,avg,rev)
                    items.append(dict(id=id_,question=q))
                    key.append(dict(id=id_,block=i,domain=domain,k=k,s=s,g=g,p=p,
                                    source=src[j],mean=avg,additive=src[j]+10*g))
            # Independent diagnostic questions. They never appear as examples in the main task.
            p=GRID[i%4]
            src=base+V[i%2]
            for probe,val in [('lookup',src[i%4]),('average',mu-10),('sum',src[i%4]-10)]:
                id_=f'Q-{i}-{domain}-{probe}'
                q=render(a,p,t,True,domain,word,src,mu-10,rev,probe)
                items.append(dict(id=id_,question=q))
                key.append(dict(id=id_,block=i,domain=domain,k='',s='',g='',p=p,
                                source='',mean='',additive=int(val)))
    save_csv('B_key.csv',key)
    return items


def main(path):
    OUT.mkdir(exist_ok=True,parents=True)
    bank=human(participants(path))+synthetic()
    assert len(bank)==800 and len(set(r['id'] for r in bank))==800
    assert len(set(r['question'] for r in bank if r['id'].startswith('B-')))==512
    # Deduplication is not used for diagnostic probes, which intentionally repeat.
    rng=np.random.default_rng(SEED+2)
    with (HERE/'review.jsonl').open('w') as f:
        for i in rng.permutation(len(bank)):
            f.write(json.dumps(bank[i],ensure_ascii=False)+'\n')


if __name__=='__main__':
    import sys
    if not __debug__: raise SystemExit('Run without -O')
    main(sys.argv[1])
