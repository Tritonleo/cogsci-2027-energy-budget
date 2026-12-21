"""Exploratory only. No model responses generated. Run after summarize.py."""
import csv
import re
from collections import Counter
from itertools import product
from audit import OUT, HERE
from summarize import export


def readfile(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def recode():
    out=[]
    for r in readfile(OUT/'items.csv'):
        if r['task']!='forecast' or r['valid']!='True':
            continue
        msg=r['question']
        table={int(x):int(y) for x,y in re.findall(r'x = (\d+)%, y = (\d+)%',msg)}
        x=int(re.search(r'at x = (\d+)%',msg)[1])
        mean=int(re.search(r'four x values is (\d+)%',msg)[1])
        delta=mean-sum(table.values())/len(table)
        same,mirror=(table[ix]+delta for ix in (x,100-x))
        val=int(r['value'])
        hits=[str(i) for i,v in table.items() if v+delta==val]
        label={(True,True):'ambiguous',(True,False):'same',(False,True):'complement',
               (False,False):'other'}[(same==val,mirror==val)]
        out.append(dict(seq=r['seq'],id=r['id'],arm=r['arm'],x=x,other_x=100-x,delta=delta,
                        same=same,complement=mirror,actual=val,match=label,
                        all_matching_x=' or '.join(hits)))
    export('row_match.csv',out)
    print('Post hoc matches:',Counter(r['match'] for r in out))
    for domain,arm in product(('risk','number'),('low','high')):
        print(domain,arm,Counter(r['match'] for r in out if r['arm']==arm and r['id'].endswith(domain)))
    # Sorted displays confound the complementary x with the reversed list index.
    print('Nonunique across all four possible rows:',[(r['id'],r['arm']) for r in out if ' or ' in r['all_matching_x']])


def old_measure():
    # Recompute v3 sensitivities by matched sign differences on the DRAFT 512 prompts.
    examples=readfile(OUT.parent/'forecast-v3'/'B_key.csv')
    rows=[r for r in examples if r['id'].startswith('B-')]
    assert len(rows)==512
    out=[]
    for i,d in product(range(8),('number','risk')):
        sel={(int(r['k']),int(r['s']),int(r['g']),int(r['p'])):r for r in rows
             if r['block']==str(i) and r['domain']==d}
        assert len(sel)==32
        for alg in ('same','complement','mean'):
            def forecast(k,s,g,p):
                if alg=='mean': return float(sel[k,s,g,p]['mean'])
                j=p if alg=='same' else 100-p
                return float(sel[k,s,g,j]['additive'])
            lev=sum(forecast(k,s,1,p)-forecast(k,s,-1,p) for k,s,g,p in sel if g==1)/(16*20)
            u=[]
            for k in (0,1):
                ab=aa=0
                for g,p in product((-1,1),(30,40,60,70)):
                    a=float(sel[k,1,g,p]['source'])-float(sel[k,-1,g,p]['source'])
                    b=forecast(k,1,g,p)-forecast(k,-1,g,p)
                    ab+=a*b
                    aa+=a*a
                u.append(ab/aa)
            out.append(dict(block=i,domain=d,rule=alg,U1=u[0],U2=u[1],U=sum(u)/2,B=lev))
    print('Old score predictions:',out[:3])
    export('old_score_check.csv',out)


if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required')
    recode()
    old_measure()
