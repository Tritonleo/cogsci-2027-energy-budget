"""Offline materials. No network, responses, or answer-dependent selection."""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'proposal-v2'
SEED = 2026121603
LABELS = '甲乙'


def side(a, b):
    return LABELS[0] if a > b else (LABELS[1] if b > a else '=')


def scores(a, b, j):
    return dict(total=side(sum(a[j:]), sum(b[j:])), first=side(a[j], b[j]),
                peak=side(max(a[j:]), max(b[j:])), last=side(a[-1], b[-1]))


def originals():
    old = {r['id']: r for r in map(json.loads, (OLD / 'candidate.jsonl').read_text().splitlines())}
    used = {tuple(5*i for i in r[k]) for r in old.values() if 'x' in r for k in ('x','y')}
    rows = []
    for row in csv.DictReader((OLD / 'contrasts.csv').read_text().splitlines()):
        if row['nearest_above'] != 'opposite':
            continue
        r = old[row['id']]
        assert r['split'] == 'main'
        a, b = [[5*i for i in r[k]] for k in ('xy' if r['label_x']=='甲' else 'yx')]
        j = r['targets'].index(int(row['threshold'])) + 1
        rows.append((r['id'], r['balance'], r['values'], a, b, j))
    return rows, used


def propose(n, j, rng):
    # Integer perturbations preserve total mass and first moment.
    # With five outcomes they preserve the second moment too.
    if n == 4:
        t = rng.randint(3, 14)
        s = rng.randint(t//2+1, t-1)
        delta = (t, -2*t+s, t-2*s, s)
    elif j == 2:
        t = rng.randint(2, 7)
        s = rng.randint(t+1, 2*t-1)
        delta = (t, -3*t+s, 3*t-3*s, -t+3*s, -s)
    else:
        t, s = rng.choice([(t,s) for t in range(5,15) for s in range(2,7) if 2*s<t<3*s])
        delta = (t, -3*t+s, 3*t-3*s, -t+3*s, -s)
    # Uniform composition over feasible positive masses, 2 percentage point grid.
    minimum = [1+max(-d,0) for d in delta]
    free = 50-sum(minimum)
    if free < 0:
        return None
    cuts = [0] + sorted(rng.sample(range(1,free+n), n-1)) + [free+n]
    a = [2*(m+y-x-1) for m,x,y in zip(minimum,cuts,cuts[1:])]
    b = [x+2*d for x,d in zip(a,delta)]
    return a, b


def extend():
    rng = random.Random(SEED)
    rows, used = originals()
    for n in (4,5):
        prior = Counter()
        for _,_,v,a,b,j in rows:
            if len(v) == n:
                d = scores(a,b,j)
                prior[d['total'], d['peak'] not in ('=',d['total'])] += 1
        for label in LABELS:
            for challenge in (True,False):
                count = 24-prior[label,challenge]
                for i in range(count):
                    j = 2 if n==4 else 2+i%2
                    for _ in range(100000):
                        pair = propose(n,j,rng)
                        if not pair or any(tuple(x) in used for x in pair):
                            continue
                        a,b = pair
                        if side(sum(a[j:]),sum(b[j:])) != label:
                            a,b = b,a
                        d = scores(a,b,j)
                        if d['peak']=='=' or (d['peak']!=label)!=challenge:
                            continue
                        if not 4<=abs(sum(a[j:])-sum(b[j:]))<=16:
                            continue
                        used.update([tuple(a),tuple(b)])
                        start, step = rng.randrange(6,32), 2*rng.randrange(6,17)
                        vals = [start+k*step for k in range(n)]
                        rows.append(('new',rng.randint(40,110),vals,a,b,j))
                        break
                    else:
                        raise RuntimeError((n,j,challenge,i))
    return rows


def make():
    rows = extend()
    by = Counter()
    items, keys, prompts = [], [], []
    for i,(src,reserve,v,a,b,j) in enumerate(rows,1):
        ident = f'S{i:03d}'
        n = len(v)
        d = scores(a,b,j)
        key = (n,d['total'],d['peak'] not in ('=', d['total']))
        flip = by[key]%4 in (0,3)
        by[key] += 1
        ks = [k for k in range(1,n) if (h:=scores(a,b,k))['first']==h['total']
              and h['total']!='=' and (h['total']!=d['total'])==flip]
        k = min(ks,key=lambda x:(x==n-1,abs(x-j)))
        targets = {typ:reserve+(v[idx-1]+v[idx])//2 for typ,idx in [('conflict',j),('control',k)]}
        items.append(dict(id=ident,source=src,values=v,percent_A=a,percent_B=b,
                          reserve=reserve,targets=targets))
        for typ,idx in [('conflict',j),('control',k)]:
            goal = targets[typ]
            keys.append(dict(id=ident,source=src,levels=n,kind=typ,reserve=reserve,threshold=goal,
                gains=' '.join(map(str,v)),A_pct=' '.join(map(str,a)),B_pct=' '.join(map(str,b)),
                A_first=a[idx],B_first=b[idx],A_max=max(a[idx:]),B_max=max(b[idx:]),
                A_success=sum(a[idx:]),B_success=sum(b[idx:]),**scores(a,b,idx),switch=int(flip)))
            head=f'今天只剩一次觅食机会。你已有{reserve}单位能量。日终至少需要{goal}单位能量才能过夜。只能选一处。'
            lines=[label+'处，'+'，'.join(f'有{w}%机会获得{x}单位能量' for w,x in zip(vec,v))+'。'
                   for label,vec in zip(LABELS,(a,b))]
            for mode,instruction in [('open',''),('target','请选使日终达到或超过门槛的概率最大的地点。')]:
                for rev in (False,True):
                    text='\n'.join([head,*(lines[::-1] if rev else lines),instruction+'你选哪一处？只写所选地点的代号。'])
                    prompts.append(dict(id=ident,kind=typ,mode=mode,reverse=rev,system='请按题目要求作答。',prompt=text))
    for file,data in [('items',items),('preview',prompts)]:
        (HERE/(file+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in data))
    with (HERE/'answers.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(keys[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(keys)
    print(by,len(rows))

if __name__ == '__main__':
    make()
