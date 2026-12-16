"""Pre-planned comparisons. No API traffic."""
import csv
from decimal import Decimal
from itertools import product
from collections import Counter
from statistics import mean
from audit import OUT,audit
from design import ARMS,DOMAINS,FORMATS,TABLES,ORDERS

RULES=('specified','complement','position','mean')
FIELDS=('A_original','A_swapped','B_original','B_swapped')
def save(name,rows):
    with (OUT/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def errors(rows):
    ys=[r for r in rows if r['valid']]
    result=dict(n=len(ys))
    for rule in RULES:
        result[rule+'_mae']=mean(abs(r['value']-r[rule]) for r in ys) if ys else None
        result[rule+'_exact']=sum(r['value']==r[rule] for r in ys)
    return result

def analyze(rows):
    index={(r['domain'],r['wording'],r['arm'],r['table'],r['order']):r for r in rows}
    groups=[]
    pairs=[]
    for d,w,a in product(DOMAINS,FORMATS,ARMS):
        keys=dict(domain=d,wording=w,arm=a)
        cells=[index.get((d,w,a,t,o)) for t,o in product(TABLES,ORDERS)]
        values=[r['value'] if r else None for r in cells]
        def diff(i,j):
            return values[i]-values[j] if values[i]!=None and values[j]!=None else None
        stats=errors([c for c in cells if c])
        best=''
        if stats['n']==4:
            low=min(stats[r+'_mae'] for r in RULES)
            best='+'.join(r for r in RULES if stats[r+'_mae']==low)
        groups.append(dict(**keys,**dict(zip(FIELDS,values)),**stats,best=best,
            swap_A=diff(1,0),swap_B=diff(3,2),change_original=diff(2,0),change_swapped=diff(3,1)))
        for k,t in enumerate(TABLES):
            o,s=cells[2*k:2*k+2]
            resolved=(s and o and o['valid'] and s['valid'])
            eligible=bool(resolved and o['value']==o['complement'])
            hit='incomplete'
            if resolved:
                hit='neither'
                if eligible:
                    hit=next((j for j in ('complement','position') if s['value']==s[j]),'neither')
                else: hit='not_shared_prediction'
            pairs.append(dict(**keys,table=t,old=values[2*k],swapped=values[2*k+1],
                              difference=diff(2*k+1,2*k),eligible=eligible,outcome=hit))
    save('groups.csv',groups)
    save('pairs.csv',pairs)
    tests=[]
    for w in FORMATS:
        for d in ['both',*DOMAINS]:
            filt=lambda r:r['wording']==w and (d=='both' or r['domain']==d)
            subset=[r for r in rows if filt(r) and r['order']=='swapped']
            match=[r for r in pairs if filt(r) and r['eligible']]
            tests.append(dict(wording=w,domain=d,**errors(subset),joint_hit_original=len(match),
                         **{'after_'+j:sum(r['outcome']==j for r in match) for j in ('complement','position','neither')}))
    save('swapped.csv',tests)
    costs=[]
    for arm in [*ARMS,'both']:
        block=[r for r in rows if r['arm']==arm or arm=='both']
        def total(k):return sum(r[k] or 0 for r in block)
        costs.append(dict(arm=arm,sent=len(block),valid=total('valid'),
            input=total('prompt_tokens'),hits=total('cache_hit_tokens'),output=total('completion_tokens'),
            reasoning=total('reasoning_tokens'),peak_cny=Decimal(total('peak_micro_cny'))/1000000,
            offpeak_cny=sum(Decimal(r['estimated_off_peak_cny'] or '0') for r in block),
            max_output=max((r['completion_tokens'] or 0 for r in block),default=0),
            longest_ms=max((r['elapsed_ms'] for r in block),default=0)))
    save('cost.csv',costs)
    for w in FORMATS:
        sel=[r for r in pairs if r['wording']==w]
        print(w,'order changes',Counter(r['difference'] for r in sel),'eligible outcomes',Counter(r['outcome'] for r in sel))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    analyze(audit())
