"""Exploratory. Detect equivalent predictions and check efficiency of an offline E2 candidate. No network."""
from report import *
from itertools import combinations
def models(x):
    s=e.predict(x)
    m=data(x)
    op=min if x['history']=='L' else max
    conditional=op(m,key=lambda v:m[v][0][1]/m[v][0][0])
    easy=s['success']
    failure=easy if x['history']=='L' else '甲乙'.replace(easy,'')
    return dict(zero=failure,raw=s['raw'],down=s['down'],goal=s['goal'],conditional=conditional,final=s['variance'],mean=s['mean'],S=easy)
def audit(rows):
    predictions=[models(q) for q in rows]
    rules=tuple(predictions[0])
    result=dict(n=len(rows),agreement={},different={},on_disagreement={})
    for k in rules:
        result['agreement'][k]=sum(p[k]==r.get('ans','') for p,r in zip(predictions,rows)) if 'ans' in rows[0] else None
        assert all(p[k] in ('甲','乙') for p in predictions)
    for k,h in combinations(rules,2):
        key=k+'_'+h
        diff=[(r,p) for r,p in zip(rows,predictions) if p[k]!=p[h]]
        result['different'][key]=len(diff)
        if 'ans' in rows[0]:result['on_disagreement'][key]=[sum(r['ans']==p[t] for r,p in diff) for t in (k,h)]
    return result
def study(items,base,out):
    cases=read(BASE/'draft.jsonl')
    exp1=cases[:N]
    assert len(items)==len(exp1)
    sel=[dict(q,ans=x['K']) for q,x in zip(exp1,items) if q['condition']=='F' and q['module']=='core' and q['role']=='D' and q['source']=='free']
    assert len(sel)==128
    e2=[r for r in cases[N:] if r['module']=='core' and r['source']=='free' and r['role']=='D']
    pilot=csvrows(base/'history'/'pilot.csv')
    assert len(pilot)==32
    assert {x['prompt'] for x in pilot} < {x['prompt'] for x in e2}
    alts={q['id']:q for q in read(base/'history'/'proposed.jsonl')}
    replace=[alts.get(q['id'],q) for q in e2]
    assert len(e2)==len(replace)==1024 and len(alts)==128 and not {x['prompt'] for x in pilot}.intersection(x['prompt'] for x in replace)
    groups=sorted({x['group'] for x in items})
    by={(x['group'],x['source'],x['role'],x['condition'],x['history'],x['cell']):x for x in items if x['module']=='core'}
    bymode={}
    for k in MODELS:
        def gap(r,s,f,g):
            def selected(h,v):
                x=by[g,s,r,f,h,v]
                y=x[k]
                if y:return int(y==x['easy']),int(y==x['easy'])
                return 0,1
            def delta(v):
                lo,hi=selected('L',v),selected('H',v)
                return lo[0]-hi[1],lo[1]-hi[0]
            return tuple((a+b)/2 for a,b in zip(delta('C'),delta('R')))
        def sub(p,q):return p[0]-q[1],p[1]-q[0]
        aux={}
        for f in 'FM':
            d={r:[sub(gap(r,'free',f,g),gap(r,'random',f,g)) for g in groups] for r in 'DP'}
            aux[f]={r:score.summarize(d[r]) for r in 'DP'}
            aux[f]['DminusP']=score.summarize([sub(p,q) for p,q in zip(d['D'],d['P'])])
        bymode[k]=aux
    # Per-item changes in role and source, plus a like-for-like check on the four repeated groups.
    more={}
    duplicates={x['repeat_of']:x for x in items if x['module']=='repeat'}
    patterns=[]
    for k in MODELS:
        tmp=[]
        for menu in groups:
            seq=''.join(label(by[menu,'free','D','F',h,v],k) for v in 'CR' for h in 'LH')
            tmp.append(seq)
        patterns.append(tmp)
        more[k]={}
        for h in 'LH':
            switches=Counter(''.join(label(by[g,s,r,'F',h,v],k) for s in ['free','random'] for r in 'PD') for g in groups for v in 'CR')
            more[k][h]=dict(switches)
        rec=Counter()
        for x in items:
            if not(x['ticket'] in duplicates and x['module']=='core' and x['role']=='D' and x['source']=='free' and x['condition']=='F'):continue
            r=duplicates[x['ticket']]
            h=by[x['group'],'free','D','F','H' if x['history']=='L' else 'L',x['cell']]
            rec['original_vs_repeat_total']+=int(bool(x[k] and r[k]))
            rec['original_vs_repeat_changed']+=int(bool(x[k] and r[k]) and x[k]!=r[k])
            if x['history']=='L':
                a=duplicates[h['ticket']]
                for name,b,c in [('original',x,h),('repeat',r,a)]:
                    rec[name+'_history_total']+=int(bool(b[k] and c[k]))
                    rec[name+'_history_changed']+=int(bool(b[k] and c[k]) and b[k]!=c[k])
        more[k]['four_groups']=dict(rec)
    common=[g for g,z in zip(groups,zip(*patterns)) if z==('SOSO','SOOS','OOOO')]
    res=dict(E1_Kimi=audit(sel),past_pilot_Kimi=audit(pilot),original_E2_design=audit(e2),
             proposed_E2_design=audit(replace),exploratory_source_by_role=bymode, matched=more, three_patterns=common)
    save(out/'explore.json',res)
    return res
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else DEST/'replay'
    z=study(csvrows(out/'items.csv'),DEST,out)
    for k,x in z.items():
        if 'n' not in x:continue
        print(k,x['n'],x['agreement'],{p:n for p,n in x['different'].items() if p.startswith(('zero_','raw_down','down_goal'))})
    for k in MODELS:
        print(k,{j:(v['mean_bounds'],v['sensitivity_interval']) for j,v in z['exploratory_source_by_role'][k]['F'].items()})
