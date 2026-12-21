"""Independent check using predeclared numeric profiles, ignoring generated predictions."""
import csv
import json
from decimal import Decimal
from itertools import product
from pathlib import Path
import re
DIR=Path(__file__).resolve().parent
REPORT=DIR.parents[1]/'reports'/DIR.name
def csv_rows(name):
    with (REPORT/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

profiles={'specified':(54,54,54,54),'complement':(68,68,76,76),
          'position':(68,74,76,68),'mean':(58,58,58,58)}
if not __debug__:raise SystemExit('Assertions required')
raw=list(map(json.loads,(DIR/'raw'/'answers.jsonl').read_text().splitlines()))
text=(REPORT/'questions.md').read_text()
data=csv_rows('items.csv')
assert len(data)==len(raw)
ix={}
for a in raw:
    link=next(r for r in data if int(r['seq'])==a['seq'])
    assert a['answer']==link['final'] and a['id']==link['id'] and a['arm']==link['arm']
    assert link['question'] in text
    if a.get('error') or a.get('finish')!='stop' or not re.fullmatch('[0-9]{1,3}',a['answer'].strip()):continue
    if int(a['answer'])>100:continue
    assert a['answer'].isdigit() and f"<code>{a['answer']}</code>　stop　序号 {a['seq']}" in text
    t,o,w,d=a['id'].split('-')
    j=2*int(t=='B')+int(o=='swapped')
    ix[d,w,a['arm'],j]=int(a['answer'])
    for k,p in profiles.items():assert int(link[k])==p[j]
for g in csv_rows('groups.csv'):
    y=[ix.get((g['domain'],g['wording'],g['arm'],i)) for i in range(4)]
    if None in y:continue
    assert y==[int(g[k]) for k in ('A_original','A_swapped','B_original','B_swapped')]
    for k,p in profiles.items():
        assert float(g[k+'_mae'])==sum(abs(x-v) for x,v in zip(y,p))/4
    assert (y[1]-y[0],y[3]-y[2],y[3]-y[1])==tuple(int(g[k]) for k in ('swap_A','swap_B','change_swapped'))
for r in csv_rows('swapped.csv'):
    idx=[key for key in ix if key[1]==r['wording'] and key[0] in ([r['domain']] if r['domain']!='both' else ['number','risk']) and key[3]%2==1]
    for k,p in profiles.items():
        assert sum(ix[key]==p[key[3]] for key in idx)==int(r[k+'_exact'])
    eligible=[key for key in idx if ix.get(key[:3]+(key[3]-1,))==profiles['complement'][key[3]-1]]
    assert len(eligible)==int(r['joint_hit_original'])
    for k in ('complement','position'):
        assert sum(ix[key]==profiles[k][key[3]] for key in eligible)==int(r['after_'+k])
c=csv_rows('cost.csv')[-1]
if not any(a.get('error') for a in raw):
    peak=sum(a['completion_tokens']*8+a['prompt_tokens']*2 for a in raw)
    off=sum(a['completion_tokens']*400+(a['prompt_tokens']-a['cache_hit_tokens'])*100+2*a['cache_hit_tokens'] for a in raw)
    assert Decimal(c['peak_cny'])*10**6==peak<=5000000
    assert Decimal(c['offpeak_cny'])*10**8==off
print('Verified prediction columns, raw answers, visible question copies, grouped errors, paired changes and cost.')
