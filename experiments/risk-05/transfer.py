"""Post-hoc paired audit of two official E1 configurations, no network or extra model data."""
import csv
import hashlib
import json
from collections import Counter
from itertools import product
from pathlib import Path
import sys

from ke1.official_only import audit, BASE
from verify import data

ROOT = Path(__file__).resolve().parents[2]
DS = ROOT / 'reports/risk-05-ke1/history/DS-scoring.jsonl'


def rows():
    # audit() checks the preordered design, messages, CN score projection and their digests.
    kimi, _ = audit()
    frozen = [json.loads(x) for x in (BASE/'e1-frozen.jsonl').read_text().splitlines()]
    assert hashlib.sha256(DS.read_bytes()).hexdigest() == 'e062bf99cec2e485820854db56a8bcaad9021b9407ca1a5a92b58e02e98beafd'
    older = [json.loads(x) for x in DS.read_text().splitlines()]
    for k, packet, d in zip(kimi, frozen, older, strict=True):
        assert k['ticket']==packet['ticket']==d['ticket'] and d['sha256']==packet['sha256']
        assert d['configuration']=='DS' and d['sent'] and d['run_id']=='05-e1-20261222-v1'
        ds, km = d['answer'], k['answer']
        assert ds in ('甲','乙','') and km in ('甲','乙','')
        a = {x:k[x] for x in ('ticket','id','module','menu','source','role','condition','cell','history')}
        a.update(repeat_of=k.get('repeat_of',''), check_key=k.get('correct',''),
                 DS=ds, Kimi=km, agree=int(ds==km) if ds and km else '',
                 system=k['system'], prompt=k['prompt'])
        if k['module'] != 'check':
            m = data(k)
            j = int(k['condition']=='M')
            easy = max(m, key=lambda z:m[z][0][0])
            calm = min(m, key=lambda z:m[z][j][2])
            assert m['甲'][0][0] != m['乙'][0][0] and m['甲'][j][2]!=m['乙'][j][2]
            assert (easy==calm) == (j==1 or k['cell']=='C')
            if not j:
                assert easy != max(m,key=lambda z:m[z][0][1])
            for mode,name in [(easy,'pass_rank'),(calm,'variance_rank')]:
                a[name] = mode if k['history']=='L' else ('乙' if mode=='甲' else '甲')
            a.update(easy=easy, calmer=calm)
        yield a


def summarize(items):
    common = [v for v in items if v['agree']!='']
    return dict(planned=len(items), valid=len(common), same=sum(x['agree'] for x in common),
                missing=[x['ticket'] for x in items if x['agree']==''],
                DS_variance_Kimi_pass=sum(v['DS']!=v['Kimi'] and v['DS']==v['variance_rank']
                                          and v['Kimi']==v['pass_rank'] for v in common),
                Kimi_variance_DS_pass=sum(v['DS']!=v['Kimi'] and v['Kimi']==v['variance_rank']
                                          and v['DS']==v['pass_rank'] for v in common))


def bound(x):
    # Disagreement over all positions at the two possible endpoints for missing answers.
    return (x['valid']-x['same'])/x['planned'], 1-x['same']/x['planned']


def subtract(a,b):
    return a[0]-b[1], a[1]-b[0]


def profile(rows, role, src):
    items=[x for x in rows if x['role']==role and x['source']==src]
    cells={f+c:summarize([x for x in items if x['cell']==c and x['condition']==f])
           for f,c in product('FM','CR')}
    def gap(f):
        return subtract(bound(cells[f+'R']),bound(cells[f+'C']))
    return dict(cells=cells, disagreement_gap_F=gap('F'), disagreement_gap_M=gap('M'),
                difference=subtract(gap('F'),gap('M')))


def analyze(rows):
    assert Counter(x['module'] for x in rows)=={'core':1024,'check':128,'repeat':128}
    core = [x for x in rows if x['module']=='core']
    key = lambda x: tuple(x[a] for a in ('menu','role','source','history','condition','cell'))
    assert len(set(map(key,core)))==1024
    groups = sorted({x['menu'] for x in core})
    assert len(groups)==32
    profiles={f'{s}_{r}':profile(core,r,s) for r,s in product('DP',['free','random'])}
    bygroup={g:profile([x for x in core if x['menu']==g],'D','free')['difference'] for g in groups}
    bounds = profiles['free_D']['difference']
    assert tuple(sum(c)/32 for c in zip(*bygroup.values()))==bounds
    loo=[profile([x for x in core if x['menu']!=g],'D','free')['difference'] for g in groups]
    reps=[x for x in rows if x['module']=='repeat']
    original={x['id']:x for x in core}
    first=[original[x['repeat_of']] for x in reps]
    assert all(x['prompt']==y['prompt'] and key(x)==key(y) for x,y in zip(first,reps))
    repeats={}
    for model in ('DS','Kimi'):
        for cell in 'CR':
            pairs=[(x[model],y[model]) for x,y in zip(first,reps)
                   if (x['source'],x['role'],x['condition'],x['cell'])==('free','D','F',cell)]
            repeats[f'{model}_{cell}']=dict(changed=sum(x!=y for x,y in pairs if x and y),
                                             valid=sum(bool(x and y) for x,y in pairs),n=len(pairs))
    # With two independent trials per endpoint, cross disagreement minus
    # the mean self-disagreement estimates the squared choice-probability gap.
    noise={}
    for f,c in product('FM','CR'):
        trial=[]
        for x,y in zip(first,reps):
            if (x['condition'],x['cell'],x['source'],x['role'])!=(f,c,'free','D'):
                continue
            ds=[x['DS'],y['DS']]
            km=[x['Kimi'],y['Kimi']]
            assert all(ds+km)
            cross=sum(a!=b for a,b in product(ds,km))/4
            within=((ds[0]!=ds[1])+(km[0]!=km[1]))/2
            trial.append(dict(ticket=x['ticket'],group=x['menu'],cross=cross,within=within,
                              difference=cross-within))
        assert len(trial)==8
        noise[f+c]={k:sum(v[k] for v in trial)/8 for k in ('cross','within','difference')}
        noise[f+c]['trials']=trial
    return dict(profiles=profiles, group_difference=bygroup,
                groups=dict(positive=sum(a>0 for a,b in bygroup.values()),
                            negative=sum(b<0 for a,b in bygroup.values()),
                            tied=sum(a==b==0 for a,b in bygroup.values()),
                            ambiguous=sum(a!=b and a<=0<=b for a,b in bygroup.values())),
                leave_one_group_out=[min(l for l,h in loo),max(h for l,h in loo)],
                four_groups=dict(noise_audit=noise,first=profile(first,'D','free'),repeat=profile(reps,'D','free'),
                                 change_within_model=repeats))


if __name__=='__main__':
    assert len(sys.argv)==2, 'Give a new output directory'
    out=Path(sys.argv[1])
    items=list(rows())
    results=analyze(items)
    out.mkdir(parents=True,exist_ok=False)
    with (out/'matched.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for x in items for k in x)),lineterminator='\n')
        w.writeheader()
        w.writerows(items)
    (out/'summary.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
