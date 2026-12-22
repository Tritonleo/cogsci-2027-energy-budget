"""Blind transport audit and immutable manifests. Never dispatch or score any answer."""
import argparse
import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
import collect_e2 as c

BAD = re.compile(rb'sk-[a-zA-Z0-9_-]{16,}|gh[pousr]_[a-zA-Z0-9_]{20,}|github_pat_[a-zA-Z0-9_]{20,}|Bearer [A-Za-z0-9_-]{17,}',re.I)
OUT=c.BASE.parents[1]/'reports'/'risk-05-e2'


def require(ok,message):
    if not ok:raise ValueError(message)


def sha_file(path):
    with path.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()


def check_cap(holds,answers):
    events=[]
    for key,h in holds.items():
        events.append((datetime.fromisoformat(h['utc']),h['micro_cny']))
        r=answers.get(key)
        if r:
            events.append((datetime.fromisoformat(r['end']),r['micro_cny']-h['micro_cny']))
            require(h['utc']<=r['begin']<=r['end'],'Unexpected clock order')
    exposure=peak=0
    for _,change in sorted(events):
        exposure+=change
        peak=max(peak,exposure)
        require(0<=exposure<=c.LIMIT,'Budget invariant')
    return exposure,peak


def verify_stage(k,plan,holds,answers,ids):
    offsets=Counter()
    issues=Counter()
    by_model=Counter()
    errors=Counter()
    transport=[]
    cache=0
    reported=0
    response_count=0
    unknown=0
    for (name,t),r in answers.items():
        if name!=k:continue
        fn=f"{k}-frames-{(int(t[3:])-1)//32:02d}.gz"
        require(r['frame']==fn and r['offset']==offsets[fn] and r['size']>0,t)
        with (c.RAW/fn).open('rb') as stream:
            stream.seek(r['offset'])
            raw=gzip.decompress(stream.read(r['size']))
        offsets[fn]+=r['size']
        require(c.sha(raw)==r['raw_sha256'] and not BAD.search(raw) and not BAD.search(c.encode(r)),t)
        if r.get('error'):
            issues[r['error']]+=1
            require(r['micro_cny']==c.HOLD[k],t)
            unknown+=r['micro_cny']
            errors[str(r.get('http'))]+=1
        else:
            check=dict(begin=r['begin'],end=r['end'])
            c.parse(k,check,raw)
            require(all(r[field]==check[field] for field in check),t)
            require(r['sent'] and r['http']==200,t)
            issues[r['finish']]+=1
            by_model.update(r['models'])
            cache+=r['usage'].get('prompt_cache_hit_tokens') or 0
            if k=='DS':
                u=r['usage']
                factor=1 if all(c.allowed(k,r[x]) for x in ('begin','end')) else 2
                reported+=factor*(100*u['prompt_tokens']-98*(u.get('prompt_cache_hit_tokens') or 0)+400*u['completion_tokens'])
            else:
                reported+=c.Decimal(str(r['usage']['cost']))
        for identity in r.get('response_ids',[]):
            require(identity not in ids,t)
            ids.add(identity)
            response_count+=1
    stages={name for name,t in holds}
    require({f.name:f.stat().st_size for f in c.RAW.glob(k+'-frames-*.gz')}==dict(offsets),'Frame inventory')
    for p in plan:
        t=p['ticket']
        key=k,t
        r=answers.get(key,{})
        status='sent' if r.get('sent') else ('unsettled' if key in holds and not r else 'unsent')
        u=r.get('usage') or {}
        transport.append(dict(ticket=t,configuration=k,error=r.get('error',''),http=r.get('http',''),
            done=int(r.get('done',False)),dispatch=status,input_tokens=u.get('prompt_tokens',''),
            output_tokens=u.get('completion_tokens',''),
            reasoning_tokens=(u.get('completion_tokens_details') or {}).get('reasoning_tokens',''),
            assumed_micro_cny=r.get('micro_cny',holds.get(key,{}).get('micro_cny',0))))
    require(k in stages and len(transport)==len(plan),'Missing stage')
    summary=dict(conf=k,planned=len(plan),archived=sum(issues.values()),dispatch=Counter(t['dispatch'] for t in transport),
       finishes=issues,errors_http=errors,responses=response_count,route=by_model,
       known_cny=round(float(reported)/1e8 if k=='DS' else float(reported)*7.1782/1.0707,6),
       api_usd=str(reported) if k=='Q' else None,cache_hit=cache,failed_hold_cny=unknown/1e6,
       reserved_cny=sum(r['assumed_micro_cny'] for r in transport)/1e6)
    return summary,transport


def freeze(k):
    files=sorted(c.RAW.glob(k+'-frames-*.gz'))+[c.RAW/f'{k}-{name}.jsonl' for name in ('holds','answers')]
    for f in files:
        require(f.is_file() and not f.is_symlink() and f.stat().st_size<100*1024*1024,'Archive size or path')
    data=''.join(f"{sha_file(f)}  e2-data/{f.name}\n" for f in files).encode()
    target=c.BASE/f'archive-{k}.sha256'
    if target.exists():
        require(target.read_bytes()==data,'Archive already present with different hashes')
    else:
        with target.open('xb') as f:f.write(data)


def main():
    if not __debug__:raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['seal-DS','seal-Q','transport'])
    action=parser.parse_args().action
    with c.exclusive(c.BASE):
        plan=c.verify()
        hs,ans,upper=c.recover(c.RAW,plan)
        used,peak=check_cap(hs,ans)
        require(used==upper,'Totals disagree')
        rows=[]
        ids=set()
        receipt={'budget_cny':c.LIMIT/1e6,'upper_cny':used/1e6,'peak_cny':peak/1e6}
        for k in ('DS','Q'):
            if action=='seal-DS' and k=='Q':continue
            require(all((k,p['ticket']) in ans for p in plan),'Still collecting')
            if action=='transport':require((c.BASE/f'archive-{k}.sha256').exists(),'Must seal before reporting')
            receipt[k],group=verify_stage(k,plan,hs,ans,ids)
            freeze(k)
            rows.extend(group)
        print(json.dumps(receipt,ensure_ascii=False,indent=2))
        if action=='transport':
            OUT.mkdir(parents=True,exist_ok=True)
            with (OUT/'transport.csv').open('w',encoding='utf8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            (OUT/'transport.json').write_bytes(c.encode(receipt)+b'\n')


if __name__=='__main__':main()
