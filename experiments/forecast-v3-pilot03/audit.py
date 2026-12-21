"""Independent verification of the request and answer logs. No network."""
import csv
from decimal import Decimal
from pathlib import Path
from datetime import datetime, timedelta
import re
import hashlib
import json

HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'reports'/HERE.name
RAW=HERE/'raw'
def read(p):
    return [json.loads(x) for x in p.read_text().splitlines()]
def digest(x):
    return hashlib.sha256(x).hexdigest()

def audit():
    qs={v['id']:v for v in read(HERE/'questions.jsonl')}
    todo=read(HERE/'schedule.jsonl')
    start,end=(read(RAW/(f+'.json'))[0] for f in ('start','end'))
    assert start['api']=='https://api.deepseek.com'
    for f in ('questions','schedule'):
        assert start[f+'_sha256']==digest((HERE/(f+'.jsonl')).read_bytes())
    log=read(RAW/'reservations.jsonl')
    recs=read(RAW/'answers.jsonl')
    assert len(log)==len(recs)==end['sent']<=48
    ans={a['seq']:a for a in recs}
    assert len(ans)==len(log) and len({(v['repeat'],v['id']) for v in log})==len(log)
    assert len(set(v['response_hash'] for v in recs if v.get('response_hash')))==sum(bool(v.get('response_hash')) for v in recs)
    samples=[]
    for n,r in enumerate(log,1):
        row=ans[n]
        assert r['seq']==n and all(row[k]==r[k]==todo[n-1][k] for k in ('arm','id','repeat'))
        assert r['arm']=='low'
        assert all(a['end_utc']<r['utc'] for a in recs if a['id']==r['id'] and a['seq']<n)
        q=qs[row['id']]
        # reconstruct bytes from the stored question and setting, excluding any scoring fields
        body={'model':'deepseek-flash','thinking':{'type':'enabled'},'reasoning_effort':r['arm'],
              'top_p':1,'stream':True,'stream_options':{'include_usage':True},'max_tokens':40960,
              'messages':[{'role':'system','content':q['system']},{'role':'user','content':q['prompt']}]}
        assert digest(json.dumps(body,separators=(',',':')).encode())==r['payload_sha256']==row['payload_sha256']
        assert 'reasoning_content' not in row
        assert r['hold_micro_cny']==331776
        assert datetime.fromisoformat(row['end_utc'])>=datetime.fromisoformat(row['start_utc'])>=datetime.fromisoformat(r['utc'])
        # Recreate worst-case cost at submission. Answers returned but not booked can only increase
        # the actual reservation, so run-time checks in collect.py are also required.
        cap=r['hold_micro_cny']+sum((a.get('peak_micro_cny',331776) if a['end_utc']<r['utc'] else 331776)
                                   for a in recs if a['seq']<n)
        assert cap<=5_000_000
        estimate=None
        if not row.get('error'):
            assert row['done'] and row['http']==200 and row['model']=='deepseek-flash'
            p,o,h=row['prompt_tokens'],row['completion_tokens'],row['cache_hit_tokens']
            assert 0<=o<=40960 and 0<p<=2048 and 0<=h<=p
            assert row['peak_micro_cny']==2*p+8*o<=331776
            # Thursday 17 December 2026, Beijing daytime rates per the provider's pricing page.
            local=[datetime.fromisoformat(row[k])+timedelta(hours=8) for k in ('start_utc','end_utc')]
            assert all(t.date().isoformat()=='2026-12-17' for t in local)
            rate=[2 if 9<=t.hour<12 or 14<=t.hour<18 else 1 for t in local]
            estimate=str((Decimal(p-h+4*o)+Decimal('0.02')*h)*max(rate)/1000000)
        raw=row['answer']
        valid=(not row.get('error') and row['finish']=='stop' and row.get('done') and
               re.fullmatch('[0-9]{1,3}',raw.strip()) is not None and int(raw.strip())<=100)
        value=int(raw.strip()) if valid else None
        table=[(int(a),int(b)) for a,b in re.findall(r'x = (\d+)%, y = (\d+)%',q['prompt'])]
        x=int(re.search(r'at x = (\d+)%',q['prompt'])[1])
        new_avg=int(re.search(r'four x values is (\d+)%',q['prompt'])[1])
        delta=new_avg-sum(v for _,v in table)//4
        assert len(table)==4 and x==35 and new_avg==58 and delta==8
        choices={'specified':dict(table)[x]+delta,'complement':dict(table)[100-x]+delta,
                 'second':table[1][1]+delta,'penultimate':table[-2][1]+delta,
                 'reverse':table[-1-[i[0] for i in table].index(x)][1]+delta,'mean':new_avg}
        assert (choices['second']==choices['specified'])==(q['order']=='second')
        hit=[rule for rule,y in choices.items() if value==y]
        samples.append(dict(seq=n,id=q['id'],repeat=r['repeat'],arm=row['arm'],domain=q['domain'],
                wording=q['wording'],table=q['table'],order=q['order'],
                system=q['system'],question=q['prompt'],final=raw,finish=row.get('finish'),
                valid=valid,value=value,**choices,exact=('+'.join(hit) or ('other' if valid else 'missing')),
                elapsed_ms=row['elapsed_ms'],
                prompt_tokens=row.get('prompt_tokens'),cache_hit_tokens=row.get('cache_hit_tokens'),
                completion_tokens=row.get('completion_tokens'),reasoning_tokens=row.get('reasoning_tokens'),
                peak_micro_cny=row.get('peak_micro_cny'),estimated_cny=estimate))
    assert end['upper_micro_cny']==sum(v.get('peak_micro_cny',331776) for v in recs)<=5_000_000
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/'items.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(samples[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(samples)
    return samples

if __name__=='__main__':
    if not __debug__: raise SystemExit('Assertions required')
    rows=audit()
    print('Verified',len(rows),'requests and raw response records.')
    print('Usage-based estimate',sum(Decimal(s['estimated_cny'] or '0') for s in rows))
