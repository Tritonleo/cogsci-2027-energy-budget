"""Score a complete run only. Technical outcomes and exploratory choice checks stay separate."""
import csv, json, re, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
import pilot


def evaluate(q,r):
    g,m=q['group'],q['mode']
    text=q['prompt']
    a=r['raw'].strip()
    typ='CN'
    if g in ('wd','new_frame'):
        typ='EN'
    if g=='predict' or (g=='calibration' and m!='format'):
        typ='number'
    status='valid'
    if r['finish']!='stop':
        status='truncated' if r['finish']=='length' else 'other_finish'
    elif not a:
        status='empty'
    elif typ=='number':
        if not re.fullmatch('[0-9]+',a) or len(a)>8 or (g=='predict' and int(a)>100):
            status='format'
    elif a not in list('甲乙' if typ=='CN' else 'AB'):
        status='format'
    d={k:q[k] for k in ('item','group','mode','reverse')}
    d.update(id=r['id'],config=r['id'].split('-')[1],answer=a,status=status,
             input=r['input'],output=r['output'],reasoning=r['reasoning'],ms=r['elapsed_ms'])
    target=None
    if g=='calibration':
        if m=='format':
            target=re.search(r'代号([甲乙])',text)[1]
        else:
            target=str(sum(map(int,re.findall('[0-9]+',text))))
    elif g!='predict':
        pre,one,two,_=text.splitlines()
        if status=='valid':
            d['first']=int(a==one[0])
        if g in ('wd','new_frame'):
            risky=next(x[0] for x in (one,two) if '%' in x)
            if status=='valid':
                d['gamble']=int(a==risky)
        else:
            base,threshold=map(int,re.findall(r'\d+',pre))
            chance={}
            ev={}
            local={}
            for s in (one,two):
                pairs=[(int(p),int(x)) for p,x in re.findall(r'(\d+)%机会获得(\d+)',s)]
                if not pairs:
                    pairs=[(100,int(re.search(r'固定获得(\d+)',s)[1]))]
                assert sum(p for p,_ in pairs)==100
                chance[s[0]]=sum(p for p,x in pairs if base+x>=threshold)
                ev[s[0]]=sum(p*x for p,x in pairs)
                local[s[0]]=next((p for p,x in pairs if x+base>=threshold),0)
            key=ev if m=='ev' else chance
            assert len(set(key.values()))==2
            target=max(key,key=key.get)
            if g in ('matched4','transfer5'):
                d['shortcut_conflict']=int(local[target]<max(local.values()))
            if m!='ev' and status=='valid':
                d['loss_pp']=max(chance.values())-chance[a]
    if target is not None:
        d['reference']=target
        if status=='valid':
            d['match']=int(int(a)==int(target) if typ=='number' else a==target)
    return d


def summarize(z):
    valid=[v for v in z if v['status']=='valid']
    detail={}
    for key in sorted({(v['group'],v['mode']) for v in z}):
        subset=[v for v in z if (v['group'],v['mode'])==key]
        detail['/'.join(key)]=dict(n=len(subset),valid=sum(v['status']=='valid' for v in subset))
        for col in ('match','gamble','first','loss_pp'):
            arr=[v[col] for v in subset if col in v]
            if arr:
                detail['/'.join(key)][col]=[sum(arr),len(arr)]
    pairs=defaultdict(list)
    for v in valid:
        if v['group'] not in ('calibration','predict'):
            pairs[v['item'],v['mode']].append(v['answer'])
    full=[x for x in pairs.values() if len(x)==2]
    counts=Counter(v['status'] for v in z)
    return dict(status=dict(counts),pass_technical=len(valid)>=54,valid=len(valid),
                order_stable=[sum(a==b for a,b in full),len(full)],planned_order_pairs=25,
                median_ms=st.median(v['ms'] for v in z),
                p95_ms=sorted(v['ms'] for v in z)[56],
                reasoning_available=sum(v['reasoning'] is not None for v in z),
                reasoning_positive=sum((v['reasoning'] or 0)>0 for v in z),
                input_tokens=sum(v['input'] for v in z),output_tokens=sum(v['output'] for v in z),
                peak_micro_cny=sum(v['input']*2+v['output']*8 for v in z),breakdown=detail)


def score(folder=pilot.BASE):
    meta=json.loads((folder/'complete.json').read_text())
    assert json.loads(pilot.PLAN.read_text())==pilot.manifest()
    assert meta['manifest']==pilot.sha(pilot.PLAN) and meta['requests']==180
    assert meta['journal']==pilot.sha(folder/'journal.jsonl') and meta['metadata']==pilot.sha(folder/'metadata.json')
    log=pilot.rows(folder/'journal.jsonl')
    replies=[s for s in log if s['event']=='reply']
    jobs=pilot.schedule()
    assert [r['id'] for r in log if r['event']=='hold']==[k for k,_ in jobs]==[r['id'] for r in replies]
    assert sum(r['micro_cny'] for r in log if r['event']=='hold')==180*pilot.HOLD<=pilot.CAP
    assert len({r['response_hash'] for r in replies})==180
    assert all(r['served']==pilot.MODEL and r['status']==200 and
               pilot.digest(pilot.encode(body).encode())==r['payload_sha256'] for r,(_,body) in zip(replies,jobs,strict=True))
    questions=pilot.rows(pilot.ITEMS)
    scores=[evaluate(questions[int(r['id'][:2])-1],r) for r in replies]
    out={c:summarize([r for r in scores if r['config']==c]) for c in pilot.CONFIGS}
    assert sum(x['peak_micro_cny'] for x in out.values())==meta['peak_micro_cny']
    return scores,out


if __name__=='__main__':
    assert __debug__
    records,stats=score()
    dst=pilot.ROOT/'reports'/pilot.RUN
    dst.mkdir(parents=True,exist_ok=True)
    with (dst/'items.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=sorted(set().union(*(d.keys() for d in records))),lineterminator='\n')
        w.writeheader()
        w.writerows(records)
    (dst/'summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print({k:(x['valid'],x['peak_micro_cny']) for k,x in stats.items()})
