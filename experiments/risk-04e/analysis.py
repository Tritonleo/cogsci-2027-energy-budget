"""Audit first, then summarize paired responses. No network, no inference from missing answers."""
import csv, json, re
from collections import defaultdict, Counter
from itertools import product
import numpy as np
from design import BASE,HOLD,CAP,LIMIT,MODEL,load,shab,SEED
from verify import validate,HASH
from collect import RAW,settle,eligible

OUT=BASE.parents[1]/'reports'/'risk-04e'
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

def contrast(pairs,subset,score):
    sub=[b for b in pairs if subset(b)]
    vals=defaultdict(list)
    lo=hi=0
    for b in sub:
        sign=score(b)
        for s,k in ((sign,'F'),(-sign,'M')):
            if b[k] is None:lo+=min(0,s);hi+=max(0,s)
            else:lo+=s*b[k];hi+=s*b[k]
        if b['F']!=None and b['M']!=None:vals[b['item']].append((b['F']-b['M'])*sign)
    means={i:float(np.mean(v))*100 for i,v in sorted(vals.items())}
    x=np.array(list(means.values()))
    out=dict(n=len(sub),complete=sum(map(len,vals.values())),bounds=[100*lo/len(sub),100*hi/len(sub)],items=means)
    if len(x)==6:
        boots=np.random.default_rng(SEED).choice(x,(10000,len(x))).mean(axis=1)
        loo=(x.sum()-x)/5
        out.update(pp=float(x.mean()),cluster95=np.percentile(boots,[2.5,97.5]).tolist(),loo=[float(loo.min()),float(loo.max())])
    return out

def overview(rows):
    z=defaultdict(dict)
    for r in rows:
        if r['module']=='core' and r['family']!='B':
            key=tuple(r[k] for k in ('family','item','variant','layout','history','role','first','X','wording'))
            z[key][r['condition']]=r
    pairs=[]
    for k,b in sorted(z.items()):
        s=dict(zip(('family','item','variant','layout','history','role','first','X','wording'),k))
        pairs.append(dict(s,F=b['F']['value'],M=b['M']['value'],F_id=b['F']['seq'],M_id=b['M']['seq']))
    result={}
    for t in 'DP':
        aa=[p for p in pairs if p['family']=='A' and p['role']==t]
        gg=[p for p in pairs if p['family']=='G' and p['role']==t]
        def sign(q,j):return (1 if q['variant'][j]=='X' else -1)
        result[t]=dict(primary=contrast(aa,lambda q:q['variant'][0]!=q['variant'][1],lambda q:sign(q,0)),
            probability=contrast(aa,lambda q:True,lambda q:2*sign(q,0)),
            retained=contrast(aa,lambda q:True,lambda q:2*sign(q,1)),
            guarantee=contrast(gg,lambda q:True,lambda q:2 if q['variant']=='G' else -2))
    return result,pairs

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
