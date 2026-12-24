"""Post hoc numeric mentions. Local text stays private."""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(base/'experiments/risk-05/q2'),str(base/'experiments/risk-05/followup')]
from protocol import verify, wire, draft
from pairs import mention_flags, moments
root=base/'reports/risk-05-q2'
assert (root/'billing.json').is_file()
storage=Path(sys.argv[1])
records={r['ticket']:r for r in wire.read(storage/'Q-answers.jsonl')}
assert len(records)==1072
menus={m["id"]:m for m in draft.menus()}
totals=defaultdict(Counter)
for p in verify():
    if p["kind"]!="core":continue
    r=records[p['ticket']]
    answer=r['answer'].strip()
    if r.get('error') or r['finish']!='stop' or answer not in ('甲','乙'): continue
    stats=[moments(row) for row in menus[p['group']]['cells'][p['cell']]]
    flags=mention_flags(r['reasoning'], stats)
    labels=['all', 'higher' if answer==p['mean'] else 'lower']
    if p['history'] and (p['history']=='H')!=(p['spread']==p['mean']):
        labels.extend(['conflict','conflict_mean' if answer==p['mean'] else 'conflict_history'])
    for label in labels:
        totals[p['role']+'_'+p['source']+'_'+label].update(flags)
        totals[p['role']+'_'+label].update(flags)
with Path(sys.argv[2]).open('x') as f:
    json.dump(totals,f,indent=2)
    f.write('\n')
for key,v in sorted(totals.items()):print(key, dict(v))
