"""Local release check for the six format-only responses. Never export arbitrary text."""
from pathlib import Path
import csv,json,sys
root,out=map(Path,sys.argv[1:3])
with (out/'choices.csv').open() as f:
    tickets={r['ticket'] for r in csv.DictReader(f) if r['result']=='format'}
safe={}
for r in map(json.loads,(root/'Q-answers.jsonl').open()):
    if r['ticket'] in tickets:
        assert r['finish']=='stop' and r['answer'].strip()=='不能。'
        safe[r['ticket']]='不能。'
assert len(safe)==6 and set(safe)==tickets
with (out/'punctuation.json').open('x') as f:
    json.dump(safe,f,ensure_ascii=False,indent=2,sort_keys=True)
    f.write('\n')
