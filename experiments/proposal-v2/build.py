"""Offline candidate construction. No model output, Internet or credentials as inputs."""
import json
import random
from collections import defaultdict, Counter
from itertools import combinations, product
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
seed = 20261215
rng = random.Random(seed)
# All lotteries below use integer counts out of 20. A positive score prefers X.
def stats(a):
    m = sum(i*w for i,w in enumerate(a))
    var = sum(w*(20*i-m)**2 for i,w in enumerate(a))
    third = sum(w*(20*i-m)**3 for i,w in enumerate(a))
    return m, var, third / var**1.5


def policies(a,b,j,delta=.5):
    mx,vx,sx = stats(a)
    my,vy,sy = stats(b)
    def near(r):
        return -abs(r.index(max(r)) - (j-1+delta))
    # Strictly between bins j-1 and j. Middle-flip shortcut compares only the two tails.
    out = dict(min_variance=vy-vx, max_variance=vx-vy, greater_skew=sx-sy,
               smaller_skew=sy-sx, p_top=a[-1]-b[-1], avoid_bottom=b[0]-a[0],
               modal_near=near(a)-near(b), modal_mass=max(a)-max(b),
               modal_value=a.index(max(a))-b.index(max(b)), ev=mx-my,
               strongest_success=max(a[j:])-max(b[j:]), nearest_above=a[j]-b[j],
               strongest_failure=max(b[:j])-max(a[:j]), endpoints=(1 if j in (1,len(a)-1) else -1)*(b[0]-a[0]),
               first=0, label=0, max_outcome=0, random=0)
    return {k:(v>1e-10)-(v< -1e-10) for k,v in out.items()}


def choices(n):
    for cuts in combinations(range(1,20),n-1):
        r = tuple(v-u for u,v in zip((0,)+cuts,cuts+(20,)))
        if r.count(max(r)) == 1:
            yield r


def candidates():
    pools = defaultdict(list)
    for n in (4,5):
        grouped=defaultdict(list)
        for a in choices(n):
            m,v,_=stats(a)
            grouped[(m,v if n==5 else 0)].append(a)
        for members in grouped.values():
            for a,b in combinations(members,2):
                gaps=[sum(a[j:])-sum(b[j:]) for j in range(1,n)]
                if 0 in gaps or max(map(abs,gaps))>10:
                    continue
                turns=sum(u*v<0 for u,v in zip(gaps,gaps[1:]))
                if n==5:
                    group='transfer5'
                elif stats(a)[1]==stats(b)[1] and turns==2:
                    group='matched4'
                elif stats(a)[1]!=stats(b)[1] and turns==1:
                    group='control4'
                else:
                    continue
                x,y=(a,b) if gaps[0]>0 else (b,a)
                # Items with the same answer pattern are balanced later, never using model responses.
                mass=min(abs(k) for k in gaps)
                bucket=(group, 'small' if mass==1 else 'large')
                pools[bucket].append((x,y))
    return pools


def design():
    pools=candidates()
    selected,used=[],set()
    total=Counter()
    for group in ['matched4','control4','transfer5']:
        for i in range(18):
            size='small' if i%2==0 else 'large'
            sample=pools[group,size]
            # Half of the four-outcome controls and half of the five-outcome
            # transfers contain an explicit conflict with the nearest-hit rule.
            # Within other rows retain agreements so reversing it also fails.
            if i<16 and group!='matched4':
                conflict=(i//2)%2==0
                if group=='transfer5' and not conflict:
                    # Some shapes only exist at small gaps under matched variance.
                    sample=pools[group,'small']
                def stratum(pair):
                    a,b=pair
                    signs=[sum(a[j:])-sum(b[j:]) for j in range(1,len(a))]
                    opposing=any((a[j]-b[j])*signs[j-1]<0 for j in range(2,len(a)-1))
                    if opposing!=conflict:
                        return False
                    if conflict:
                        return True
                    if group=='control4':
                        return (signs[1]>0)==(i%2==0) and a[2]!=b[2]
                    return (signs[1]>0 if i%2==0 else signs[-1]<0)
                sample=[pair for pair in sample if stratum(pair)]
            shortlist=rng.sample(sample,min(len(sample),450))
            best=None
            for a,b in shortlist:
                if a in used or b in used:
                    continue
                preds=[policies(a,b,j) for j in range(1,len(a))]
                signs=[1 if sum(a[j:])>sum(b[j:]) else -1 for j in range(1,len(a))]
                # Reward disagreement with the most competitive shortcut so far and diversity across shortcuts.
                costs={k:mean((1-s*p[k])/2 for s,p in zip(signs,preds)) for k in preds[0]}
                diversity=mean(mean(x!=y for x,y in combinations(p.values(),2)) for p in preds)
                score=(min(total[k]+v for k,v in costs.items()),diversity+mean(costs.values()),rng.random())
                if best is None or score>best[0]:
                    best=score,a,b,costs
            if best is None:
                raise ValueError((group,i,len(sample)))
            _,a,b,costs=best
            used.update((a,b))
            total.update(costs)
            if i%4 in (1,2):
                a,b=b,a
            base,step=rng.randint(3,24),2*rng.randint(4,15)
            values=[base+step*j for j in range(len(a))]
            reserve=rng.randint(41,109)
            cutoffs=[reserve+z+step//2 for z in values[:-1]]
            split='main' if i<16 else ('pilot' if i==16 and group!='control4' else 'reserve')
            selected.append(dict(family=group,split=split,x=a,y=b,values=values,balance=reserve,
                                targets=cutoffs,answers=['X' if sum(a[j:])>sum(b[j:]) else 'Y' for j in range(1,len(a))],
                                label_x='甲乙'[(i//4+i//2)%2]))
    return selected,{str(k):len(v) for k,v in pools.items()}


def extra(selected):
    rows=[]
    for i,(gain,spread) in enumerate(rng.sample(list(product(range(27,61),range(9,26))),49)):
        b=rng.randint(55,118)
        d=rng.randint(2,spread-1)
        rows.append(dict(family='simple',split='main' if i<48 else 'pilot',gain=gain,
                         low=gain-spread,high=gain+spread,balances=[b-d,b+d],target=b+gain,
                         answers=['variable','sure'],label_sure='甲乙'[i%2]))
    # Two risky prospects with an EV winner opposite the threshold winner.
    pairs=[]
    avoid={r[k] for r in selected for k in ("x","y")}
    population=[q for q in choices(4) if q not in avoid]
    for _ in range(5000):
        a,b=rng.sample(population,2)
        for j in (1,2,3):
            gap=sum(a[j:])-sum(b[j:])
            diff=stats(a)[0]-stats(b)[0]
            if gap*diff<0 and abs(gap)>=2 and abs(diff)>=3:
                pairs.append((a,b,j))
    taken=set()
    for a,b,j in pairs:
        if a in taken or b in taken:
            continue
        i=len(taken)//2
        if i==17:
            break
        taken.update((a,b))
        if (stats(a)[0]>stats(b)[0]) != (i%2==0):
            a,b=b,a
        z=rng.randint(4,25)
        step=2*rng.randint(6,15)
        reserve=rng.randint(28,109)
        rows.append(dict(family='conflict',split='main' if i<16 else 'pilot',values=[z+k*step for k in range(4)],
                         x=a,y=b,balance=reserve,target=reserve+z+j*step-step//2,
                         answers={'ev':'XY'[i%2],'threshold':'YX'[i%2]},label_x='甲乙'[(i//2)%2]))
    assert len(taken)==34
    # New no-threshold pairs. Only the certain option changes wording.
    for i,(budget,p) in enumerate(rng.sample(list(product([n for n in range(45,151,5) if n not in (60,80)],[20,40,60,80])),25)):
        sure=budget*p//100
        rows.append(dict(family='frame',split='main' if i<24 else 'pilot',pot=budget,percent=p,
                         keep=sure,lose=budget-sure,label_sure='甲乙'[i%2]))
    return rows


if __name__=='__main__':
    rows,n=design()
    rows+=extra(rows)
    for i,r in enumerate(rows):
        r['id']=f'draft-{i+1:03d}'
    with (HERE/'candidate.jsonl').open('w',encoding='utf8') as fp:
        for r in rows:
            fp.write(json.dumps(r,ensure_ascii=False)+'\n')
    print(n,Counter((r['family'],r['split']) for r in rows))
