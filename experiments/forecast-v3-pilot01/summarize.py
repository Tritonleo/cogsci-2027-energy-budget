"""Pilot descriptives only. Experimental units are the two fictional pairs."""
import csv
from decimal import Decimal
from audit import OUT, audit
from questions import write

def export(name,records):
    with (OUT/name).open('w',newline='',encoding='utf-8') as handle:
        csvout=csv.DictWriter(handle,fieldnames=list(records[0]),lineterminator='\n')
        csvout.writeheader()
        csvout.writerows(records)

def summarize():
    rows=audit()
    write(rows)
    groups=[]
    contrasts=[]
    for arm in ('low','high'):
        for task in ('forecast','checks','all'):
            block=[r for r in rows if r['arm']==arm and (task=='all' or ((r['task']=='forecast')==(task=='forecast')))]
            def total(key):
                return sum(r[key] or 0 for r in block)
            group=dict(arm=arm,task=task,requests=len(block),valid=total('valid'),
                       checks=sum(r['check_key'] is not None for r in block),correct=total('correct'),
                       input=total('prompt_tokens'),hits=total('cache_hit_tokens'),output=total('completion_tokens'),
                       reasoning=total('reasoning_tokens'),peak_cny=Decimal(total('peak_micro_cny'))/1000000,
                       offpeak_cny=sum(Decimal(r['estimated_off_peak_cny'] or '0') for r in block),
                       max_output=max((r['completion_tokens'] or 0 for r in block),default=0),
                       longest_ms=max((r['elapsed_ms'] for r in block),default=0))
            print(*group.values())
            groups.append(group)
        for domain in ('risk','number'):
            by={r['id'].split('-')[0]:r['value'] for r in rows if r['arm']==arm and r['domain']==domain}
            def difference(x,y):
                return by[x]-by[y] if by.get(x)!=None and by.get(y)!=None else None
            result=dict(arm=arm,domain=domain,**{k:by.get(k) for k in ['F1','F2','F3','F4','R1','R2','C1','C2']},
                        f1_minus_f2=difference('F1','F2'),f3_minus_f4=difference('F3','F4'),
                        f1_minus_c1=difference('F1','C1'),f4_minus_c2=difference('F4','C2'))
            print(*result.values())
            contrasts.append(result)
    export('cost.csv',groups)
    export('pairs.csv',contrasts)

if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required')
    summarize()
