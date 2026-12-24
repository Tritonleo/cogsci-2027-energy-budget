"""Exploratory diagnostics. Retain the registered strict score and release a separate table."""
from collections import Counter
from pathlib import Path
import json,sys,csv
from score_exact import scores
from report import read,save
from audit import check
root=Path(sys.argv[1])
extras=json.loads((root/'punctuation.json').read_text())
items=read(root/'replay/items.csv')
assert set(extras)=={r['ticket'] for r in items if r['answer']=='format'}
assert all(r['kind']=='direct' and extras[r['ticket']]=='不能。' for r in items if r['ticket'] in extras)
ans={r['ticket']:extras[r['ticket']][:-1] if r['ticket'] in extras else r['answer'] for r in items}
res=scores(ans)
for r in items:
    if r['ticket'] in extras:
        r.update(answer='不能',meaning='不能',ok=int(r['correct']=='不能'),valid=1)
    r.update(valid=int(r['valid']),ok=int(r['ok']))
res['audit']=check(items,res)
res['prior_coding']={}
for k in '甲乙':
    a=[r for r in items if r['q2_ticket'] and r['correct']==k]
    res['prior_coding'][k]=dict(count=len(a),old=sum(r['q2_answer']==k for r in a),
                              new=sum(r['ok'] for r in a))
res['retest_flow']=Counter(r['q2_answer']+'→'+r['answer'] for r in items if r['q2_ticket'])
groups=sorted(set(r['group'] for r in items))
res['direct_change']={}
res['joint_performance']=Counter()
for s in ('self','random','forced'):
    diff=0
    for g in groups:
        a=[r for r in items if r['group']==g and r['source']==s]
        d=[r for r in a if r['kind']=='direct']
        c=[r for r in a if r['kind']=='code']
        diff+=int(d[0]['answer']!=d[1]['answer'])
        res['joint_performance'][f"{sum(r['ok'] for r in d)}/{sum(r['ok'] for r in c)}"]+=1
    res['direct_change'][s]=diff
save(root/'replay/sensitivity.json',res)
print('Punctuation gate',res['gate'],res['direct_change'],res['prior_coding'])
for k in ['all_direct_minus_code','all_yes_first_minus_no_first','self_direct_minus_code','random_direct_minus_code','forced_direct_minus_code']:
    print(k,res['estimates'][k]['mean_bounds'],res['estimates'][k]['sensitivity_interval'])
