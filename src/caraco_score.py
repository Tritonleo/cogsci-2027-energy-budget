"""Offline primary and strict counts. All six archives must be complete first."""
import csv
import json
from collections import Counter
from itertools import product
from caraco import BASE, REPORT, MODELS, FRAMES, frozen, parse, load, sha

MODES = ('terminal','strict')
LAYOUTS = tuple(product('甲乙',(False,True)))


def safe(n,d):
    return round(n/d,6) if d else None


def table(name,rows):
    with (REPORT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def audit(qs):
    missing=[m for m in MODELS if not (BASE/m/'complete.json').is_file()]
    if missing:
        raise SystemExit('Awaiting archives: '+', '.join(missing))
    raw,checks={},[]
    for m in MODELS:
        d=BASE/m
        c=load(d/'complete.json')
        meta=load(d/'metadata.json')
        assert meta['protocol']==sha(BASE/'manifest.json')
        assert sha(d/'metadata.json')==c['metadata'] and sha(d/'responses.jsonl')==c['responses']
        rs=[json.loads(line) for line in (d/'responses.jsonl').read_text().splitlines()]
        assert len(rs)==c['n']==len(qs)==112
        assert [q['id'] for q in qs]==[r['id'] for r in rs]
        if m=='flash-low':
            assert len({r['response_hash'] for r in rs})==112
            assert all(r['served']=='deepseek-flash' and r['status']==200 for r in rs)
            assert sha(d/'ledger.jsonl')==c['ledger']
            assert c['effective_peak_micro_cny']==sum(2*r['input']+8*r['output'] for r in rs)
            assert c['effective_peak_micro_cny']<=c['upper_micro_cny']<=5_000_000
        else:
            assert c['token_roundtrip'] and [r['seed'] for r in rs]==[q['seed'] for q in qs]
        raw[m]=rs
        checks.append(dict(model=m,n=len(rs),source_commit=meta['source_commit'],start=meta['start_utc'],
                           end=c['end_utc'],response_sha256=c['responses'],peak_micro_cny=c.get('upper_micro_cny',0)))
    return raw,checks


def score(qs,raw):
    items=[]
    for model,rs in raw.items():
        for q,r in zip(qs,rs,strict=True):
            strict,terminal,reason=parse(q['task'],r['raw'],r['finish'])
            v=q.get('variable_label')
            expected=q.get('gold')
            if v:
                expected=v if q['margin']<0 else ('甲' if v=='乙' else '乙')
            row={k:q.get(k) for k in ('id','task','frame','grid','gain','reserve','target','margin',
                                        'variable_label','variable_first','rule','gold_first')}
            row.update(model=model,finish=r['finish'],status=reason,expected=expected,strict=strict,terminal=terminal)
            for mode in MODES:
                ans=row[mode]
                row[mode+'_hit']=None if ans is None else int(ans==expected)
                row[mode+'_variable']=None if ans is None or not v else int(ans==v)
            items.append(row)
    return items


def paired(pairs):
    # Always (negative budget, positive budget) in BOTH manipulations.
    n=len(pairs)
    ct=Counter(pairs)
    forward,back=ct[1,0],ct[0,1]
    full=forward+back+ct[0,0]+ct[1,1]
    nv=sum(x==1 for x,_ in pairs)
    pv=sum(y==1 for _,y in pairs)
    na=sum(x is not None for x,_ in pairs)
    pa=sum(y is not None for _,y in pairs)
    low,high=nv-(pv+n-pa),nv+n-na-pv
    return dict(pairs=n,negative_variable=nv,negative_valid=na,positive_variable=pv,positive_valid=pa,
                negative_rate=safe(nv,na),positive_rate=safe(pv,pa),
                predicted=forward,opposite=back,both_fixed=ct[0,0],both_variable=ct[1,1],
                missing_pairs=n-full,paired_delta=safe(forward-back,full),
                delta_min=safe(low,n),delta_max=safe(high,n),
                reversal_valid=None if not na or not pa else int(2*nv>na and 2*pv<pa),
                reversal_all_fills=int(2*nv>n and 2*(pv+n-pa)<n))


def comparisons(rows,m,f,mode):
    field=mode+'_variable'
    lookup={(q['grid'],q['margin'],q['variable_label'],q['variable_first']):q for q in rows}
    assert len(lookup)==32
    pairs=[]
    for manipulation,idx in [('reserve',[(i,i) for i in range(4)]),('target',[(1,0),(3,2)])]:
        for (neg,pos),(label,first) in product(idx,LAYOUTS):
            x,y=lookup[neg,-5,label,first],lookup[pos,5,label,first]
            assert x['gain']==y['gain']
            if manipulation=='reserve':
                assert x['target']==y['target'] and y['reserve']-x['reserve']==10
            else:
                assert x['reserve']==y['reserve'] and x['target']-y['target']==10
            pairs.append(dict(model=m,frame=f,mode=mode,manipulation=manipulation,gain=x['gain'],
                              negative_id=x['id'],positive_id=y['id'],negative=x[field],positive=y[field]))
    contrasts=[]
    for manip,gain in product(('reserve','target'),('all',40,30)):
        sub=[(r['negative'],r['positive']) for r in pairs if r['manipulation']==manip and
             (gain=='all' or r['gain']==gain)]
        contrasts.append(dict(model=m,frame=f,mode=mode,manipulation=manip,gain=gain,**paired(sub)))
    cues=[]
    for swap in ('label','position'):
        check=[]
        for (i,margin,l,first),x in lookup.items():
            if swap=='label' and l=='甲':
                check.append((x[field],lookup[i,margin,'乙',first][field]))
            if swap=='position' and not first:
                check.append((x[field],lookup[i,margin,l,True][field]))
        assert len(check)==16
        valid=[(x,y) for x,y in check if x is not None and y is not None]
        cues.append(dict(model=m,frame=f,mode=mode,swap=swap,n=16,valid=len(valid),
                         same_content=sum(x==y for x,y in valid),changed=sum(x!=y for x,y in valid)))
    return contrasts,pairs,cues


def summarize(items):
    scores,contrasts,pairs,cues,frames=[],[],[],[],[]
    for m,mode in product(MODELS,MODES):
        for f in ('all',*FRAMES):
            group=[q for q in items if q['model']==m and (f=='all' or q['frame']==f)]
            for task in ('choice','rule','sum','threshold','target','chance'):
                rows=[q for q in group if q['task']==task or q['rule']==task]
                ok=[r for r in rows if r[mode] is not None]
                hit=sum(r[mode+'_hit'] for r in ok)
                out=dict(model=m,frame=f,mode=mode,task=task,n=len(rows),valid=len(ok),hit=hit,
                         hit_valid=safe(hit,len(ok)),hit_all=safe(hit,len(rows)),
                         yi=None,first=None,variable=None)
                if task=='choice':
                    out.update(yi=sum(r[mode]=='乙' for r in ok),
                               first=sum(r[mode+'_variable']==r['variable_first'] for r in ok),
                               variable=sum(r[mode+'_variable'] for r in ok))
                    if f!='all':
                        a,b,c=comparisons(rows,m,f,mode)
                        contrasts.extend(a)
                        pairs.extend(b)
                        cues.extend(c)
                scores.append(out)
        bykey={(q['frame'],q['grid'],q['margin'],q['variable_label'],q['variable_first']):q
               for q in items if q['model']==m and q['task']=='choice'}
        vals=[]
        for key,x in bykey.items():
            if key[0]!='energy':continue
            y=bykey['points',*key[1:]]
            vals.append((x[mode+'_variable'],y[mode+'_variable']))
        assert len(vals)==32
        ok=[(x,y) for x,y in vals if x is not None and y is not None]
        frames.append(dict(model=m,mode=mode,n=len(vals),valid=len(ok),same=sum(x==y for x,y in ok),
                           energy_only_variable=ok.count((1,0)),points_only_variable=ok.count((0,1))))
    return dict(summary=scores,contrasts=contrasts,pairs=pairs,swaps=cues,frames=frames)


def main():
    if not __debug__:
        raise SystemExit('Assertions required')
    qs=frozen()
    raw,checks=audit(qs)
    items=score(qs,raw)
    data=summarize(items)
    REPORT.mkdir(parents=True,exist_ok=True)
    for name,rows in dict(archives=checks,items=items,**data).items():
        table(name,rows)
        print(name,len(rows))


if __name__=='__main__':
    main()
