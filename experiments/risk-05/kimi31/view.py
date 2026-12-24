"""Build a fully self-contained viewer. Original E2 answers are kept in separate tabs."""
from protocol import ROOT,HERE,wire
import json,csv,sys
from pathlib import Path
p=Path(sys.argv[1])
r=json.loads((p/'replay/display.json').read_text())
s=json.loads((p/'replay/summary.json').read_text())
r['scores']={k:[s['by_profile'][k][j]['correct'] for j in ['self','random','forced','all']]+[s['whole'][k]['all']['valid']] for k in 'KFNLHX'}
e=ROOT/'reports/risk-05-e2/replay'
ds={}
for k in ['DS','Q']:
    with (e/(k+'-items.csv')).open(encoding='utf-8-sig') as f:ds[k]={a['ticket']:a['answer'] for a in csv.DictReader(f)}
r['next']=[]
for x in wire.read(p/'next/unsent.jsonl'):
    t=x['ticket']
    item=x.pop('messages')
    x.update(text=item[1]['content'],DS=ds['DS'][t],Q=ds['Q'][t])
    r['next'].append(x)
assert len(r['next'])==128 and len(r['earlier'])==32 and len(r['rows'])==48
template=(HERE/'viewer.html').read_text()
assert template.count('/*DATA*/')==1
raw=json.dumps(r,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
with (p/'replay/Kimi.html').open('x') as f:f.write(template.replace('/*DATA*/',raw))
