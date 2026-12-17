"""Repeated-question comparisons specified in README. No model client."""
import csv
from collections import Counter
from decimal import Decimal
from itertools import product,combinations
from statistics import mean
from audit import OUT,audit
from design import DOMAINS,FORMATS,TABLES,ORDERS,bank

RULES=('specified','second','complement','penultimate','reverse','mean')
def save(filename,rows):
    if not rows: return
    with (OUT/filename).open('w',newline='') as handle:
        f=csv.DictWriter(handle,fieldnames=rows[0].keys(),lineterminator='\n')
        f.writeheader()
        for r in rows:f.writerow({k:round(v,9) if type(v)==float else v for k,v in r.items()})

def inside(x):
    return sum(abs(i-j) for i,j in combinations(x,2))

def differences(x,y):
    assert len(x)==len(y)==3
    w=inside(x)+inside(y)
    c=sum(abs(i-j) for i in x for j in y)
    # Integer statistic in units 1/18 pp for exact enumeration.
    return w,c,2*c-3*w

def distribution(x,y):
    weights=Counter()
    for bits in product((False,True),repeat=3):
        a,b=zip(*[(v,u) if mask else (u,v) for u,v,mask in zip(x,y,bits,strict=True)])
        weights[differences(a,b)[2]]+=1
    return weights

def combine(hist,next_hist):
    new=Counter()
    for a,na in hist.items():
        for b,nb in next_hist.items():new[a+b]+=na*nb
    return new

def summarize(rows):
    idx={(r['table'],r['domain'],r['wording'],r['order'],r['repeat']):r for r in rows}
    answers={}
    rep=[]
    for q in bank():
        key=tuple(q[f] for f in ('table','domain','wording','order'))
        v=[idx.get(key+(j,),{}).get('value') for j in (1,2,3)]
        full=None not in v
        if full: answers[key]=v
        rep.append(dict(id=q['id'],first=v[0],second=v[1],third=v[2],
                        unanimous=(len(set(v))==1 if full else None),
                        within=(inside(v)/3 if full else None)))
    save('repeats.csv',rep)
    print('identical triples',sum(v['unanimous'] is True for v in rep),'complete',len(answers))
    contrasts=[]
    total=[]
    for operation in ('order','wording'):
        hist=Counter({0:1})
        observed=0
        pairs=[]
        for t,d,third in product(TABLES,DOMAINS,FORMATS if operation=='order' else ORDERS):
            if operation=='order':
                ks=[(t,d,third,o) for o in ('second','first')]
            else:
                ks=[(t,d,w,third) for w in ('same','opposite')]
            if any(k not in answers for k in ks):continue
            a,b=[answers[k] for k in ks]
            w,c,num=differences(a,b)
            observed+=num
            hist=combine(hist,distribution(a,b))
            pairs.append(dict(operation=operation,table=t,domain=d,held=third,
                              before=' '.join(map(str,a)),after=' '.join(map(str,b)),
                              within=w/6,across=c/9,extra=num/18,signed=mean(b)-mean(a)))
        contrasts.extend(pairs)
        if pairs:
            tail=sum(count for z,count in hist.items() if z>=observed)
            n=sum(hist.values())
            assert n==8**len(pairs)
            for d in ['both',*DOMAINS]:
                subset=[r for r in pairs if d=='both' or r['domain']==d]
                if subset:
                    total.append(dict(operation=operation,domain=d,groups=len(subset),
                          **{name:mean(r[name] for r in subset) for name in ('within','across','extra','signed')},
                          right_tail=tail if d=='both' else '',space=n if d=='both' else '',
                          p=(tail/n if d=='both' else ''),p_holm=''))
    tests=sorted([t for t in total if t['domain']=='both'],key=lambda r:r['p'])
    if len(tests)==2:
        tests[0]['p_holm']=min(1,2*tests[0]['p'])
        tests[1]['p_holm']=max(tests[0]['p_holm'],tests[1]['p'])
    save('contrasts.csv',contrasts)
    save('effects.csv',total)
    scores=[]
    for d,w,o in product(DOMAINS,FORMATS,['both',*ORDERS]):
        block=[r for r in rows if r['domain']==d and r['wording']==w and (o=='both' or r['order']==o) and r['valid']]
        if not block: continue
        summary=dict(domain=d,wording=w,order=o,n=len(block))
        for k in RULES:
            summary[k+'_exact']=sum(r[k]==r['value'] for r in block)
            summary[k+'_mae']=mean(abs(r[k]-r['value']) for r in block)
        summary['other']=sum(r['exact']=='other' for r in block)
        scores.append(summary)
    save('rules.csv',scores)
    costs=[]
    for j in ('all',1,2,3):
        subset=[r for r in rows if j=='all' or r['repeat']==j]
        if not subset:continue
        costs.append(dict(repeat=j,n=len(subset),valid=sum(r['valid'] for r in subset),
                **{k:sum(r[k] or 0 for r in subset) for k in ('prompt_tokens','cache_hit_tokens','completion_tokens','reasoning_tokens')},
                max_output=max(r['completion_tokens'] or 0 for r in subset),
                longest_ms=max(r['elapsed_ms'] for r in subset),
                peak_upper_cny=Decimal(sum(r['peak_micro_cny'] or 331776 for r in subset))/1000000,
                estimate_cny=sum(Decimal(r['estimated_cny'] or '0') for r in subset)))
    save('cost.csv',costs)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    summarize(audit())
