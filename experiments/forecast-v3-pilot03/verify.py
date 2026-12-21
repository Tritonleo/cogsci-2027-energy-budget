"""Independently reconstruct scores from raw replies, without the scoring routines."""
import json,csv,hashlib
from pathlib import Path
from decimal import Decimal
from itertools import product,combinations
from math import isclose
from statistics import mean

HERE=Path(__file__).resolve().parent
REPORT=HERE.parents[1]/'reports'/HERE.name
def read(filename):
    with (REPORT/filename).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def close(a,b):
    assert isclose(float(a),float(b),abs_tol=1e-8),(a,b)

def perm_test(groups):
    # For the unsigned statistic, flipping all 3 pairs is symmetric. Hold the first
    # pair fixed. Enumerate every remaining paired relabeling directly (4**8).
    cases=[]
    for u,v in groups:
        scores=[]
        for x,y in product((0,1),repeat=2):
            a,b=zip(*[(ab if flip==0 else ab[::-1]) for ab,flip in zip(zip(u,v),[0,x,y])])
            total=sum(abs(i-j) for i,j in combinations(a+b,2))
            across=sum(abs(i-j) for i in a for j in b)
            scores.append(5*across-3*total)
        cases.append(scores)
    observed=sum(c[0] for c in cases)
    return sum(sum(p)>=observed for p in product(*cases))/4**len(cases)

def check():
    data=read('items.csv')
    raw=[json.loads(line) for line in (HERE/'raw/answers.jsonl').read_text().splitlines()]
    original={x['id']:x for x in map(json.loads,(HERE/'questions.jsonl').read_text().splitlines())}
    text=(REPORT/'questions.md').read_text()
    assert len(data)==len(raw) and len(original)==16
    assert all(v['prompt'] in text for v in original.values())
    by={}
    ids={}
    for r in raw:
        i=r['seq']
        d=data[i-1]
        assert r['answer']==d['final'] and r['id']==d['id'] and r['arm']=='low'
        assert r['repeat']==(i-1)//16+1
        assert ids.setdefault(r['id'],r['payload_sha256'])==r['payload_sha256']
        if d['valid']!='True':continue
        n=int(r['answer'])
        assert r['finish']=='stop' and r['done'] and 0<=n<=100
        assert f"<code>{r['answer']}</code>　stop　序号 {i}" in text
        t,o,w,scene=r['id'].split('-')
        values=by.setdefault((t,scene,w,o),{})
        values[r['repeat']]=n
        j=2*(t=='B')+(o=='first')
        for k,v in {'specified':[54]*4,'second':[54,36,54,34],'complement':[68,68,76,76],
                    'penultimate':[74,74,68,68],'reverse':[74,68,68,76],'mean':[58]*4}.items():
            assert int(d[k])==v[j]
    for r in read('repeats.csv'):
        t,o,w,scene=r['id'].split('-')
        values=by.get((t,scene,w,o),{})
        assert [values.get(k) for k in (1,2,3)]==[int(r[f]) if r[f] else None for f in ('first','second','third')]
        if len(values)==3:
            x=sorted(values.values())
            close(r['within'],2*(x[-1]-x[0])/3)
    full={k:[v[j] for j in (1,2,3)] for k,v in by.items() if len(v)==3}
    for f in read('effects.csv'):
        gs=[]
        for (t,scene,w,o),v in full.items():
            if f['domain'] not in ['both',scene]:continue
            if f['operation']=='order':
                if o!='second':continue
                next_key=t,scene,w,'first'
            else:
                if w!='same':continue
                next_key=t,scene,'opposite',o
            if next_key in full:gs.append((v,full[next_key]))
        assert len(gs)==int(f['groups'])
        base=mean((max(v)-min(v))*2/3 for g in gs for v in g)
        across=mean(abs(i-j) for a,b in gs for i,j in product(a,b))
        for name,value in [('within',base),('across',across),('extra',across-base)]:
            close(f[name],value)
        if f['domain']=='both':close(f['p'],perm_test(gs))
    c=read('cost.csv')[0]
    if not any(r.get('error') for r in raw):
        peak=sum(a['completion_tokens']*8+a['prompt_tokens']*2 for a in raw)
        assert Decimal(c['peak_upper_cny'])*10**6==peak<=5000000
        assert all(a['start_utc'].startswith('2026-12-17T03') and a['end_utc'].startswith('2026-12-17T03') for a in raw)
        assert Decimal(c['estimate_cny'])*10**8==peak*100-sum(a['cache_hit_tokens']*196 for a in raw)
    print('Checked transcripts, repeats, prior predictions, costs and paired permutation tests using separate calculations.')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    check()
