"""Independent checks from public, de-identified CSVs. Python standard library only."""
from pathlib import Path
from collections import Counter
from decimal import Decimal
import csv
import json
import hashlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
INPUT=ROOT/'reports/risk-05-k-distance/data'
OUT=ROOT/'reports/risk-05-k-v5-pilot/data'


def records(fn):
    with fn.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))


def check():
    if not __debug__:
        raise RuntimeError('Assertions required')
    for fn in (HERE/'freeze.sha256',OUT.parent/'results.sha256'):
        for row in fn.read_text().splitlines():
            digest,name=row.split('  ',1)
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    msgs=[json.loads(x) for x in (INPUT/'messages.jsonl').read_text(encoding='utf8').splitlines()]
    theoretical=records(INPUT/'predictions.csv')
    rules=[dict(zip(theoretical[0][1:],row[1:])) for row in theoretical[1:4]]
    plan=records(INPUT/'plan.csv')[1:]
    data=records(OUT/'observations.csv')[1:]
    items=records(OUT/'items.csv')[1:]
    costs=records(OUT/'costs.csv')[1:]
    report=json.loads((OUT/'summary.json').read_text(encoding='utf8'))
    assert len(plan)==len(items)==len(msgs)==32 and len(costs)==len(data)==64
    total=peak=estimated=Decimal(0)
    matrix={p:{} for p in ['DS','K']}
    statuses={p:{} for p in matrix}
    labels={'unsent':'未发','unsettled':'未决','format':'格式错','stop':'有效','length':'截断'}
    missing=False
    for n,(row,m) in enumerate(zip(data,costs),1):
        num,slot,p,k,model,state,answer,start,end,i,o,c,w,thinking=row
        pos=(n-1)//2
        assert int(num)==n and int(slot)==pos+1
        assert p==('DS' if n%4 in [1,0] else 'K')
        assert n==int(m[0]) and m[1:4]==[slot,p,k] and m[4]==labels[state]
        assert m[5:12]==[start,end,i,o,c,w,thinking]
        msg=msgs[pos]
        assert k==msg['id']==plan[pos][1]==items[pos][1]
        assert items[pos][-2:]==[msg['system'],msg['prompt']]
        assert items[pos][(8 if p=='DS' else 10):][:2]==[answer,labels[state]]
        assert k not in matrix[p]
        matrix[p][k]=answer
        statuses[p][k]=state
        published=Decimal(m[14])
        if state=='unsent':
            assert published==0 and not m[16] and not m[13] and answer=='-'
            missing=True
        else:
            assert not missing
            hold=Decimal('0.139264' if p=='DS' else '1.167360')
            assert Decimal(m[12])==hold and Decimal(m[16])==total+hold
            peak=max(peak,total+hold)
            if state=='unsettled':
                assert published==hold and not m[13]
                missing=True
            else:
                i,o,c=map(Decimal,[i,o,c])
                rate_in,rate_out,read=map(Decimal,('1','4','0.02') if p=='DS' else ('13','68','1.30'))
                price=((i-c)*rate_in+c*read+o*rate_out)/1000000
                assert price==Decimal(m[13])
                estimated+=price
                assert published==(i*rate_in+o*rate_out)*(2 if p=='DS' else 1)/1000000
                assert price<=published<=hold
        total+=published
        assert Decimal(m[15])==total
    meta=report['closure']
    assert peak<=10 and int(peak*10**6)==meta['peak_micro'] and int(total*10**6)==meta['upper_micro']
    assert estimated*10**8==report['money']['total']['estimated_1e8']
    assert Decimal(costs[23][15])==Decimal('4.282448')
    valid=[k for k in matrix['K'] if k[0] in 'PW']
    category={row[0]:row[-1] for row in records(INPUT/'local_steps.csv')[1:]}
    assert Counter(category.values())=={'距离冲突':7,'断开':1,'对数冲突':8,'一致':8}
    for p,s in matrix.items():
        sub=report['by'][p]
        assert s==sub['answers']
        checks=sum(s[k]==ref for _,k,_,_,ref,_ in plan if k.startswith('J'))
        reps=sum(s[k]==s[rep] and s[k]!='-' for _,k,rep,*rest in plan if rep)
        target=''.join(s[k] for k in ('WE00','WF00','WE10','WF10'))
        assert sub['checks']==checks and sub['repeats']==reps and ''.join(sub['endpoint'])==target
        quality=checks==4 and reps>=3 and '-' not in s.values()
        assert quality==sub['quality']
        assert sub['eligible_pattern']==(quality and meta['stop']=='complete' and target=='甲丙乙乙'
              and s['RWE00']=='甲' and s['RWF00']=='丙')
        for row in records(OUT/'task_blocks.csv')[1:]:
            if row[0]!=p:continue
            group=[k for k in valid if k[0]==('P' if row[1]=='自由预测' else 'W')
                   and row[2] in (category[k],'合计')]
            assert int(row[3])==len(group)
            assert list(map(int,row[4:9]))==[sum(statuses[p][k]==a for k in group)
                            for a in ['stop','length','format','unsettled','unsent']]
            assert list(map(int,row[-3:]))==[sum(s[k]==r[k] for k in group) for r in rules]
    for row in records(OUT/'contrasts.csv')[1:]:
        a,b=row[3:5]
        display=lambda p,k:matrix[p][k] if matrix[p][k]!='-' else labels[statuses[p][k]]
        assert row[5:]==[r[a]+'→'+r[b] for r in rules]+[display(p,a)+'→'+display(p,b) for p in matrix]
    print('PASS. Files, 64 slots, 12 pairs, all task blocks, quality gates and expenses independently verified.')
    print('Usage estimate',estimated,'CNY. Conservative total',total,'CNY. Peak including reserve',peak,'CNY.')


if __name__=='__main__':
    check()
