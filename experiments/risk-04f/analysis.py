"""Audit first, then summarize paired responses. No network, no inference from missing answers."""
import csv, json, re
from collections import defaultdict, Counter
from itertools import product
import numpy as np
from design import BASE,HOLD,CAP,LIMIT,MODEL,load,shab,SEED
from verify import validate,HASH
from collect import RAW,settle,eligible

OUT=BASE.parents[1]/'reports'/'risk-04f'
def status(a):
    if not a:return 'unsent'
    if a.get('error'):return 'error'
    if a.get('finish')=='length':return 'length'
    if a.get('done') and a.get('finish')=='stop' and a.get('answer','').strip() in ('甲','乙'):
        return 'valid'
    return 'format'

def bind(q,a):
    r=dict(q,a=a,status=status(a))
    r['value']=int(a['answer'].strip()==q['X']) if r['status']=='valid' else None
    return r

def audit(raw=RAW):
    qs=validate()
    start,=load(raw/'start.json')
    end,=load(raw/'end.json')
    assert (start['plan'],start['limit'],start['cap'],start['hold'])==(HASH,LIMIT,CAP,HOLD)
    holds=load(raw/'holds.jsonl')
    got=load(raw/'answers.jsonl')
    by={a['seq']:a for a in got}
    assert len(got)==len(holds)==len(by)==end['sent']==end['recorded']<=len(qs)
    assert sum(a['micro_cny'] for a in got)==end['micro_cny']<=LIMIT
    seen=set()
    for i,h in enumerate(holds,1):
        q=qs[i-1]
        a=by[i]
        assert h['seq']==i and eligible(h['utc']) and h['reserved']==HOLD
        assert h['payload_hash']==q['payload_hash']
        if a.get('error'):
            assert a['micro_cny']==HOLD
            continue
        assert a['model']==MODEL and eligible(a['start_utc']) and a['payload_hash']==q['payload_hash']
        assert a['response_hash'] not in seen and shab(a['reasoning_content'].encode())==a['reasoning_sha256']
        seen.add(a['response_hash'])
        before=a['micro_cny']
        settle(a)
        assert a['micro_cny']==before
    return [bind(q,by.get(q['seq'],{})) for q in qs],end

def savecsv(path,ds):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(ds[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(ds)

def literal(s):
    fence='~'*max([3]+[1+len(m) for m in re.findall('~+',s)])
    return fence+'text\n'+re.sub(r'[ \t]+(?=\n|$)','',s)+'\n'+fence
from verify import targets

def pick(r):return '?' if r['value'] is None else 'YX'[r['value']]
def grouped(rows):
    sets={}
    for r in rows:
        if r['module']!='core':continue
        key=tuple(r[k] for k in ('item','layout','history','role'))
        if key not in sets:
            d={k:r[k] for k in ('family','item','layout','history','role','X','first','wording','person')}
            d['S']=targets(r)['S']
            sets[key]=d
        d=sets[key]
        code=r['condition']+r['variant']
        fav=(d['S']=='X')==(d['history']=='X')
        d[code+'_id']=r['seq']
        d[code]=int(r['value']==fav) if r['value'] is not None else None
    assert len(sets)==192
    return list(sets.values())

def contrast(ds,codes=('FC','FR','MC','MR')):
    lo=hi=0;vals=defaultdict(list)
    for r in ds:
        val=0
        for code in codes:
            sign=1 if code in ('FC','MR') else -1
            z=r[code]
            if z==None:lo+=min(0,sign);hi+=max(0,sign)
            else:lo+=sign*z;hi+=sign*z;val+=sign*z
        if all(r[k]!=None for k in codes):vals[r['item']].append(val)
    scores={i:float(np.mean(v))*100 for i,v in sorted(vals.items())}
    a=np.array(list(scores.values()))
    out=dict(n=len(ds),complete=sum(len(v) for v in vals.values()),bounds=[100*lo/len(ds),100*hi/len(ds)],items=scores)
    if len(a)==len(set(r['item'] for r in ds)) and len(a)>1:
        boots=np.random.default_rng(SEED).choice(a,(10000,len(a))).mean(axis=1)
        loo=(a.sum()-a)/(len(a)-1)
        out.update(pp=float(a.mean()),cluster95=np.percentile(boots,[2.5,97.5]).tolist(),loo=[float(loo.min()),float(loo.max())])
    return out
def overview(rows):
    ds=grouped(rows)
    result={}
    for t in 'DP':
        group=[d for d in ds if d['family']=='A' and d['role']==t]
        result[t]=dict(primary=contrast(group),F=contrast(group,('FC','FR')),
                       fixed_support=contrast([d for d in group if d['item']!=1]),
                       X=contrast([d for d in group if d['history']=='X']),
                       Y=contrast([d for d in group if d['history']=='Y']))
    return result,ds
def main():
    rs,end=audit()
    stats,pairs=overview(rs)
    stats['end']=end
    stats['status']=dict(Counter(r['status'] for r in rs))
    OUT.mkdir(exist_ok=True,parents=True)
    savecsv(OUT/'paired.csv',pairs)
    (OUT/'summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(end,stats['status'],stats['D']['primary'])
if __name__=='__main__':main()
