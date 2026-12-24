"""Exploratory diagnostics only. Never select the main sample using these values."""
from collections import Counter
from pathlib import Path
import csv,json,sys
from statistics import mean
folder=Path(sys.argv[1])

def read(name):
    with (folder/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
rows=read('items.csv')
pairs=read('pairs.csv')
items={p['ticket']:p for p in rows}
checks=[r for r in rows if r['kind']=='check']
scores=json.loads((folder/'scores.json').read_text())['groups']
d={}
for s in ('all','self','random','forced'):
    a=[p for p in checks if s=='all' or p['source']==s]
    d[s]={}
    for label in '甲乙':
        b=[p for p in a if p['correct']==label]
        assert len(b)==len(a)//2 and len({(p['group'],p['source']) for p in b})==len(b)
        d[s][label]=[sum(int(p['check_ok']) for p in b),len(b)]
    d[s]['answered']=dict(Counter(p['result'] for p in a))
ok={g for g in scores if all(int(r['check_ok']) for r in checks if r['group']==g)}
d['all_three_correct']=sorted(ok)
for name,group in [('correct',ok),('other',set(scores)-ok)]:
    d[name]={k:mean(scores[g][k][0] for g in group) for k in ['P_self','P_random','P_forced']}
d['direction']={k:dict(Counter('positive' if a[k][0]>0 else 'negative' if a[k][1]<0 else 'zero'
                for a in scores.values())) for k in ('P_self','P_random','P_forced','P_self-random','P_self-forced')}
d['self_switches']=[]
for r in pairs:
    if r['comparison']=='L_to_H' and r['role']=='D' and r['source']=='self' and r['changed']=='1':
        a,b=items[r['start']],items[r['end']]
        d['self_switches'].append(dict(group=r['group'],L=r['start'],H=r['end'],delta=r['delta'],
              same_leader=a['success']==a['mean'],low_mean_history=('H' if a['high_mean']=='1' else 'L')))
with (folder/'diagnostics.json').open('x') as f:
    json.dump(d,f,ensure_ascii=False,indent=2)
    f.write('\n')
print(json.dumps(d,ensure_ascii=False))
