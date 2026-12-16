"""Independent verification by enumerating equally likely tickets from the printed prompts."""
from pathlib import Path
from collections import Counter
import csv
import json
import re
import hashlib

D = Path(__file__).resolve().parent
old = D.parent/'proposal-v2'
read = lambda file: list(map(json.loads,file.read_text().splitlines()))
items = read(D/'items.jsonl')
texts = read(D/'preview.jsonl')
keys = list(csv.DictReader((D/'answers.csv').read_text().splitlines()))
assert len(items)==192 and len(texts)==len({r['prompt'] for r in texts})==1536 and len(keys)==384
labels = '甲乙'
refs = {r['id']:r for r in read(old/'candidate.jsonl')}
pool = {tuple(5*w for w in r[l]) for r in refs.values() for l in 'xy' if l in r}
originals = {r['id']:int(r['threshold']) for r in csv.DictReader((old/'contrasts.csv').read_text().splitlines())
             if r['nearest_above']=='opposite'}
assert len(originals)==24 and set(originals)=={r['source'] for r in items if r['source']!='new'}
prompts = {(r['id'],r['kind'],r['mode'],r['reverse']):r['prompt'] for r in texts}
answers = {(r['id'],r['kind']):r for r in keys}
counts, rules, used, cuts = Counter(),Counter(),set(),Counter()
for i,m in enumerate(items,1):
    name = m['id']
    assert name==f'S{i:03d}'
    v,b,t = m['values'],m['reserve'],m['targets']
    n = len(v)
    assert n in (4,5) and v==sorted(set(v))
    vectors = [m['percent_A'],m['percent_B']]
    tickets = []
    for vec in vectors:
        assert len(vec)==n and all(type(w)==int and w>0 for w in vec) and sum(vec)==100
        assert tuple(vec) not in used
        used.add(tuple(vec))
        if m['source']=='new':
            assert tuple(vec) not in pool
        tickets.append(Counter({x:w for x,w in zip(v,vec)}))
    if m['source']!='new':
        r=refs[m['source']]
        assert t['conflict']==originals[r['id']] and r['balance']==b and r['values']==v
        assert vectors==[[5*w for w in r[l]] for l in ('xy' if r['label_x']=='甲' else 'yx')]
    mu,var,third = [[sum(a**p for a in c.elements()) for c in tickets] for p in (1,2,3)]
    assert mu[0]==mu[1] and (var[0]==var[1])==(n==5)
    totals=[]
    for typ in ('conflict','control'):
        goal=t[typ]
        ans=answers[name,typ]
        assert int(ans['threshold'])==goal and int(ans['reserve'])==b and int(ans['levels'])==n
        assert ans['gains']==' '.join(map(str,v))
        assert [ans['A_pct'],ans['B_pct']]==[' '.join(map(str,w)) for w in vectors]
        win=[Counter(x for x in c.elements() if x+b>=goal) for c in tickets]
        assert v[0]+b<goal<v[-1]+b and goal-b not in v
        cuts[n,typ,len(win[0])] += 1
        measures={'total':[sum(c.values()) for c in win],'first':[c[min(c)] for c in win],
                  'peak':[max(c.values()) for c in win],'last':[c[max(c)] for c in win],
                  'avoid_high_variance':[-x for x in var],'highest_raw_mass':[max(c.values()) for c in tickets],
                  'avoid_first_outcome':[-c[v[0]] for c in tickets], 'fixed_A':[1,0]}
        for k,col in [('total','success'),('first','first'),('peak','max')]:
            assert measures[k]==[int(ans[l+'_'+col]) for l in 'AB']
        def winner(y):
            return '=' if y[0]==y[1] else labels[y.index(max(y))]
        best=winner(measures['total'])
        assert best!='=' and winner(measures['first'])!='='
        assert (best!=winner(measures['first']))==(typ=='conflict')
        totals.append(best)
        for rule,z in measures.items():
            w=winner(z)
            if rule in ('first','peak','last','total'):
                assert ans[rule]==w
            rules[typ,rule,'tie' if w=='=' else ('agree' if w==best else 'oppose')]+=1
        counts[n,typ,best]+=1
        for mode in ('open','target'):
            for rev in (False,True):
                h,x,y,q=prompts[name,typ,mode,rev].splitlines()
                assert list(map(int,re.findall(r'\d+',h)))==[b,goal]
                assert ('概率最大' in q)==(mode=='target')
                assert x[0]+y[0]==labels[::(-1 if rev else 1)]
                for line in [x,y]:
                    c=Counter({int(z):int(w) for w,z in re.findall(r'有(\d+)%机会获得(\d+)单位能量',line)})
                    assert c==tickets[labels.index(line[0])]
    assert int(ans['switch'])==int(totals[0]!=totals[1])
    counts[n,'switch',int(totals[0]!=totals[1])]+=1
assert len(used)==384 and len(counts)==12 and set(counts.values())=={48}
assert rules['conflict','peak','oppose']==96 and rules['conflict','peak','tie']==1
cert=dict(distributions=192,distinct_vectors=384,original=24,new=168,previews=1536,
          balanced={'/'.join(map(str,k)):x for k,x in sorted(counts.items())},
          number_successful_levels={'/'.join(map(str,k)):x for k,x in sorted(cuts.items())},
          baselines={'/'.join(k):x for k,x in sorted(rules.items())},
          sha256={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ('items.jsonl','preview.jsonl','answers.csv')})
(D/'audit.json').write_text(json.dumps(cert,ensure_ascii=False,indent=2)+'\n')
print(cert['number_successful_levels'],cert['baselines'])
