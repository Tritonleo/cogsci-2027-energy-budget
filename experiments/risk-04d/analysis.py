"""Audit first, then summarize paired responses. No network, no inference from missing answers."""
import csv, json, re
from collections import defaultdict, Counter
from itertools import product
import numpy as np
from design import BASE,HOLD,CAP,LIMIT,MODEL,load,shab,SEED
from verify import validate,HASH
from collect import RAW,settle,eligible

OUT=BASE.parents[1]/'reports'/'risk-04d'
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

def pick(r):
    return '?' if r['value'] is None else 'YX'[r['value']]
def matchkey(q):
    return q['item'],q['layout'],q['history'],q['grant']
def blocks(rows):
    groups=defaultdict(dict)
    for r in rows:
        if r['module']=='core':groups[matchkey(r)][r['condition'],r['role']]=r
    ds=[]
    for key,gp in sorted(groups.items()):
        i,v,h,g=key
        for t in 'LH':
            fav='X' if t=='L' else 'Y'
            d=dict(item=i,layout=v,history=h,grant=g,level=t,fav=fav,conflict=h!=fav,
               **{k:gp['F'+t,'D'][k] for k in ('wording','first','X','line')})
            lo=hi=0
            for c,r in product('BMF','PD'):
                q=gp[c if c=='B' else c+t,r]
                d[c+r+'_id']=q['seq']
                z=None if q['value'] is None else int(pick(q)==fav)
                d[c+r]=z
                if c!='B':
                    sign=1 if (r=='D')==(c=='F') else -1
                    lo+=min(0,sign) if z is None else sign*z
                    hi+=max(0,sign) if z is None else sign*z
            d.update(lo=lo,hi=hi,delta=lo if hi==lo else None)
            ds.append(d)
    assert len(ds)==192 and sum(q['conflict'] for q in ds)==96
    return ds

def summarize(ds):
    out={'n':len(ds),'bounds':[float(np.mean([d[x] for d in ds])*100) for x in ('lo','hi')]}
    valid=[r for r in ds if r['delta'] is not None]
    out['complete']=len(valid)
    if not valid:return out
    out['cells']={k:sum(r[k] for r in valid) for k in ('MP','FP','MD','FD')}
    by={i:float(np.mean([r['delta'] for r in valid if r['item']==i])*100) for i in sorted(set(q['item'] for q in valid))}
    x=np.array(list(by.values()))
    out.update(item_pp=by,main_pp=float(x.mean()))
    if len(by)>1:
        boots=np.random.default_rng(SEED).choice(x,(10000,len(x))).mean(axis=1)
        loo=(x.sum()-x)/(len(x)-1)
        out.update(cluster95=np.percentile(boots,[2.5,97.5]).tolist(),loo=[float(loo.min()),float(loo.max())])
    return out

def overview(rows):
    ds=blocks(rows)
    con=[d for d in ds if d['conflict']]
    stats=dict(primary=summarize(con),aligned=summarize([d for d in ds if not d['conflict']]))
    for k in ('grant','level','X','first','wording','line'):
        stats[k]={v:summarize([d for d in con if d[k]==v]) for v in sorted({q[k] for q in con})}
    if all('main_pp' in a for a in stats['grant'].values()):
        stats['moderation_pp']=stats['grant'][1]['main_pp']-stats['grant'][0]['main_pp']
    stats['status']=Counter(r['status'] for r in rows)
    stats['check']=Counter(('?' if pick(r)=='?' else 'yes' if pick(r)==r['fav'] else 'no') for r in rows if r['module']=='check')
    stats['repeat']=Counter(pick(rows[r['repeat_of']-1])+'->'+pick(r) for r in rows if r['module']=='repeat')
    return stats,ds

def results():
    rows,end=audit()
    stats,ds=overview(rows)
    stats['end']=end
    OUT.mkdir(exist_ok=True,parents=True)
    savecsv(OUT/'blocks.csv',ds)
    (OUT/'summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(stats['end'],stats['status'],stats['primary'],stats['check'],stats['repeat'])
if __name__=='__main__':results()
