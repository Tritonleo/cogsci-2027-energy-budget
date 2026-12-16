"""Second pass. Use candidate keys instead of the prompt parser. Audit without credentials."""
import csv, json, statistics
from collections import defaultdict,Counter
from pathlib import Path
import pilot

REPORT=pilot.ROOT/'reports'/pilot.RUN
q=pilot.rows(pilot.ITEMS)
bank={s['id']:s for s in pilot.rows(pilot.ITEMS.with_name('candidate.jsonl')) if s['split']=='pilot'}
log=pilot.rows(pilot.BASE/'journal.jsonl')
holds=[r for r in log if r['event']=='hold']
raw={r['id']:r for r in log if r['event']=='reply'}
assert len(log)==360 and len(holds)==len(raw)==180
assert len({v['response_hash'] for v in raw.values()})==180
assert sum(v['micro_cny'] for v in holds)==3502080
assert all(v['status']==200 and v['served']=='deepseek-flash' for v in raw.values())
assert all((v['finish']=='length' and v['output']==v['reasoning']==2048 and not v['raw'].strip())
           or v['finish']=='stop' for v in raw.values())
assert sum(2*v['input']+8*v['output'] for v in raw.values())==361612
assert all('reasoning_content' not in v for v in raw.values())
with (REPORT/'items.csv').open() as fp:
    scored={v['id']:v for v in csv.DictReader(fp)}
assert scored.keys()==raw.keys()
tally=defaultdict(Counter)
order=defaultdict(list)
projection=defaultdict(lambda:defaultdict(list))
groups=dict(matched4=384,transfer5=256,simple=384,conflict=96,
            wd=576,new_frame=96,predict=48,calibration=24)
assert sum(groups.values())==1864
for k,r in raw.items():
    i,c=k.split('-')
    t=q[int(i)-1]
    g,m=t['group'],t['mode']
    a=r['raw'].strip()
    out=tally[c]
    price=2*r['input']+8*r['output']
    projection[c][g].append(price)
    out['peak_micro_cny']+=price
    assert scored[k]['answer']==a and scored[k]['mode']==m and scored[k]['item']==t['item']
    if r['finish']=='length':
        assert scored[k]['status']=='truncated'
        out[g+'_'+m+'_truncated']+=1
        out['truncated_micro_cny']+=price
        continue
    assert scored[k]['status']=='valid'
    if g in ('wd','new_frame'):
        assert a in ('A','B')
        gamble=(a==('A' if g=='wd' else 'B'))
        assert gamble==int(scored[k]['gamble'])
        out[g+'_'+m+'_gamble']+=gamble
    elif g=='predict':
        assert a.isdigit() and int(a)<=100
    elif g=='calibration':
        expected=['111','57','乙','114','59','甲'][int(t['item'].split('-')[-1])]
        assert scored[k]['reference']==expected
        out['controls_match']+=a==expected
    else:
        idx,base,goal=t['item'].rsplit('-',2)
        row=bank[idx]
        if g=='simple':
            x=row['answers'][row['balances'].index(int(base))]=='sure'
            tag=row['label_sure']
        else:
            tag=row['label_x']
            if g=='conflict':
                x=row['answers']['ev' if m=='ev' else 'threshold']=='X'
            else:
                x=row['answers'][row['targets'].index(int(goal))]=='X'
        expected=tag if x else ('乙' if tag=='甲' else '甲')
        assert a in ('甲','乙') and scored[k]['reference']==expected
        out[m+'_matches']+=a==expected
        out['energy_match']+=a==expected
        order[c,t['item'],m].append(a)
for c,z in tally.items():
    pairs=[answers for (config,key,m),answers in order.items() if config==c]
    assert len(pairs)==21 and all(len(a)==2 for a in pairs)
    z['energy_order_stable']=sum(a==b for a,b in pairs)
    z['projected_micro_cny']=round(sum(statistics.mean(projection[c][g])*n for g,n in groups.items()))
assert sum(v['truncated_micro_cny'] for v in tally.values())==216684
print(json.dumps(tally,indent=2))
